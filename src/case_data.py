"""Load the canonical, read-only case documents."""

import json
from pathlib import Path
from typing import Any


_CASE_DIR = Path(__file__).resolve().parents[1] / "case_files"


def _read_document(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as file:
        return json.load(file)


def load_process_schema() -> dict[str, Any]:
    return _read_document(_CASE_DIR / "process.schema.json")


def load_scenario_schema() -> dict[str, Any]:
    return _read_document(_CASE_DIR / "to_be.schema.json")


def load_example_processes() -> dict[str, dict[str, Any]]:
    processes = (_read_document(path) for path in sorted((_CASE_DIR / "processes").glob("*.json")))
    return {process["process_id"]: process for process in processes}


def load_example_scenario() -> dict[str, Any]:
    return _read_document(_CASE_DIR / "scenario_P001_to_be.json")
