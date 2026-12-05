"""Evaluate gross labor savings while changing one comparison input at a time."""

from src.kpi.calculator import calculate_metrics, compare_metrics
from src.to_be.comparison import Comparison


def labor_sensitivity(comparison: Comparison) -> dict:
    context = {key: comparison.comparison_context[key] for key in ("monthly_volume", "hourly_cost_rub")}
    volume = context["monthly_volume"]
    rate = context["hourly_cost_rub"]
    samples = {
        "monthly_volume": (max(1, (volume + 1) // 2), volume, (3 * volume + 1) // 2),
        "hourly_cost_rub": (rate / 2, rate, rate * 1.5),
    }
    result = {}
    for key, values in samples.items():
        points = []
        for value in dict.fromkeys(values):
            effective = context | {key: value}
            before = calculate_metrics(comparison.as_is | effective)
            after = calculate_metrics(comparison.to_be | effective)
            saving = compare_metrics(before, after).gross_labor_saving_rub_per_month
            points.append({"value": value, "gross_labor_saving_rub_per_month": saving})
        result[key] = points
    return result
