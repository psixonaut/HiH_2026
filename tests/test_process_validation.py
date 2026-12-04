import pytest

from src.case_data import load_example_processes
from src.validate.process import validate_process_schema


def test_p06_negative_processing_time_has_a_field_specific_error():
    process = load_example_processes()["P001"]
    process["steps"][0]["processing_min"] = -1

    [issue] = validate_process_schema(process)

    assert issue.path == ("steps", 0, "processing_min")
    assert issue.code == "minimum"
    assert "не меньше 0" in issue.message


def test_all_examples_match_the_schema_and_error_rate_is_optional():
    for process in load_example_processes().values():
        assert validate_process_schema(process) == []
        process["steps"][0].pop("error_rate", None)
        assert validate_process_schema(process) == []


@pytest.mark.parametrize("value", [float("nan"), float("inf")])
def test_validation_rejects_nonfinite_times(value):
    process = load_example_processes()["P001"]
    process["steps"][0]["processing_min"] = value
    assert any(issue.code == "non_finite" for issue in validate_process_schema(process))
