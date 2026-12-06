"""Apply the app's deterministic checks for last-resort classic ML."""

from pathlib import Path

from pydantic import BaseModel
from yaml import safe_load

from src.constraints.scenario import MANUAL_TECHNOLOGIES
from src.i18n import label
from src.scoring.contract import StepScore
from src.scoring.evidence import verify_evidence


_PATH = Path(__file__).resolve().parents[2] / "config" / "scoring.yaml"
_CONFIG = safe_load(_PATH.read_text(encoding="utf-8"))
_RULES = _CONFIG["classic_ml"]
_PRIORS = _CONFIG["rules_baseline"]["technology_prior"]
_SIGNAL_FIELDS = {"heavy_active": "processing_min", "high_error_rate": "error_rate"}


class ClassicMLAssessment(BaseModel):
    why_not_simpler: str | None = None
    technology_adjustment: str | None = None
    classic_ml_cost_note: str | None = None


def assess_classic_ml(
    process: dict, step: dict, result: StepScore, signals: list[str], explanation: object = None,
) -> tuple[StepScore, ClassicMLAssessment]:
    if result.recommended_technology != "classic_ml":
        return result, ClassicMLAssessment()

    reasons = []
    policy = step["automation_policy"]
    if policy in _RULES["forbidden_for_policies"]:
        reasons.append(label("classicMLPolicy"))
    if step["action_type"] == "rule_check":
        reasons.append(label("classicMLRuleCheck"))
    if result.source == "rules_fallback":
        reasons.append(label("classicMLBaseline"))
    qualifying_signals = set(signals).intersection(_RULES["require_signal_any_of"])
    if not qualifying_signals:
        reasons.append(label("classicMLMissingSignal"))
    if process["monthly_volume"] < _RULES["min_monthly_volume"]:
        reasons.append(label("classicMLVolume").format(minimum=_RULES["min_monthly_volume"]))

    why = explanation.strip() if isinstance(explanation, str) else ""
    if _RULES["require_why_not_simpler"]:
        checked = verify_evidence(process, step["step_id"], result.verified_evidence)
        step_fields = {
            citation.field.rsplit(".", 1)[-1]
            for citation in checked.verified_evidence if citation.field.startswith("steps[")
        }
        description_supports_ml = any(
            citation.field.startswith("steps[") and citation.field.endswith(".description")
            and citation.supports == "AI-suitable" for citation in checked.verified_evidence
        )
        metric_fields = {_SIGNAL_FIELDS[signal] for signal in qualifying_signals}
        if not why or not description_supports_ml or not step_fields.intersection(metric_fields):
            reasons.append(label("classicMLMissingReason"))
    if not reasons:
        return result, ClassicMLAssessment(why_not_simpler=why or None, classic_ml_cost_note=_RULES["cost_note_ru"])

    alternative = _PRIORS[step["action_type"]]
    if (
        policy in _RULES["forbidden_for_policies"]
        or alternative == "classic_ml"
        or (policy == "human_review" and alternative not in MANUAL_TECHNOLOGIES and not result.human_control)
    ):
        alternative = "manual"
    return result.model_copy(update={
        "recommended_technology": alternative,
        "rationale": label("classicMLAlternative"),
        "limitation": label("classicMLAlternativeLimit"),
        "effect_hypothesis": label("classicMLAlternativeEffect"),
    }), ClassicMLAssessment(technology_adjustment=" ".join(reasons))
