import pytest

from src.analysis.ai_tool import assess_tool
from src.analysis.verdicts import assess_verdict
from src.case_data import load_example_processes
from src.constraints.scoring import apply_scoring_policy
from src.report.scoring import build_scoring_report
from src.scoring.contract import ScoringConfig
from src.scoring.mock import MockScoringService
from src.to_be.comparison import ProcessSnapshot


def test_p001_document_fallback_has_tool_source_and_disclaimer():
    process = load_example_processes()["P001"]
    report = build_scoring_report(ProcessSnapshot.capture(process), MockScoringService(scenario="unavailable"))
    suggestions = {step.step_id: step for step in report.steps if step.suggested_ai_tool}
    assert set(suggestions) == {"s2"}
    result = suggestions["s2"]
    assert result.suggested_ai_tool.id == "glm"
    assert result.tool_suggestion_source == "rules_fallback"
    assert result.tool_suggestion_name == "GLM"
    assert "не официальная архитектура банка" in result.tool_suggestion_disclaimer


def test_p002_routine_text_rules_select_deepseek():
    process = load_example_processes()["P002"]
    step = process["steps"][2]
    signals = ["heavy_active"]
    scorer = MockScoringService(scenario="unavailable")
    raw = scorer.score_process(process, ScoringConfig(signals_by_step={step["step_id"]: signals}))[2]
    report = apply_scoring_policy(step, raw.model_copy(update={"recommended_technology": "llm_assistant"}))
    result = assess_tool(step["action_type"], report, assess_verdict(step, report, signals))
    assert result.suggested_ai_tool.id == "deepseek"
    assert result.tool_suggestion_source == "rules_fallback"


@pytest.mark.parametrize(("technology", "proposal", "expected"), [
    ("llm_assistant", {"id": "qwen3", "reason": "Нужен анализ исходных описаний."}, "qwen3"),
    ("llm_assistant", {"id": "other", "reason": "Нужен анализ."}, None),
    ("llm_assistant", {"id": "qwen3", "reason": " "}, None),
    ("llm_assistant", None, None),
    ("classic_ml", {"id": "qwen3", "reason": "Нужен анализ."}, None),
    ("rules_api", {"id": "qwen3", "reason": "Нужен анализ."}, None),
    ("manual", {"id": "qwen3", "reason": "Нужен анализ."}, None),
    ("none", {"id": "qwen3", "reason": "Нужен анализ."}, None),
])
def test_only_valid_catalog_proposals_for_eligible_llm_verdicts_are_displayed(technology, proposal, expected):
    process = load_example_processes()["P001"]
    step = process["steps"][0]
    original = MockScoringService().score_process(process, ScoringConfig(signals_by_step={}))[0]
    report = apply_scoring_policy(step, original.model_copy(update={"recommended_technology": technology}))
    result = assess_tool(step["action_type"], report, assess_verdict(step, report, []), proposal)
    if expected is None:
        assert result.suggested_ai_tool is None
        assert result.tool_suggestion_source is None
    else:
        assert result.suggested_ai_tool.id == expected
        assert result.tool_suggestion_source == "models"
