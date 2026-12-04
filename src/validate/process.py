from jsonschema import Draft202012Validator

from src.case_data import load_process_schema
from src.validate.issues import ValidationIssue
from src.validate.schema import schema_issues


_VALIDATOR = Draft202012Validator(load_process_schema())


def validate_process_schema(process: object) -> list[ValidationIssue]:
    """Return user-facing issues for an As-Is JSON document."""
    return schema_issues(process, _VALIDATOR)
