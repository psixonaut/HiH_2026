import pytest
from pydantic import ValidationError

from src.case_data import load_process_schema, load_scenario_schema
from src.scoring.contract import StepScore


def raw_score(value):
    return {
        "score": value,
        "confidence": 0.9,
        "evidence_quality": 1.0,
        "recommended_technology": "llm_assistant",
    }


@pytest.fixture
def consensus():
    return {
        "step_id": " Шаг №2/сводка ",
        "automation_policy": "human_review",
        "score": 0.2,
        "rules_baseline": 0.5,
        "source": "models",
        "resolved_by": "consensus",
        "raw_scores": {"scorer_1": raw_score(0.2), "scorer_2": raw_score(0.2)},
        "verified_evidence": [
            {"field": "steps[0].description", "quote": " сверяет отчёт ", "supports": "human-needed"}
        ],
        "finding": "Подготовка черновика отчёта занимает время специалиста.",
        "signals": ["processing_min"],
        "recommended_technology": "llm_assistant",
        "rationale": "Помощник может подготовить черновик по исходным записям.",
        "limitation": "Ошибки переноса сведений требуют проверки.",
        "effect_hypothesis": "Черновик может сократить время подготовки отчёта.",
        "human_control": "Специалист сверяет черновик с источником перед утверждением.",
    }


def test_consensus_round_trips_exact_input_and_preserves_pre_policy_score(consensus):
    report = StepScore.model_validate(consensus)
    restored = StepScore.model_validate_json(report.model_dump_json())
    assert restored == report
    assert restored.step_id == " Шаг №2/сводка "
    assert restored.verified_evidence[0].quote == " сверяет отчёт "
    assert restored.score == 0.2
    assert restored.resolved_by == "consensus"


@pytest.mark.parametrize("keep_first_scorer", [False, True])
def test_fallback_keeps_only_real_model_responses(consensus, keep_first_scorer):
    scores = {"scorer_1": raw_score(0.2)} if keep_first_scorer else {}
    consensus.update(
        source="rules_fallback",
        resolved_by="rules_fallback",
        raw_scores=scores,
        fallback_reason="Сервер моделей недоступен.",
        score=consensus["rules_baseline"],
    )
    report = StepScore.model_validate(consensus)
    assert report.score == report.rules_baseline
    assert set(report.raw_scores) == set(scores)
    assert report.fallback_reason


def test_arbiter_can_resolve_disagreement_and_disclose_review(consensus):
    consensus.update(
        score=0.55,
        resolved_by="arbiter",
        needs_human_review=True,
        review_reason="Оценщики расходятся в оценке шага.",
    )
    consensus["raw_scores"] = {
        "scorer_1": raw_score(0.1), "scorer_2": raw_score(0.8), "arbiter": raw_score(0.55)
    }
    report = StepScore.model_validate(consensus)
    assert report.score == report.raw_scores["arbiter"].score
    assert report.needs_human_review and report.review_reason


def test_fallback_for_unverified_arbiter_keeps_rejected_score_for_review(consensus):
    consensus.update(
        source="rules_fallback",
        resolved_by="rules_fallback",
        score=consensus["rules_baseline"],
        fallback_reason="Цитата арбитра отсутствует в источнике.",
        needs_human_review=True,
        review_reason="Проверьте рекомендацию вручную.",
    )
    consensus["raw_scores"]["arbiter"] = raw_score(0.8) | {"evidence_quality": 0}
    report = StepScore.model_validate(consensus)
    assert report.score == report.rules_baseline
    assert report.raw_scores["arbiter"].evidence_quality == 0
    with pytest.raises(ValidationError):
        StepScore.model_validate(consensus | {"needs_human_review": False, "review_reason": None})


@pytest.mark.parametrize("changes", [
    {"source": "rules_fallback"},
    {"resolved_by": "rules_fallback"},
    {"raw_scores": {"scorer_1": raw_score(0.2)}},
    {"resolved_by": "arbiter"},
    {"needs_human_review": True},
    {"needs_human_review": "false"},
    {"fallback_reason": "Модели недоступны."},
    {"source": "rules_fallback", "resolved_by": "rules_fallback", "score": 0.5, "raw_scores": {}},
    {"verified_evidence": []},
    {"recommended_technology": "invented_technology"},
])
def test_invalid_report_raises_typed_validation_error(consensus, changes):
    with pytest.raises(ValidationError):
        StepScore.model_validate(consensus | changes)


@pytest.mark.parametrize("value", [-0.01, 1.01, float("nan"), True])
def test_score_must_be_a_finite_unit_number(consensus, value):
    with pytest.raises(ValidationError):
        StepScore.model_validate(consensus | {"score": value})


def test_root_description_is_available_as_evidence(consensus):
    consensus["verified_evidence"][0]["field"] = "description"
    assert StepScore.model_validate(consensus).verified_evidence[0].field == "description"


@pytest.mark.parametrize("field", ["steps[0].step_id", "steps[-1].description", "monthly_volume"])
def test_only_citable_input_fields_can_be_highlighted(consensus, field):
    consensus["verified_evidence"][0]["field"] = field
    with pytest.raises(ValidationError):
        StepScore.model_validate(consensus)


def test_report_vocabularies_match_the_organizers_schemas():
    report_fields = StepScore.model_json_schema()["properties"]
    step_fields = load_process_schema()["properties"]["steps"]["items"]["properties"]
    overrides = load_scenario_schema()["properties"]["step_overrides"]["items"]["properties"]
    assert set(report_fields["automation_policy"]["enum"]) == set(step_fields["automation_policy"]["enum"])
    assert set(report_fields["recommended_technology"]["enum"]) == set(overrides["technology"]["enum"])


def test_no_change_fallback_has_evidence_without_model_votes(consensus):
    consensus.update(
        automation_policy="allow", recommended_technology="none", finding="Ожидание отсутствует.",
        source="rules_fallback", resolved_by="rules_fallback", raw_scores={},
        fallback_reason="Выбран режим правил.", score=consensus["rules_baseline"],
        signals=[], verified_evidence=[{"field": "steps[0].waiting_min", "quote": "0", "supports": "keep-current"}],
        rationale="Сохранить текущий шаг.", limitation="Частота ошибок неизвестна.",
        effect_hypothesis="Изменений времени не предполагается.", human_control=None,
    )
    report = StepScore.model_validate(consensus)
    assert report.human_control is None and report.raw_scores == {}
    with pytest.raises(ValidationError):
        StepScore.model_validate(consensus | {"score": 0.99})
