from src.scoring.arbitration import Decision, run_arbitration
from src.scoring.contract import Evidence, RawScore
from src.scoring.lm_studio import ModelCallError
from src.scoring.model_vote import ParsedVote


def vote(technology="manual", control="Сотрудник проверяет документы.", score=0.5, rationale="Исходный план"):
    return ParsedVote(
        step_id="verify", rationale=rationale, limitation="Требуется проверка.",
        effect_hypothesis="Время зависит от объёма.", human_control=control,
        software_task=None if technology == "manual" else "Подготовить сведения.",
        human_task="Проверить и утвердить результат.", suggested_ai_tool=None, why_not_simpler=None,
        raw_score=RawScore(score=score, confidence=0.8, evidence_quality=1.0,
                           recommended_technology=technology),
        verified_evidence=[Evidence(field="steps[0].role", quote="Специалист", supports="human-needed")],
    )


def initial():
    return {"scorer_1": vote(), "scorer_2": vote("llm_assistant", score=0.2)}


def unexpected(*args):
    raise AssertionError("Unexpected call")


def test_selecting_original_preserves_controls_and_uses_arbiters_own_score_and_evidence():
    original = initial()
    assessed = vote(control="Другой контроль", score=0.74, rationale="Новый план без согласования.")
    assessed.verified_evidence = [
        Evidence(field="steps[0].automation_policy", quote="human_review", supports="human-needed")
    ]
    result = run_arbitration(original, decide=lambda *_: Decision("scorer_1", assessed), reassess=unexpected)
    assert result.vote.human_control == original["scorer_1"].human_control
    assert result.vote.raw_score.score == 0.74
    assert result.vote.rationale == original["scorer_1"].rationale
    assert result.vote.human_task == original["scorer_1"].human_task
    assert result.selected_proposal.verified_evidence == original["scorer_1"].verified_evidence
    assert result.vote.verified_evidence == assessed.verified_evidence
    assert result.arbiter_assessment.rationale == assessed.rationale
    assert result.arbiter_assessment.raw_score.confidence == assessed.raw_score.confidence
    assert result.rounds == []


def test_initial_without_citations_is_excluded_from_explicit_and_implicit_selection():
    original = initial()
    original["scorer_1"].verified_evidence = []
    assessment = vote()
    for selection in ("scorer_1", None):
        def decide(options, rounds, can_revise):
            assert list(options) == ["scorer_2"]
            return Decision(selection, assessment)

        result = run_arbitration(original, decide=decide, reassess=unexpected)
        assert result.vote is None and result.needs_human_review
        assert result.model_issues == {"scorer_1": "unverified_evidence", "arbiter": "invalid_output"}

    result = run_arbitration(original, decide=lambda opts, *_: Decision("scorer_2", opts["scorer_2"]),
                             reassess=unexpected)
    assert result.selected_proposal == original["scorer_2"]
    assert result.model_issues == {"scorer_1": "unverified_evidence"}


def test_no_eligible_originals_skips_arbitration_and_preserves_role_provenance():
    original = initial()
    original["scorer_1"].verified_evidence = []
    original["scorer_2"].raw_score.evidence_quality = 0.0
    result = run_arbitration(original, decide=unexpected, reassess=unexpected)
    assert result.vote is None and result.needs_human_review
    assert result.model_issues == {"scorer_1": "unverified_evidence", "scorer_2": "unverified_evidence"}


def test_unavailable_arbiter_preserves_failure_category():
    def offline(*_):
        raise ModelCallError("unavailable", "Арбитр недоступен.")

    result = run_arbitration(initial(), decide=offline, reassess=unexpected)
    assert result.vote is None and result.model_issues == {"arbiter": "unavailable"}
    assert result.error == "Арбитр недоступен."


def test_rejudge_only_material_proposals_and_use_both_reviews_at_cap():
    calls = []

    def decide(options, rounds, can_revise):
        if len(rounds) == 3:
            assert not can_revise
            assert list(rounds[-1].reviews) == ["scorer_1", "scorer_2"]
            assert set(options) == {"scorer_1", "scorer_2", "revision_1", "revision_2", "revision_3"}
            return Decision("revision_2", options["revision_2"])
        assert can_revise
        number = len(rounds) + 1
        return Decision(None, vote("llm_assistant", f"Сверка уровня {number}"), f"Изменить сверку {number}")

    def reassess(role, candidate, change):
        calls.append((role, candidate.human_control, change))
        if role == "scorer_1":
            candidate.human_control = "Изменение только в локальной копии"
        return candidate

    result = run_arbitration(initial(), decide=decide, reassess=reassess)
    assert result.selected_id == "revision_2"
    assert result.vote.human_control == "Сверка уровня 2"
    assert calls == [(role, f"Сверка уровня {i}", f"Изменить сверку {i}") for i in range(1, 4)
                     for role in ("scorer_1", "scorer_2")]


def test_arbiter_cannot_launch_fourth_review():
    decisions = iter([
        Decision(None, vote(control=f"контроль {n}"), f"новая роль {n}") for n in range(4)
    ])
    result = run_arbitration(initial(), decide=lambda *_: next(decisions), reassess=lambda _, plan, change: plan)
    assert len(result.rounds) == 3
    assert result.vote is None
    assert result.error and result.needs_human_review


def test_score_or_rationale_alone_does_not_trigger_a_review():
    decision = Decision(None, vote(score=1, rationale="Иное обоснование той же схемы"))
    result = run_arbitration(initial(), decide=lambda *_: decision, reassess=unexpected)
    assert result.selected_id == "scorer_1"
    assert result.rounds == []


def test_repeat_after_feedback_ends_without_extra_round():
    proposal = vote("rules_api", "Ответственный сверяет поле.", rationale="Система сверяет коды.")
    updated = proposal.model_copy(update={"rationale": "Повтор обоснования."})
    decisions = iter([Decision(None, proposal, "Сверка кодов"), Decision(None, updated, "Сверка кодов")])
    result = run_arbitration(initial(), decide=lambda *_: next(decisions), reassess=lambda _, plan, change: plan)
    assert result.selected_id == "revision_1"
    assert len(result.rounds) == 1


def test_missing_review_is_recorded_and_other_scorer_still_reviews():
    candidate = vote("rules_api", "Ручной разбор исключений")

    def decide(options, rounds, can_revise):
        if not rounds:
            return Decision(None, candidate, "Правила проверяют значения.")
        assert not can_revise
        assert set(options) == {"scorer_1", "scorer_2"}
        assert list(rounds[-1].reviews) == ["scorer_2"]
        assert list(rounds[-1].errors) == ["scorer_1"]
        return Decision("scorer_1", options["scorer_1"])

    def reassess(role, plan, change):
        if role == "scorer_1":
            raise TimeoutError("оценщик недоступен")
        return plan

    result = run_arbitration(initial(), decide=decide, reassess=reassess)
    assert result.selected_id == "scorer_1"
    assert result.needs_human_review
    assert result.rounds[0].issues == result.model_issues == {"scorer_1": "timeout"}


def test_invalid_or_unverified_arbiter_uses_fallback():
    unverified = vote().model_copy(update={"verified_evidence": []})
    for decision in (Decision("scorer_1", unverified), Decision("unknown", vote()),
                     Decision("scorer_2", vote())):
        result = run_arbitration(initial(), decide=lambda *_: decision, reassess=unexpected)
        assert not result.rounds
        assert result.vote is None and result.needs_human_review and result.error


def test_changed_preparatory_work_is_reviewed_even_when_technology_and_control_stay_the_same():
    same_control = initial()["scorer_2"]
    change = "Перед проверкой помощник извлекает реквизиты второй формы."
    decisions = iter([Decision(None, same_control, change), Decision("revision_1", same_control)])
    seen = []

    def reassess(role, plan, proposed_change):
        seen.append((role, proposed_change))
        return plan

    result = run_arbitration(initial(), decide=lambda *_: next(decisions), reassess=reassess)
    assert result.selected_id == "revision_1"
    assert seen == [("scorer_1", change), ("scorer_2", change)]
    assert result.selected_change == change
    assert result.selected_proposal.rationale == same_control.rationale
    assert change in result.vote.rationale


def test_partially_reviewed_candidate_cannot_be_accepted_even_if_arbiter_insists():
    candidate = vote("rules_api", "Проверка реквизитов.")
    changes = iter([Decision(None, candidate, "Сверять реквизиты до согласования."),
                    Decision("revision_1", candidate)])

    def reassess(role, plan, change):
        if role == "scorer_2":
            return plan.model_copy(update={"verified_evidence": []})
        return plan

    result = run_arbitration(initial(), decide=lambda *_: next(changes), reassess=reassess)
    assert result.vote is None and result.selected_id is None and result.needs_human_review
    assert result.error and len(result.rounds) == 1
    assert set(result.rounds[0].reviews) == {"scorer_1"}
    assert set(result.rounds[0].errors) == {"scorer_2"}
    assert result.rounds[0].issues == {"scorer_2": "unverified_evidence"}
    assert result.model_issues == {"scorer_2": "unverified_evidence", "arbiter": "invalid_output"}
