import pytest
from fastapi.testclient import TestClient

from src.app.main import app
from src.case_data import load_example_processes, load_example_scenario


client = TestClient(app)


def test_health():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_workbench_and_russian_labels_are_served_locally():
    assert 'id="process-graph"' in client.get("/").text
    assert client.get("/static/workbench.js").status_code == 200
    assert client.get("/i18n/ru.json").json()["appName"] == "Архитектор процессов"


def test_workbench_examples_are_canonical_processes_and_use_normal_import():
    response = client.get("/api/processes/examples")
    assert response.status_code == 200
    examples = response.json()
    assert {process["process_id"]: process for process in examples} == load_example_processes()
    for example in examples:
        upload = client.post("/api/processes", json=example)
        assert upload.status_code == 201
        assert upload.json()["as_is"] == example


def test_about_shows_active_thresholds_and_discloses_development_mode():
    response = client.get("/about")
    assert response.status_code == 200
    for criterion in ("Длительное ожидание ≥ 30 мин · ≥ 15 % времени цикла", "Высокая доля ошибок ≥ 5 %",
                      "Высокая активная нагрузка ≥ 10 мин · ≥ 25 % активного времени"):
        assert criterion in response.text
    assert "rules_fallback" in response.text
    assert 'href="/about"' in client.get("/").text


def test_p01_upload_stores_an_isolated_validated_snapshot():
    process = load_example_processes()["P001"]
    response = client.post("/api/processes", json=process)

    assert response.status_code == 201
    data = response.json()
    assert data["as_is"] == process
    steps = data["as_is"]["steps"]
    assert len(steps) == 6
    assert sum(len(step["next_steps"]) for step in steps) == 5
    assert data["as_is_metrics"]["cycle_minutes"] == 313
    assert app.state.snapshots[data["session_id"]].read() == process


def test_upload_returns_plain_language_schema_and_graph_errors():
    process = load_example_processes()["P001"]
    process["steps"][0]["processing_min"] = -1
    response = client.post("/api/processes", json=process)
    assert response.status_code == 422
    [issue] = response.json()["issues"]
    assert issue["code"] == "minimum"
    assert "не меньше 0" in issue["message"]

    process["steps"][0]["processing_min"] = 0
    process["steps"][0]["next_steps"] = ["missing"]
    response = client.post("/api/processes", json=process)
    assert response.status_code == 422
    assert response.json()["issues"][0]["code"] == "unknown_next_step"


def test_upload_returns_plain_language_json_parse_error():
    response = client.post("/api/processes", content='{"steps":')
    assert response.status_code == 422
    [issue] = response.json()["issues"]
    assert issue["code"] == "invalid_json"
    assert "Строка 1" in issue["message"]


def test_english_workbench_localizes_errors_without_changing_the_default():
    options = {"content": '{"steps":'}
    english = client.post("/api/processes", headers={"X-Workbench-Language": "en"}, **options)
    russian = client.post("/api/processes", **options)

    assert english.status_code == russian.status_code == 422
    assert "Line 1" in english.json()["issues"][0]["message"]
    assert "Строка 1" in russian.json()["issues"][0]["message"]
    about = client.get("/about?lang=en").text
    assert '<html lang="en">' in about
    assert "Analysis methodology" in about
    assert '<html lang="ru">' in client.get("/about?lang=unsupported").text


def test_csv_round_trip_and_normal_process_validation():
    process = load_example_processes()["P001"]
    process["name"] = '=SUM(1,2), "цитата"\nновая строка'
    process["description"] = ""
    process["steps"][0]["description"] = "'буквальный апостроф"
    upload = client.post("/api/processes", json=process).json()
    exported = client.get(f"/api/processes/{upload['session_id']}/steps.csv")
    assert exported.status_code == 200
    assert "'=SUM" in exported.text
    imported = client.post("/api/processes/csv", content=exported.content)
    assert imported.status_code == 201
    assert imported.json()["as_is"] == process
    assert imported.json()["as_is_metrics"] == upload["as_is_metrics"]

    updated = exported.content.replace(b",s2\r\n", b",missing\r\n", 1)
    invalid = client.post("/api/processes/csv", content=updated)
    assert invalid.status_code == 422
    assert invalid.json()["issues"][0]["code"] == "unknown_next_step"


def test_scenario_api_imports_case_sample_and_rejects_missing_human_control():
    process = load_example_processes()["P001"]
    upload = client.post("/api/processes", json=process).json()
    url = f"/api/processes/{upload['session_id']}/scenario"
    scenario = load_example_scenario()
    response = client.post(url, json=scenario)

    assert response.status_code == 200
    result = response.json()
    assert result["comparison"]["as_is"] == process
    assert result["comparison"]["to_be_metrics"]["cycle_minutes"] == 248
    assert result["comparison"]["waiting_saved_per_case_min"] == 39
    assert result["comparison"]["delta"]["gross_labor_saving_rub_per_month"] == 520_000
    assert result["scenario"] == scenario

    next(item for item in scenario["step_overrides"] if "human_control" in item).pop("human_control")
    response = client.post(url, json=scenario)
    assert response.status_code == 422
    assert response.json()["issues"][0]["code"] == "human_control_required"


def test_scenario_api_recalculates_both_sides_and_can_reset():
    process = load_example_processes()["P001"]
    upload = client.post("/api/processes", json=process).json()
    url = f"/api/processes/{upload['session_id']}"
    scenario = load_example_scenario()
    scenario["comparison_context"] = {"monthly_volume": 2000, "hourly_cost_rub": 1500}

    response = client.post(f"{url}/scenario", json=scenario)
    assert response.status_code == 200
    result = response.json()["comparison"]
    assert result["comparison_context"]["active"]
    assert result["as_is_metrics"]["monthly_labor_cost_rub"] == 3_400_000
    assert result["to_be_metrics"]["monthly_labor_cost_rub"] == 2_100_000

    response = client.post(f"{url}/reset")
    assert response.status_code == 200
    reset = response.json()
    assert reset["as_is"] == reset["to_be"] == process
    assert reset["as_is_metrics"] == reset["to_be_metrics"] == upload["as_is_metrics"]
    assert not reset["comparison_context"]["active"]


def test_sensitivity_varies_one_input_and_leaves_the_snapshot_intact():
    process = load_example_processes()["P001"]
    session = client.post("/api/processes", json=process).json()["session_id"]
    url = f"/api/processes/{session}"
    scenario = load_example_scenario()
    chart = client.post(f"{url}/sensitivity", json=scenario).json()

    assert [point["value"] for point in chart["monthly_volume"]] == [500, 1000, 1500]
    assert [point["value"] for point in chart["hourly_cost_rub"]] == [600, 1200, 1800]
    for points in chart.values():
        assert [point["gross_labor_saving_rub_per_month"] for point in points] == pytest.approx(
            [260_000, 520_000, 780_000], abs=0.01
        )
    assert client.post(f"{url}/reset").json()["as_is"] == process


def test_graph_draft_has_validation_without_installing_a_snapshot():
    process = load_example_processes()["P001"]
    sessions_before = set(app.state.snapshots)
    assert client.post("/api/processes/graph-draft/validate", json=process).json() == {"valid": True}

    process["steps"][0]["next_steps"] = ["missing"]
    response = client.post("/api/processes/graph-draft/validate", json=process)
    assert response.status_code == 422
    assert response.json()["issues"][0]["code"] == "unknown_next_step"
    assert set(app.state.snapshots) == sessions_before


@pytest.mark.parametrize("field", ["processing_min", "processing_factor"])
def test_p10_manual_step_cannot_reduce_active_time_but_can_reduce_waiting(field):
    process = load_example_processes()["P002"]
    upload = client.post("/api/processes", json=process).json()
    url = f"/api/processes/{upload['session_id']}/scenario"
    manual = next(step for step in process["steps"] if step["automation_policy"] == "manual_only")
    override = {
        "step_id": manual["step_id"], "technology": "manual", "rationale": "Операция выполняется вручную.",
        "waiting_min": 0, "waiting_assumption": "Передать задачу исполнителю вне очереди.",
        field: 0, "processing_assumption": "Этап полностью автоматизирован.",
    }
    scenario = {"scenario_id": "p10", "name": "Проверка политики", "process_id": process["process_id"],
                "step_overrides": [override]}
    response = client.post(url, json=scenario)
    assert response.status_code == 422
    [issue] = response.json()["issues"]
    assert issue["code"] == "manual_only_processing_reduction"
    assert issue["path"] == ["step_overrides", 0, field]

    override.pop(field)
    override.pop("processing_assumption")
    response = client.post(url, json=scenario)
    assert response.status_code == 200
    steps = response.json()["comparison"]["to_be"]["steps"]
    changed = next(step for step in steps if step["step_id"] == manual["step_id"])
    assert changed["processing_min"] == manual["processing_min"]
    assert changed["waiting_min"] == 0 < manual["waiting_min"]


@pytest.mark.parametrize(("process_id", "expected"), [
    ("P001", {"s2": ["high_error_rate", "heavy_active"], "s4": ["long_wait"], "s5": ["long_wait"]}),
    ("P002", {"s1": ["heavy_active"], "s3": ["high_error_rate", "heavy_active"], "s4": ["long_wait"]}),
    ("P003", {}),
])
def test_q7_signals_on_canonical_examples(process_id, expected):
    process = load_example_processes()[process_id]
    response = client.post("/api/processes", json=process)

    assert response.status_code == 201
    assert response.json()["diagnostics"]["signals_by_step"] == expected


def test_diagnostics_disclose_thresholds_and_flag_equal_values():
    process = load_example_processes()["P003"]
    first, second, *_ = process["steps"]
    for step in process["steps"]:
        step["processing_min"] = step["waiting_min"] = 0
        step.pop("error_rate")
    first["waiting_min"] = 30
    second["waiting_min"] = 170
    result = client.post("/api/processes", json=process).json()["diagnostics"]
    assert result["signals_by_step"][first["step_id"]] == ["long_wait"]
    assert result["shares_by_step"][first["step_id"]]["long_wait"] == 0.15
    second["waiting_min"] = 171
    result = client.post("/api/processes", json=process).json()["diagnostics"]
    assert first["step_id"] not in result["signals_by_step"]
