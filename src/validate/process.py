from jsonschema import Draft202012Validator

from src.case_data import load_process_schema
from src.i18n import message
from src.validate.issues import ValidationIssue
from src.validate.schema import schema_issues


_VALIDATOR = Draft202012Validator(load_process_schema())


def validate_process_schema(process: object) -> list[ValidationIssue]:
    """Return user-facing issues for an As-Is JSON document."""
    return schema_issues(process, _VALIDATOR)


def validate_process(process: object) -> list[ValidationIssue]:
    """Validate the schema before checking the graph."""
    issues = validate_process_schema(process)
    if issues:
        return issues

    steps = process["steps"]
    step_ids = [step["step_id"] for step in steps]
    known_ids = set(step_ids)
    seen = set()
    for index, step in enumerate(steps):
        step_id = step["step_id"]
        path = ("steps", index)
        if step_id in seen:
            issues.append(ValidationIssue(
                (*path, "step_id"), "duplicate_step_id", message("duplicate_process_step", step_id=step_id),
            ))
        seen.add(step_id)

        next_steps = step["next_steps"]
        unknown = [target for target in next_steps if target not in known_ids]
        if unknown:
            issues.extend(
                ValidationIssue(
                    (*path, "next_steps", target_index), "unknown_next_step",
                    message("unknown_next_step", step_id=target),
                )
                for target_index, target in enumerate(next_steps)
                if target not in known_ids
            )
        elif next_steps != step_ids[index + 1:index + 2]:
            expected = step_ids[index + 1:index + 2]
            description = (
                message("invalid_step_order", step_id=expected[0])
                if expected else message("terminal_step_has_transition")
            )
            issues.append(ValidationIssue((*path, "next_steps"), "invalid_step_order", description))

    return issues
