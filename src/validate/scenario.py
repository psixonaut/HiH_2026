from jsonschema import Draft202012Validator

from src.case_data import load_scenario_schema
from src.constraints.scenario import technology_issues
from src.validate.issues import ValidationIssue
from src.validate.schema import schema_issues


_VALIDATOR = Draft202012Validator(load_scenario_schema())


def validate_scenario(process: dict, scenario: object) -> list[ValidationIssue]:
    """Validate a scenario against an already validated As-Is process."""
    issues = schema_issues(scenario, _VALIDATOR)
    if issues:
        return issues

    if scenario["process_id"] != process["process_id"]:
        issues.append(ValidationIssue(
            ("process_id",), "process_id_mismatch", "Сценарий относится к другому процессу.",
        ))

    steps = {step["step_id"]: step for step in process["steps"]}
    seen = set()
    for index, override in enumerate(scenario["step_overrides"]):
        path = ("step_overrides", index)
        step_id = override["step_id"]
        if step_id in seen:
            issues.append(ValidationIssue(
                (*path, "step_id"), "duplicate_step_id", "Изменения для шага уже заданы.",
            ))
        seen.add(step_id)

        if step_id not in steps:
            issues.append(ValidationIssue(
                (*path, "step_id"), "unknown_step_id", "В исходном процессе нет такого шага.",
            ))
        else:
            issues.extend(technology_issues(steps[step_id]["automation_policy"], override, path))

        for field in ("rationale", "processing_assumption", "waiting_assumption"):
            if field in override and not override[field].strip():
                issues.append(ValidationIssue(
                    (*path, field), "blank_explanation", "Добавьте содержательное пояснение.",
                ))

    return issues
