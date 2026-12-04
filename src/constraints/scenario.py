"""Enforce As-Is automation policies on proposed technologies."""

from src.validate.issues import ValidationIssue


_MANUAL_TECHNOLOGIES = {"manual", "none"}


def technology_issues(policy: str, override: dict, path: tuple) -> list[ValidationIssue]:
    if override["technology"] in _MANUAL_TECHNOLOGIES:
        return []
    if policy == "manual_only":
        return [ValidationIssue(
            (*path, "technology"), "manual_only",
            "Ручной этап допускает только технологии manual и none.",
        )]
    if policy == "human_review" and not override.get("human_control", "").strip():
        return [ValidationIssue(
            (*path, "human_control"), "human_control_required",
            "Укажите, кто и как проверяет результат до принятия решения.",
        )]
    return []
