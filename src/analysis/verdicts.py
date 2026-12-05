"""Translate a policy-constrained score and technology into a user-facing verdict."""

from bisect import bisect_right
from pathlib import Path
from typing import Literal

from pydantic import BaseModel
from yaml import safe_load

from src.constraints.scoring import ReportedStep


Verdict = Literal[
    "script", "script_with_human_check", "ai_tool", "ai_with_human_review", "human_with_support", "ml_model", "human",
]

_CONFIG = Path(__file__).resolve().parents[2] / "config" / "scoring.yaml"
_SCORING = safe_load(_CONFIG.read_text(encoding="utf-8"))
_RULES = _SCORING["verdicts"]
_AUTOMATED = _SCORING["rules_baseline"]["already_automated"]
_FAMILIES = {
    technology: family
    for family, technologies in _RULES["technology_family"].items()
    for technology in technologies
}
_VERDICTS: dict[str, tuple[Verdict, ...]] = {
    "script": ("script", "script_with_human_check", "human_with_support", "human"),
    "ai": ("ai_tool", "ai_with_human_review", "human_with_support", "human"),
    "ml": ("ml_model", "ml_model", "ml_model", "human"),
    "human": ("human_with_support", "human_with_support", "human_with_support", "human"),
}


class StepVerdict(BaseModel):
    verdict: Verdict | None = None
    verdict_label: str | None = None
    already_automated: bool = False


def assess_verdict(step: dict, report: ReportedStep, diagnostic_signals: list[str]) -> StepVerdict:
    policy = step["automation_policy"]
    family = _FAMILIES[report.recommended_technology]
    already_automated = False
    if policy == "manual_only":
        verdict = "human"
    elif family == "none":
        already_automated = (
            policy == "allow"
            and step["role"] in _AUTOMATED["roles"]
            and step["processing_min"] <= _AUTOMATED["max_processing_min"]
            and not diagnostic_signals
        )
        verdict = "script" if already_automated else None
    else:
        band = bisect_right(_RULES["bands"], report.final_score)
        if policy == "human_review":
            band = max(band, 1)
        verdict = _VERDICTS[family][band]
    return StepVerdict(
        verdict=verdict,
        verdict_label=_RULES["labels_ru"][verdict] if verdict else None,
        already_automated=already_automated,
    )
