"""Turn final recommendations into a scenario with explicit timing hypotheses."""

from src.i18n import label
from src.report.scoring import ScoringReport


# Illustrative starting points for comparison. These factors are editable in the scenario.
_ACTIVE_FACTORS = {
    "rules_api": 0.80,
    "template_automation": 0.80,
    "rpa": 0.85,
    "ocr_llm_human_review": 0.90,
    "llm_assistant": 0.90,
    "classic_ml": 0.90,
}


def propose_scenario(process: dict, report: ScoringReport) -> dict | None:
    overrides = []
    for step, score in zip(process["steps"], report.steps, strict=True):
        factor = _ACTIVE_FACTORS.get(score.recommended_technology)
        if (factor is None or score.verdict == "human" or score.already_automated
                or step["automation_policy"] == "manual_only" or step["processing_min"] <= 0):
            continue
        if score.human_control_required or step["automation_policy"] == "human_review":
            if not score.human_control:
                continue
            factor = max(factor, 0.90)
        override = {
            "step_id": step["step_id"],
            "technology": score.recommended_technology,
            "rationale": score.rationale,
            "processing_factor": factor,
            "processing_assumption": label("proposedActiveAssumption").format(percent=round(factor * 100)),
        }
        if score.human_control:
            override["human_control"] = score.human_control
        overrides.append(override)

    if not overrides:
        return None
    return {
        "process_id": process["process_id"],
        "scenario_id": "proposed-timing-variant",
        "name": label("proposedVariantName"),
        "step_overrides": overrides,
    }
