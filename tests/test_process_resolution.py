from pathlib import Path
from types import SimpleNamespace

import pytest
from yaml import safe_load

from src.case_data import load_example_processes
from src.report.scoring import build_scoring_report
from src.scoring.arbitration import Decision
from src.scoring.contract import Evidence, RawScore, ScoringConfig
from src.scoring.lm_studio import ModelCallError
from src.scoring.model_vote import ParsedVote
from src.scoring.resolution import resolve_step
from src.scoring.rules_baseline import RulesBaselineService
from src.scoring.small_runners import Attempt
from src.to_be.comparison import ProcessSnapshot


SETTINGS = safe_load((Path(__file__).resolve().parents[1] / "config/scoring.yaml").read_text())


def unexpected(*args):
    pytest.fail("A consensus or rules-only outcome must not call the arbiter")


def vote(score, *, technology="rules_api", confidence=1.0, control="Специалист сверяет документы."):
    return ParsedVote(
        step_id="s2", rationale="Проверить поля по данным заявки.", limitation="Нужно проверить исключения.",
        effect_hypothesis="Может сократиться число повторных проверок.", human_control=control,
        suggested_ai_tool=None, why_not_simpler=None,
        raw_score=RawScore(score=score, confidence=confidence, evidence_quality=1.0, recommended_technology=technology),
        verified_evidence=[Evidence(field="steps[1].role", quote="Специалист", supports="human-needed")],
    )


@pytest.fixture
def baseline():
    process = load_example_processes()["P001"]
    return RulesBaselineService().score_process(process, ScoringConfig(signals_by_step={}))[1]


def resolve(baseline, left, right, decide=unexpected, reassess=unexpected):
    attempts = {
        role: item if isinstance(item, Attempt) else Attempt(attempts=1, vote=item)
        for role, item in zip(("scorer_1", "scorer_2"), (left, right))
    }
    return resolve_step(baseline, attempts, callbacks=SimpleNamespace(decide=decide, reassess=reassess),
                        settings=SETTINGS)


def test_weighted_consensus_uses_inclusive_minimum_and_preserves_input(baseline):
    left = vote(0.1, confidence=0.3)
    right = vote(0.3, confidence=0.6)
    result = resolve(baseline, left, right)
    assert result.score == pytest.approx((0.1 * 0.3 + 0.3 * 0.6) / 0.9)
    assert result.resolved_by == "consensus" and not result.needs_user_decision
    assert result.raw_scores["scorer_1"] == left.raw_score
    assert result.rationale == right.rationale and baseline.resolved_by == "rules_fallback"


@pytest.mark.parametrize("second_technology, second_control", [
    ("manual", "Специалист сверяет документы."),
    ("llm_assistant", None),
])
def test_equal_scores_route_plan_mismatch_to_one_binding_decision(baseline, second_technology, second_control):
    left = vote(0.2, technology="llm_assistant")
    right = vote(0.2, technology=second_technology, control=second_control)

    def decide(options, rounds, can_revise):
        assert options == {"scorer_1": left, "scorer_2": right}
        assert not rounds and can_revise
        return Decision("scorer_1", left)

    result = resolve(baseline, left, right, decide)
    assert result.resolved_by == "arbiter" and result.selected_id == "scorer_1"
    assert not result.needs_user_decision and not result.technology_options
    assert result.raw_scores == {"scorer_1": left.raw_score, "scorer_2": right.raw_score, "arbiter": left.raw_score}

    class WithResolution(RulesBaselineService):
        def score_process(self, process, cfg):
            scores = super().score_process(process, cfg)
            scores[1] = result
            return scores

    report = build_scoring_report(ProcessSnapshot.capture(load_example_processes()["P001"]), WithResolution())
    step = report.steps[1]
    assert not step.needs_user_decision and not step.technology_options
    assert step.recommended_technology == "llm_assistant" and step.human_control == left.human_control
    assert step.human_control_required


def test_arbiter_can_select_the_plan_without_an_optional_control(baseline):
    left = vote(0.2)
    right = vote(0.2, control=None)
    allowed = baseline.model_copy(update={"automation_policy": "allow", "human_control": None})
    result = resolve(allowed, left, right, lambda *_: Decision("scorer_2", right))
    assert result.resolved_by == "arbiter" and result.selected_id == "scorer_2"
    assert result.human_control is None and not result.needs_user_decision


def test_control_wording_does_not_trigger_arbitration(baseline):
    left = vote(0.2, confidence=0.8, control="Специалист проверяет значения.")
    right = vote(0.2, control="Исполнитель подтверждает поля.")
    agreed = resolve(baseline, left, right)
    assert agreed.resolved_by == "consensus" and agreed.human_control == right.human_control
    assert not agreed.technology_options and not agreed.needs_user_decision


def test_disagreement_boundary_and_distant_arbiter_keep_separate_evidence(baseline):
    left, right, judge = vote(0.10), vote(0.35), vote(1.0)
    judge.rationale = "Специалист подтверждает итог."
    judge.verified_evidence = [Evidence(field="steps[1].automation_policy", quote="human_review",
                                        supports="human-needed")]
    result = resolve(baseline, left, right, lambda *_: Decision("scorer_2", judge))
    assert result.score == 1 and result.resolved_by == "arbiter" and result.needs_human_review
    assert result.arbitration.selected_proposal == right and result.arbitration.arbiter_assessment == judge
    assert result.verified_evidence == right.verified_evidence + judge.verified_evidence


def test_failed_and_empty_evidence_votes_survive_as_diagnostics_only(baseline):
    candidate = vote(0.9, technology="manual")
    candidate.verified_evidence = []
    candidate.raw_score.evidence_quality = 0.0
    result = resolve(baseline, candidate, Attempt(attempts=1, issue="timeout", detail="Ответ не получен."))
    assert result.resolved_by == "rules_fallback" and result.score == baseline.rules_baseline
    assert result.needs_human_review and not result.technology_options and result.arbitration is None
    assert result.model_issues == {"scorer_1": "unverified_evidence", "scorer_2": "timeout"}
    assert result.raw_scores == {"scorer_1": candidate.raw_score}
    assert result.verified_evidence == baseline.verified_evidence


def test_single_valid_vote_arbitrated_and_failed_judge_falls_back_with_typed_issue(baseline):
    valid, missing = vote(0.5), Attempt(attempts=2, issue="invalid_output")

    def decide(options, *_):
        assert list(options) == ["scorer_1"]
        raise ModelCallError("unavailable", "Сервер недоступен.")

    result = resolve(baseline, valid, missing, decide)
    assert result.resolved_by == "rules_fallback" and result.needs_human_review
    assert result.model_issues == {"scorer_2": "invalid_output", "arbiter": "unavailable"}
    assert result.raw_scores == {"scorer_1": valid.raw_score}
    assert "Сервер недоступен" in result.fallback_reason


def test_conflict_zeroes_only_effective_weight_and_independent_arbiter_can_adopt_plan(baseline):
    left = vote(0.1, technology="manual").model_copy(update={
        "software_task": None, "human_task": "Специалист сверяет документы.",
        "coherence_conflict": True, "coherence_correction_issue": "timeout",
        "coherence_correction_detail": "Истекло время коррекции.",
    })
    right = vote(0.1).model_copy(update={"software_task": "Проверка реквизитов по правилам."})
    assessment = vote(0.9, technology="manual").model_copy(update={
        "software_task": "Другое распределение.", "human_task": "Другое действие.",
    })

    def decide(options, *_):
        assert options["scorer_1"] == left
        return Decision("scorer_1", assessment)

    result = resolve(baseline, left, right, decide)
    assert result.resolved_by == "arbiter" and result.score == 0.9
    assert result.raw_scores["scorer_1"] == left.raw_score
    assert result.arbitration.selected_proposal.verified_evidence == left.verified_evidence
    assert result.effective_weights == {"scorer_1": 0.0, "scorer_2": 1.0}
    assert result.coherence_conflict and result.coherence_conflict_roles == ["scorer_1"]
    assert result.model_issues == {"scorer_1": "timeout"}
    assert result.human_task == left.human_task and result.software_task is None
    assert not result.technology_options and not result.needs_user_decision
    assert result.initial_attempts["scorer_1"].vote == left
    assert not result.arbitration.vote.coherence_conflict
    assert result.arbitration.arbiter_assessment.human_task == assessment.human_task


def test_failed_plan_mismatch_uses_one_baseline_and_retains_initial_evidence(baseline):
    left = vote(0.2, confidence=0.8).model_copy(update={"software_task": "Сопоставить значения."})
    right = vote(0.3).model_copy(update={"software_task": "Проверить поля.", "human_task": "Разобрать исключения."})
    agreed = resolve(baseline, left, right)
    assert (agreed.software_task, agreed.human_task) == (right.software_task, right.human_task)
    right.raw_score = right.raw_score.model_copy(update={"recommended_technology": "llm_assistant"})

    def failed(*args):
        raise ModelCallError("timeout", "Ответ арбитра не получен.")

    fallback = resolve(baseline, left, right, failed)
    assert fallback.resolved_by == "rules_fallback" and fallback.needs_human_review
    assert fallback.recommended_technology == baseline.recommended_technology
    assert fallback.score == baseline.score and fallback.verified_evidence == baseline.verified_evidence
    assert fallback.initial_attempts["scorer_1"].vote == left
    assert fallback.initial_attempts["scorer_2"].vote == right
    assert not fallback.needs_user_decision and not fallback.technology_options


def test_conflicted_review_is_traceable_and_does_not_authorize_new_work_split(baseline):
    left = vote(0.1).model_copy(update={"software_task": "Сопоставить реквизиты."})
    right = vote(0.8).model_copy(update={"human_task": "Сверить оригиналы вручную."})
    candidate = left.model_copy(update={"software_task": "Подготовить черновик."})

    def decide(options, rounds, can_revise):
        if not rounds:
            # Even with matching technology/control and reused wording, the assigned task changed.
            return Decision(None, candidate, left.rationale)
        assert not can_revise and "revision_1" not in options
        return Decision("scorer_1", left)

    def reassess(role, plan, _change):
        if role == "scorer_2":
            return plan.model_copy(update={
                "software_task": None, "human_task": "Проверить вручную.", "coherence_conflict": True,
            })
        return plan

    result = resolve(baseline, left, right, decide, reassess)
    assert result.resolved_by == "arbiter" and result.needs_human_review
    assert result.software_task == left.software_task
    assert result.coherence_conflict_roles == ["scorer_2"]
    record = result.arbitration.rounds[0]
    assert record.reviews["scorer_2"].coherence_conflict and record.errors["scorer_2"]
    # Weights of the two original assessments remain independent of revision errors.
    assert result.effective_weights == {"scorer_1": 1.0, "scorer_2": 1.0}
