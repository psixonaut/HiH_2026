import pytest

from src.case_data import load_example_processes, load_example_scenario
from src.to_be.comparison import ProcessSnapshot


def test_p04_override_volume_changes_monthly_metrics_for_both_sides():
    snapshot = ProcessSnapshot.capture(load_example_processes()["P001"])
    scenario = load_example_scenario()
    baseline = snapshot.compare(scenario)
    scenario["comparison_context"] = {"monthly_volume": baseline.as_is["monthly_volume"] * 2}
    comparison = snapshot.compare(scenario)

    for before, after in (
        (baseline.as_is_metrics, comparison.as_is_metrics),
        (baseline.to_be_metrics, comparison.to_be_metrics),
    ):
        assert after.cycle_minutes == before.cycle_minutes
        assert after.monthly_labor_hours == pytest.approx(before.monthly_labor_hours * 2)
        assert after.monthly_labor_cost_rub == pytest.approx(before.monthly_labor_cost_rub * 2)
    assert comparison.comparison_context["active"]
    assert comparison.as_is["monthly_volume"] == baseline.as_is["monthly_volume"]


def test_p05_override_rate_changes_only_cost_for_both_sides():
    snapshot = ProcessSnapshot.capture(load_example_processes()["P001"])
    scenario = load_example_scenario()
    baseline = snapshot.compare(scenario)
    scenario["comparison_context"] = {"hourly_cost_rub": baseline.as_is["hourly_cost_rub"] * 1.25}
    comparison = snapshot.compare(scenario)

    for before, after in (
        (baseline.as_is_metrics, comparison.as_is_metrics),
        (baseline.to_be_metrics, comparison.to_be_metrics),
    ):
        assert after.cycle_minutes == before.cycle_minutes
        assert after.monthly_labor_hours == before.monthly_labor_hours
        assert after.monthly_labor_cost_rub == pytest.approx(before.monthly_labor_cost_rub * 1.25)


def test_p16_reset_restores_original_after_scenario_and_caller_mutation():
    original = load_example_processes()["P001"]
    process = load_example_processes()["P001"]
    snapshot = ProcessSnapshot.capture(process)

    scenario = load_example_scenario()
    scenario["comparison_context"] = {"monthly_volume": 1, "hourly_cost_rub": 0}
    comparison = snapshot.compare(scenario)
    assert comparison.as_is_metrics != comparison.to_be_metrics
    process["steps"].clear()
    comparison.as_is["steps"].clear()

    reset = snapshot.reset()
    assert reset.as_is == reset.to_be == original
    assert reset.as_is_metrics == reset.to_be_metrics
    assert reset.comparison_context == {
        "active": False,
        "monthly_volume": original["monthly_volume"],
        "hourly_cost_rub": original["hourly_cost_rub"],
    }
