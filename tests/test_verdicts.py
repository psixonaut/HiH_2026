import pytest

from src.analysis.verdicts import assess_verdict
from src.case_data import load_example_processes
from src.constraints.scoring import apply_scoring_policy
from src.report.scoring import build_scoring_report
from src.scoring.contract import ScoringConfig
from src.scoring.mock import MockScoringService
from src.to_be.comparison import ProcessSnapshot


@pytest.mark.parametrize(("technology", "score", "expected"), [
    ("rules_api", 0.24, "script"),
    ("rpa", 0.25, "script_with_human_check"),
    ("llm_assistant", 0.24, "ai_tool"),
    ("ocr_llm_human_review", 0.25, "ai_with_human_review"),
    ("llm_assistant", 0.50, "human_with_support"),
    ("classic_ml", 0.50, "ml_model"),
    ("classic_ml", 0.75, "human"),
    ("manual", 0.75, "human"),
    ("none", 0.10, None),
])
def test_verdict_bands_use_the_final_score_and_technology(technology, score, expected):
    process = load_example_processes()["P001"]
    step = process["steps"][0]
    raw = MockScoringService().score_process(process, ScoringConfig(signals_by_step={}))[0]
    raw = raw.model_copy(update={"score": score, "recommended_technology": technology})
    result = assess_verdict(step, apply_scoring_policy(step, raw), [])
    assert result.verdict == expected
    assert bool(result.verdict_label) is (expected is not None)
    assert not result.already_automated


@pytest.mark.parametrize("process_id", ["P001", "P002", "P003"])
def test_public_cases_preserve_policy_and_only_shortcut_quiet_service_steps(process_id):
    process = load_example_processes()[process_id]
    report = build_scoring_report(ProcessSnapshot.capture(process), MockScoringService())
    for step, result in zip(process["steps"], report.steps, strict=True):
        policy = step["automation_policy"]
        if policy == "manual_only":
            assert result.verdict == "human"
        elif policy == "human_review":
            assert result.verdict not in {"script", "ai_tool"}
        elif process_id == "P003":
            assert result.verdict == "script"
            assert result.already_automated
        else:
            assert not result.already_automated


def test_service_role_does_not_override_an_observed_problem():
    process = load_example_processes()["P003"]
    step = process["steps"][0]
    raw = MockScoringService().score_process(process, ScoringConfig(signals_by_step={}))[0]
    report = apply_scoring_policy(step, raw)
    assert assess_verdict(step, report, ["high_error_rate"]).verdict is None
