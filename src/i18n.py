"""Use the same Russian message catalog for API errors and the workbench."""

import json
from pathlib import Path


_CATALOG = Path(__file__).resolve().parent / "app" / "i18n" / "ru.json"
_LABELS = json.loads(_CATALOG.read_text(encoding="utf-8"))


def label(key: str) -> str:
    return _LABELS[key]


def message(key: str, **values: object) -> str:
    return _LABELS["messages"][key].format(**values)


def schema_type_name(key: str) -> str:
    return _LABELS["schemaTypes"][key]
