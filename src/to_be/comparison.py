"""Recalculate scenarios against a reproducible As-Is snapshot."""

import json
from dataclasses import dataclass

from src.kpi.calculator import MetricChanges, ProcessMetrics, calculate_metrics, compare_metrics
from src.to_be.scenario import apply_scenario
from src.validate.issues import InvalidDocument
from src.validate.process import validate_process


@dataclass(frozen=True)
class Comparison:
    as_is: dict
    to_be: dict
    comparison_context: dict
    as_is_metrics: ProcessMetrics
    to_be_metrics: ProcessMetrics
    delta: MetricChanges
    waiting_saved_per_case_min: float


@dataclass(frozen=True)
class ProcessSnapshot:
    _original: str

    @classmethod
    def capture(cls, process: object) -> "ProcessSnapshot":
        issues = validate_process(process)
        if issues:
            raise InvalidDocument(issues)
        return cls(json.dumps(process, ensure_ascii=False, allow_nan=False))

    def read(self) -> dict:
        return json.loads(self._original)

    def compare(self, scenario: object) -> Comparison:
        as_is = self.read()
        to_be = apply_scenario(as_is, scenario)
        overrides = scenario.get("comparison_context", {})
        return _compare(as_is, to_be, overrides)

    def reset(self) -> Comparison:
        return _compare(self.read(), self.read(), {})


def _compare(as_is: dict, to_be: dict, overrides: dict) -> Comparison:
    baseline = {key: as_is[key] for key in ("monthly_volume", "hourly_cost_rub")}
    effective = baseline | overrides
    before = calculate_metrics(as_is | effective)
    after = calculate_metrics(to_be | effective)
    return Comparison(
        as_is=as_is,
        to_be=to_be,
        comparison_context={**effective, "active": bool(overrides)},
        as_is_metrics=before,
        to_be_metrics=after,
        delta=compare_metrics(before, after),
        waiting_saved_per_case_min=before.waiting_minutes - after.waiting_minutes,
    )
