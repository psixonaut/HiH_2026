from fastapi.testclient import TestClient

from src.app.main import app
from src.case_data import load_example_processes


client = TestClient(app)


def test_health():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_workbench_and_russian_labels_are_served_locally():
    assert 'id="process-graph"' in client.get("/").text
    assert client.get("/static/workbench.js").status_code == 200
    assert client.get("/i18n/ru.json").json()["appName"] == "Архитектор процессов"


def test_upload_stores_an_isolated_validated_snapshot():
    process = load_example_processes()["P001"]
    response = client.post("/api/processes", json=process)

    assert response.status_code == 201
    data = response.json()
    assert data["as_is"] == process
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
