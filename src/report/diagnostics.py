"""Flag input values at or above the configured review thresholds."""

import json
from dataclasses import dataclass
from pathlib import Path


_CONFIG = Path(__file__).resolve().parents[2] / "config" / "diagnostics.json"
_THRESHOLDS = json.loads(_CONFIG.read_text(encoding="utf-8"))


@dataclass(frozen=True)
class Diagnostics:
    thresholds: dict[str, float]
    signals_by_step: dict[str, list[str]]


def diagnostic_thresholds() -> dict[str, float]:
    return _THRESHOLDS.copy()


def diagnose_process(process: dict) -> Diagnostics:
    signals = {
        step["step_id"]: [
            field for field, threshold in _THRESHOLDS.items()
            if field in step and step[field] >= threshold
        ]
        for step in process["steps"]
    }
    return Diagnostics(
        thresholds=diagnostic_thresholds(),
        signals_by_step={step_id: fields for step_id, fields in signals.items() if fields},
    )
