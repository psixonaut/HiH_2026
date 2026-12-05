"""Enforce As-Is automation policies on proposed technologies."""

from src.i18n import message
from src.validate.issues import ValidationIssue


MANUAL_TECHNOLOGIES = frozenset({"manual", "none"})


def scenario_policy_issues(step: dict, override: dict, path: tuple) -> list[ValidationIssue]:
    policy = step["automation_policy"]
    if policy == "manual_only":
        issues = []
        if override["technology"] not in MANUAL_TECHNOLOGIES:
            issues.append(ValidationIssue((*path, "technology"), "manual_only", message("manual_only")))
        original = step["processing_min"]
        if override.get("processing_min", original) < original:
            field = "processing_min"
        elif original > 0 and override.get("processing_factor", 1) < 1:
            field = "processing_factor"
        else:
            return issues
        issues.append(ValidationIssue(
            (*path, field), "manual_only_processing_reduction", message("manual_only_processing_reduction"),
        ))
        return issues
    if override["technology"] in MANUAL_TECHNOLOGIES:
        return []
    if policy == "human_review" and not override.get("human_control", "").strip():
        return [ValidationIssue(
            (*path, "human_control"), "human_control_required",
            message("human_control_required"),
        )]
    return []
