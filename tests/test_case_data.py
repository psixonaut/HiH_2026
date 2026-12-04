from src.case_data import (
    load_example_processes,
    load_example_scenario,
    load_process_schema,
    load_scenario_schema,
)


def test_loads_canonical_case_documents_from_another_directory(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    processes = load_example_processes()

    assert set(processes) == {"P001", "P002", "P003"}
    assert all(process["name"] and process["steps"] for process in processes.values())
    assert "steps" in load_process_schema()["properties"]
    assert "step_overrides" in load_scenario_schema()["properties"]
    assert load_example_scenario()["process_id"] in processes


def test_each_load_returns_an_independent_document():
    processes = load_example_processes()
    processes["P001"]["steps"].clear()
    assert load_example_processes()["P001"]["steps"]
