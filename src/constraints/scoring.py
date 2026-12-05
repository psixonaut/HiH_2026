"""Apply the validated input's automation policy to a scoring recommendation."""

from pathlib import Path

from pydantic import TypeAdapter
from yaml import safe_load

from src.constraints.scenario import MANUAL_TECHNOLOGIES
from src.i18n import label
from src.scoring.contract import StepScore, UnitScore


_CONFIG = Path(__file__).resolve().parents[2] / "config" / "scoring.yaml"
_POLICY_CONFIG = safe_load(_CONFIG.read_text(encoding="utf-8"))["policy_rules"]
_HUMAN_REVIEW_FLOOR = TypeAdapter(UnitScore).validate_python(_POLICY_CONFIG["human_review"]["score_floor"])
_MANUAL_SCORE = TypeAdapter(UnitScore).validate_python(_POLICY_CONFIG["manual_only"]["forced_score"])


class ReportedStep(StepScore):
    final_score: UnitScore
    constraint_applied: bool


def apply_scoring_policy(step: dict, result: StepScore) -> ReportedStep:
    policy = step["automation_policy"]
    if result.step_id != step["step_id"] or result.automation_policy != policy:
        raise ValueError("Scoring result does not match the input step")

    report = result.model_dump()
    final_score = result.score
    if policy == "manual_only":
        final_score = _MANUAL_SCORE
        if result.recommended_technology != "manual":
            report.update(_manual_recommendation("manualScoreRationale"))
        report["human_control"] = None
    if policy == "human_review":
        final_score = max(result.score, _HUMAN_REVIEW_FLOOR)
        if result.recommended_technology not in MANUAL_TECHNOLOGIES and result.human_control is None:
            report.update(_manual_recommendation("missingScoreControl"))
            report["needs_human_review"] = True
            report["review_reason"] = " ".join(filter(None, (result.review_reason, label("missingScoreControl"))))
    return ReportedStep.model_validate({
        **report,
        "final_score": final_score,
        "constraint_applied": (
            final_score != result.score or report["recommended_technology"] != result.recommended_technology
            or report["human_control"] != result.human_control
        ),
    })


def _manual_recommendation(rationale: str) -> dict:
    return {
        "recommended_technology": "manual",
        "human_control": None,
        "rationale": label(rationale),
        "limitation": label("manualScoreLimitation"),
        "effect_hypothesis": label("manualScoreEffect"),
    }
