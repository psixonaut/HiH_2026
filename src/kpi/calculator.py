"""Published KPI formulas for a validated linear process."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ProcessMetrics:
    active_minutes: float
    waiting_minutes: float
    cycle_minutes: float
    monthly_labor_hours: float
    monthly_labor_cost_rub: float


@dataclass(frozen=True)
class MetricChanges:
    active_saved_per_case_min: float
    cycle_saved_per_case_min: float
    monthly_labor_hours_saved: float
    gross_labor_saving_rub_per_month: float
    active_reduction_percent: float | None
    cycle_reduction_percent: float | None


def calculate_metrics(process: dict) -> ProcessMetrics:
    active = sum(step["processing_min"] for step in process["steps"])
    waiting = sum(step["waiting_min"] for step in process["steps"])
    labor_hours = process["monthly_volume"] * active / 60
    return ProcessMetrics(
        active_minutes=active,
        waiting_minutes=waiting,
        cycle_minutes=active + waiting,
        monthly_labor_hours=labor_hours,
        monthly_labor_cost_rub=labor_hours * process["hourly_cost_rub"],
    )


def compare_metrics(as_is: ProcessMetrics, to_be: ProcessMetrics) -> MetricChanges:
    active_saved = as_is.active_minutes - to_be.active_minutes
    cycle_saved = as_is.cycle_minutes - to_be.cycle_minutes
    return MetricChanges(
        active_saved_per_case_min=active_saved,
        cycle_saved_per_case_min=cycle_saved,
        monthly_labor_hours_saved=as_is.monthly_labor_hours - to_be.monthly_labor_hours,
        gross_labor_saving_rub_per_month=as_is.monthly_labor_cost_rub - to_be.monthly_labor_cost_rub,
        active_reduction_percent=(active_saved / as_is.active_minutes * 100 if as_is.active_minutes else None),
        cycle_reduction_percent=(cycle_saved / as_is.cycle_minutes * 100 if as_is.cycle_minutes else None),
    )
