import pytest

from src.case_data import load_example_processes
from src.constraints.scoring import MissingHumanControl, apply_scoring_policy
from src.scoring.contract import ScoringConfig, StepScore
from src.scoring.mock import MockScoringService


@pytest.mark.parametrize(
    ("policy", "control", "final_score", "technology", "requires_control"),
    [
        ("allow", None, 0.1, "rules_api", False),
        ("manual_only", None, 1, "manual", False),
        ("human_review", "Оператор сверяет результат.", 0.3, "rules_api", True),
    ],
)
def test_report_preserves_the_raw_score_and_enforces_input_policy(policy, control, final_score, technology, requires_control):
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
    assert report.human_control_required is requires_control
    assert report.constraint_applied is (policy != "allow")


def test_automated_human_review_fails_without_control():
    process = load_example_processes()["P001"]
    step = process["steps"][1]
    original = MockScoringService().score_process(process, ScoringConfig(signals_by_step={}))[1]
    automated = original.model_copy(update={"recommended_technology": "ocr_llm_human_review"})
    with pytest.raises(MissingHumanControl):
        apply_scoring_policy(step, automated)
    retained = apply_scoring_policy(step, original)
    assert not retained.human_control_required
    assert retained.human_control is None
