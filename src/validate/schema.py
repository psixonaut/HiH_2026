from collections.abc import Iterator
from math import isfinite

from jsonschema import Draft202012Validator
from jsonschema.exceptions import ValidationError

from src.validate.issues import ValidationIssue


_TYPES = {
    "object": "объект",
    "array": "массив",
    "string": "строка",
    "number": "число",
    "integer": "целое число",
}


def _message(error: ValidationError) -> str:
    limit = error.validator_value
    match error.validator:
        case "required":
            missing = ", ".join(key for key in limit if key not in error.instance)
            return f"Добавьте обязательные поля: {missing}."
        case "type":
            return f"Ожидаемый тип: {_TYPES[limit]}."
        case "minimum":
            return f"Значение должно быть не меньше {limit}."
        case "maximum":
            return f"Значение должно быть не больше {limit}."
        case "minItems":
            return f"Требуется как минимум {limit} элемент(ов)."
        case "maxItems":
            return f"Допускается не больше {limit} элементов."
        case "minLength":
            return "Введите непустую строку."
        case "uniqueItems":
            return "Элементы массива должны быть уникальными."
        case "enum":
            return f"Выберите допустимое значение: {', '.join(limit)}."
        case "additionalProperties":
            extra = ", ".join(sorted(error.instance.keys() - error.schema["properties"].keys()))
            return f"Удалите неизвестные поля: {extra}."
        case "not":
            fields = ", ".join(limit["required"])
            return f"Укажите только одно из полей: {fields}."
        case _:
            return "Значение не соответствует схеме."


def _nonfinite_issues(value: object, path: tuple = ()) -> Iterator[ValidationIssue]:
    if isinstance(value, float) and not isfinite(value):
        yield ValidationIssue(path, "non_finite", "Введите конечное число.")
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
