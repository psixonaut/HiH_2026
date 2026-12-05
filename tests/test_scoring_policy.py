import pytest

from src.case_data import load_example_processes
from src.constraints.scoring import apply_scoring_policy
from src.scoring.contract import ScoringConfig, StepScore
from src.scoring.mock import MockScoringService


@pytest.mark.parametrize(
    ("policy", "control", "final_score", "technology", "review"),
    [
        ("allow", None, 0.1, "rules_api", False),
        ("manual_only", None, 1, "manual", False),
        ("human_review", "Оператор сверяет результат.", 0.3, "rules_api", False),
        ("human_review", None, 0.3, "manual", True),
    ],
)
def test_report_preserves_the_raw_score_and_enforces_input_policy(policy, control, final_score, technology, review):
    process = load_example_processes()["P001"]
    step = process["steps"][0]
    step["automation_policy"] = policy
    raw = MockScoringService().score_process(process, ScoringConfig(signals_by_step={}))[0]
    result = StepScore.model_validate({
        **raw.model_dump(), "score": 0.1, "recommended_technology": "rules_api", "human_control": control,
    })
    report = apply_scoring_policy(step, result)

    assert report.score == result.score == 0.1
    assert report.final_score == final_score
    assert report.recommended_technology == technology
    assert report.human_control == control
    assert report.needs_human_review is review
    assert report.constraint_applied is (policy != "allow")
