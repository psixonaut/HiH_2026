import json
from dataclasses import asdict
from pathlib import Path

import pytest

from src.case_data import load_example_processes
from src.kpi.calculator import calculate_metrics, compare_metrics


REFERENCE_METRICS = json.loads(
    (Path(__file__).resolve().parents[1] / "case_files/tests/expected_public_metrics.json")
    .read_text(encoding="utf-8")
)


@pytest.mark.parametrize("process_id", ["P001", "P002", "P003"])
def test_p02_and_p08_example_as_is_metrics(process_id):
    process = load_example_processes()[process_id]
    reference = REFERENCE_METRICS[f"{process_id}_as_is"]
    assert asdict(calculate_metrics(process)) == pytest.approx(reference, abs=0.01)


def test_waiting_and_diagnostic_error_rate_do_not_change_labor_cost():
    process = load_example_processes()["P001"]
    original = calculate_metrics(process)
    process["steps"][0]["waiting_min"] += 123
    process["steps"][0]["error_rate"] = 1
    changed = calculate_metrics(process)

    assert changed.cycle_minutes == original.cycle_minutes + 123
    assert changed.monthly_labor_hours == original.monthly_labor_hours
    assert changed.monthly_labor_cost_rub == original.monthly_labor_cost_rub


def test_zero_base_has_undefined_percentages_and_retains_negative_savings():
    process = load_example_processes()["P001"]
    changed = calculate_metrics(process)
    for step in process["steps"]:
        step.update(processing_min=0, waiting_min=0)

    delta = compare_metrics(calculate_metrics(process), changed)

    assert delta.active_reduction_percent is None
    assert delta.cycle_reduction_percent is None
    assert delta.gross_labor_saving_rub_per_month == -changed.monthly_labor_cost_rub
