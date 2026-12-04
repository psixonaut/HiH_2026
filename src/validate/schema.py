from collections.abc import Iterator
from math import isfinite

from jsonschema import Draft202012Validator
from jsonschema.exceptions import ValidationError

from src.i18n import message, schema_type_name
from src.validate.issues import ValidationIssue


def _message(error: ValidationError) -> str:
    rule = error.validator
    limit = error.validator_value
    match rule:
        case "required":
            missing = ", ".join(key for key in limit if key not in error.instance)
            return message(rule, fields=missing)
        case "type":
            return message(rule, type=schema_type_name(limit))
        case "minimum" | "maximum" | "minItems" | "maxItems":
            return message(rule, limit=limit)
        case "minLength" | "uniqueItems":
            return message(rule)
        case "enum":
            return message(rule, values=", ".join(limit))
        case "additionalProperties":
            extra = ", ".join(sorted(error.instance.keys() - error.schema["properties"].keys()))
            return message(rule, fields=extra)
        case "not":
            fields = ", ".join(limit["required"])
            return message(rule, fields=fields)
        case _:
            return message("invalid_schema")


def _nonfinite_issues(value: object, path: tuple = ()) -> Iterator[ValidationIssue]:
    if isinstance(value, float) and not isfinite(value):
        yield ValidationIssue(path, "non_finite", message("non_finite"))
    elif isinstance(value, dict):
        for key, child in value.items():
            yield from _nonfinite_issues(child, (*path, key))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from _nonfinite_issues(child, (*path, index))


def schema_issues(document: object, validator: Draft202012Validator) -> list[ValidationIssue]:
    return [
        *(
            ValidationIssue(tuple(error.absolute_path), error.validator, _message(error))
            for error in validator.iter_errors(document)
        ),
        *_nonfinite_issues(document),
    ]
