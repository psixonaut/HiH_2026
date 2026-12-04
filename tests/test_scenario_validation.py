import pytest

from src.case_data import load_example_processes, load_example_scenario
from src.validate.scenario import validate_scenario


@pytest.fixture
def process_and_scenario():
    return load_example_processes()["P001"], load_example_scenario()


def test_example_scenario_is_valid(process_and_scenario):
    assert validate_scenario(*process_and_scenario) == []


@pytest.mark.parametrize("time", ["processing", "waiting"])
def test_p11_direct_value_and_factor_are_mutually_exclusive(process_and_scenario, time):
    process, scenario = process_and_scenario
    scenario["step_overrides"][0][f"{time}_factor"] = 0.5
    [issue] = validate_scenario(process, scenario)
    assert issue.path == ("step_overrides", 0)
    assert issue.code == "not"
    assert f"{time}_min" in issue.message
    assert f"{time}_factor" in issue.message


def test_p13_rejects_mismatched_process_unknown_step_and_duplicate_override(process_and_scenario):
    process, scenario = process_and_scenario
    scenario["process_id"] = "another-process"
    scenario["step_overrides"].append(scenario["step_overrides"][0].copy())
    scenario["step_overrides"][0]["step_id"] = "unknown-step"
    scenario["step_overrides"].append(scenario["step_overrides"][-1].copy())
    assert {issue.code for issue in validate_scenario(process, scenario)} == {
        "process_id_mismatch", "unknown_step_id", "duplicate_step_id",
    }


def test_p10_p14_and_p15_enforce_policy_and_independent_waiting_assumption(process_and_scenario):
    process, scenario = process_and_scenario
    policies = {step["step_id"]: step["automation_policy"] for step in process["steps"]}
    manual = next(item for item in scenario["step_overrides"] if policies[item["step_id"]] == "manual_only")
    manual["technology"] = "rules_api"
    manual["waiting_assumption"] = " "
    reviewed = next(item for item in scenario["step_overrides"] if "human_control" in item)
    reviewed.pop("human_control")

    assert {issue.code for issue in validate_scenario(process, scenario)} == {
        "manual_only", "human_control_required", "blank_explanation",
    }
