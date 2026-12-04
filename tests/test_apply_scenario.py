from copy import deepcopy
from dataclasses import asdict

import pytest

from src.case_data import load_example_processes, load_example_scenario
from src.kpi.calculator import calculate_metrics, compare_metrics
from src.to_be.scenario import apply_scenario
from src.validate.issues import InvalidDocument
from tests.test_kpi import REFERENCE_METRICS


def test_p03_example_to_be_and_delta_match_reference_and_preserve_graph():
    process = load_example_processes()["P001"]
    original = deepcopy(process)
    to_be = apply_scenario(process, load_example_scenario())
    metrics = calculate_metrics(to_be)

    assert asdict(metrics) == pytest.approx(REFERENCE_METRICS["P001_to_be"], abs=0.01)
    assert asdict(compare_metrics(calculate_metrics(process), metrics)) == pytest.approx(
        REFERENCE_METRICS["P001_delta"], abs=0.01
    )
    for source, copy in zip(process["steps"], to_be["steps"], strict=True):
        assert {k: v for k, v in copy.items() if k not in {"processing_min", "waiting_min"}} == {
            k: v for k, v in source.items() if k not in {"processing_min", "waiting_min"}
        }
    to_be["steps"][0]["next_steps"].clear()
    assert process == original


def test_p12_factors_are_based_on_original_and_processing_does_not_change_waiting():
    process = load_example_processes()["P001"]
    scenario = load_example_scenario()
    step = process["steps"][1]
    scenario["step_overrides"] = [{
        "step_id": step["step_id"],
        "technology": "manual",
        "rationale": "Проверка остаётся ручной.",
        "processing_factor": 0.5,
        "processing_assumption": "Пересмотрена последовательность ручных действий.",
    }]

    for _ in range(2):
        to_be = apply_scenario(process, scenario)
        assert to_be["steps"][1]["processing_min"] == 9
        assert to_be["steps"][1]["waiting_min"] == step["waiting_min"]
    assert step["processing_min"] == 18


def test_invalid_scenario_does_not_partially_apply():
    process = load_example_processes()["P001"]
    original = deepcopy(process)
    scenario = load_example_scenario()
    scenario["step_overrides"][-1]["step_id"] = "missing"

    with pytest.raises(InvalidDocument):
        apply_scenario(process, scenario)
    assert process == original
