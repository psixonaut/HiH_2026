"""Enforce As-Is automation policies on proposed technologies."""

from src.i18n import message
from src.validate.issues import ValidationIssue


_MANUAL_TECHNOLOGIES = {"manual", "none"}


def technology_issues(policy: str, override: dict, path: tuple) -> list[ValidationIssue]:
    if override["technology"] in _MANUAL_TECHNOLOGIES:
        return []
    if policy == "manual_only":
        return [ValidationIssue(
            (*path, "technology"), "manual_only",
            message("manual_only"),
        )]
    if policy == "human_review" and not override.get("human_control", "").strip():
        return [ValidationIssue(
            (*path, "human_control"), "human_control_required",
            message("human_control_required"),
        )]
    return []
