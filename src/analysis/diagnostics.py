"""Evaluate the configured diagnostic rules against the original process."""

from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Literal

from yaml import safe_load


_CONFIG = Path(__file__).resolve().parents[2] / "config" / "scoring.yaml"
_RULES = safe_load(_CONFIG.read_text(encoding="utf-8"))["problem_detection"]


@dataclass(frozen=True)
class SignalRule:
    field: Literal["waiting_min", "processing_min", "error_rate"]
    minimum: float
    share_basis: Literal["cycle", "active"] | None = None
    share_minimum: float | None = None


@dataclass(frozen=True)
class Diagnostics:
    thresholds: dict[str, float]
    signals_by_step: dict[str, list[str]]
    criteria: dict[str, SignalRule]
    shares_by_step: dict[str, dict[str, float]]


def diagnostic_criteria() -> dict[str, SignalRule]:
    waiting = _RULES["long_wait"]
    active = _RULES["heavy_active"]
    return {
        "long_wait": SignalRule("waiting_min", waiting["min_waiting_min"], "cycle", waiting["min_share_of_cycle"]),
        "high_error_rate": SignalRule("error_rate", _RULES["high_error_rate"]["min_error_rate"]),
        "heavy_active": SignalRule("processing_min", active["min_processing_min"], "active", active["min_share_of_active"]),
    }


def diagnose_process(process: dict) -> Diagnostics:
    steps = process["steps"]
    active = sum(Decimal(str(step["processing_min"])) for step in steps)
    cycle = active + sum(Decimal(str(step["waiting_min"])) for step in steps)
    totals = {"active": active, "cycle": cycle}
    criteria = diagnostic_criteria()
    signals_by_step = {}
    shares_by_step = {}
    for step in steps:
        step_id = step["step_id"]
        for signal, rule in criteria.items():
            if rule.field not in step:
                continue
            observed = Decimal(str(step[rule.field]))
            if observed < Decimal(str(rule.minimum)):
                continue
            if rule.share_basis is not None:
                total = totals[rule.share_basis]
                if not total or observed < Decimal(str(rule.share_minimum)) * total:
                    continue
                shares_by_step.setdefault(step_id, {})[signal] = float(observed / total)
            signals_by_step.setdefault(step_id, []).append(signal)
    return Diagnostics(
        thresholds={rule.field: rule.minimum for rule in criteria.values()},
        signals_by_step=signals_by_step,
        criteria=criteria,
        shares_by_step=shares_by_step,
    )
