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


def resolve(baseline, left, right, decide=unexpected):
    attempts = {
        role: item if isinstance(item, Attempt) else Attempt(attempts=1, vote=item)
        for role, item in zip(("scorer_1", "scorer_2"), (left, right))
    }
    return resolve_step(baseline, attempts, callbacks=SimpleNamespace(decide=decide, reassess=unexpected),
                        settings=SETTINGS)


def test_weighted_consensus_uses_inclusive_minimum_and_preserves_input(baseline):
    left = vote(0.1, confidence=0.3)
    right = vote(0.3, confidence=0.6)
    result = resolve(baseline, left, right)
    assert result.score == pytest.approx((0.1 * 0.3 + 0.3 * 0.6) / 0.9)
    assert result.resolved_by == "consensus" and not result.needs_user_decision
    assert result.raw_scores["scorer_1"] == left.raw_score
    assert result.rationale == right.rationale and baseline.resolved_by == "rules_fallback"


def test_same_numeric_vote_offers_both_technologies_and_named_control_in_report(baseline):
    left = vote(0.2, technology="llm_assistant")
    right = vote(0.2, technology="manual", control=None)
    result = resolve(baseline, left, right)
    assert result.needs_user_decision and result.recommended_technology == baseline.recommended_technology
    assert result.human_control and result.resolved_by == "consensus"

    class WithResolution(RulesBaselineService):
        def score_process(self, process, cfg):
            scores = super().score_process(process, cfg)
            scores[1] = result
            return scores

    report = build_scoring_report(ProcessSnapshot.capture(load_example_processes()["P001"]), WithResolution())
    step = report.steps[1]
    assert step.needs_user_decision and step.human_control_required
    assert [(option.scorer, option.reason, option.verified_evidence) for option in step.technology_options] == [
        ("scorer_1", left.rationale, left.verified_evidence), ("scorer_2", right.rationale, right.verified_evidence)
    ]
    chosen = report.select_technology("s2", "scorer_1")
    assert chosen.recommended_technology == "llm_assistant" and chosen.human_control == left.human_control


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
