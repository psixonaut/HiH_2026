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
    human_control_required: bool


class MissingHumanControl(ValueError):
    """A scorer suggested an automated action without the required human check."""


def apply_scoring_policy(step: dict, result: StepScore, *, keep_control: bool = False) -> ReportedStep:
    policy = step["automation_policy"]
    if result.step_id != step["step_id"] or result.automation_policy != policy:
        raise ValueError("Scoring result does not match the input step")

    report = result.model_dump(include=set(StepScore.model_fields))
    final_score = result.score
    if policy == "manual_only":
        final_score = _MANUAL_SCORE
        if result.recommended_technology != "manual":
            report.update(_manual_recommendation("manualScoreRationale"))
    if policy == "human_review":
        final_score = max(result.score, _HUMAN_REVIEW_FLOOR)
    control_required = policy == "human_review" and (
        report["recommended_technology"] not in MANUAL_TECHNOLOGIES or result.human_control is not None
    )
    if keep_control and policy != "manual_only" and result.human_control:
        control_required = True
    if control_required and not result.human_control:
        raise MissingHumanControl(label("missingScoreControl"))
    report["human_control"] = result.human_control if control_required else None
    return ReportedStep.model_validate({
        **report,
        "final_score": final_score,
        "human_control_required": control_required,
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
