"""Validate a proposed catalog tool or resolve one through the configured fallback."""

import logging
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ValidationError
from yaml import safe_load

from src.analysis.verdicts import StepVerdict
from src.constraints.scoring import ReportedStep
from src.scoring.contract import Text


_PATH = Path(__file__).resolve().parents[2] / "config" / "ai_tools.yaml"
_CATALOG = safe_load(_PATH.read_text(encoding="utf-8"))
_AI_VERDICTS = {"ai_tool", "ai_with_human_review", "human_with_support"}
logger = logging.getLogger(__name__)


class SuggestedTool(BaseModel):
    id: Text
    reason: Text


class ToolAssessment(BaseModel):
    suggested_ai_tool: SuggestedTool | None = None
    tool_suggestion_source: Literal["models", "rules_fallback"] | None = None
    tool_suggestion_name: str | None = None
    tool_suggestion_disclaimer: str | None = None


def assess_tool(
    action_type: str, report: ReportedStep, verdict: StepVerdict, proposal: object = None,
) -> ToolAssessment:
    technology = report.recommended_technology
    if (
        not _CATALOG["enabled"]
        or verdict.verdict not in _AI_VERDICTS
        or technology not in _CATALOG["applies_to_technologies"]
        or report.automation_policy == "manual_only"
        or (report.human_control_required and not report.human_control)
    ):
        return ToolAssessment()

    if report.source == "rules_fallback" or report.model_issues.get("arbiter") in {"unavailable", "timeout"}:
        tool = _fallback_tool(technology, action_type)
        source = "rules_fallback"
    else:
        if proposal is None:
            return ToolAssessment()
        try:
            tool = SuggestedTool.model_validate(proposal, from_attributes=True)
        except ValidationError:
            logger.warning("Dropped malformed AI tool suggestion")
            return ToolAssessment()
        source = "models"

    profile = _CATALOG["tools"].get(tool.id)
    if profile is None:
        logger.warning("Dropped AI tool suggestion with an unknown catalog ID")
        return ToolAssessment()
    return ToolAssessment(
        suggested_ai_tool=tool,
        tool_suggestion_source=source,
        tool_suggestion_name=profile["display_name"],
        tool_suggestion_disclaimer=_CATALOG["disclaimer_ru"],
    )


def _fallback_tool(technology: str, action_type: str) -> SuggestedTool:
    for rule in _CATALOG["rules"]:
        when = rule["when"]
        if when["technology"] == technology and ("action_type" not in when or action_type in when["action_type"]):
            return SuggestedTool(id=rule["tool"], reason=rule["reason_ru"])
    return SuggestedTool(id=_CATALOG["default_tool"], reason=_CATALOG["default_reason_ru"])
