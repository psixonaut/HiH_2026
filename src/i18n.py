"""Share workbench and API messages, with Russian as the default locale."""

import json
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path


_CATALOG = Path(__file__).resolve().parent / "app" / "i18n"
_LABELS = {lang: json.loads((_CATALOG / f"{lang}.json").read_text(encoding="utf-8")) for lang in ("ru", "en")}
_LANGUAGE = ContextVar("workbench_language", default="ru")


def current_language() -> str:
    return _LANGUAGE.get()


@contextmanager
def workbench_language(language: str | None):
    token = _LANGUAGE.set(language if language in _LABELS else "ru")
    try:
        yield
    finally:
        _LANGUAGE.reset(token)


def label(key: str) -> str:
    return _LABELS[current_language()][key]


def message(key: str, **values: object) -> str:
    return label("messages")[key].format(**values)


def schema_type_name(key: str) -> str:
    return label("schemaTypes")[key]
