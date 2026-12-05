import pytest
from fastapi.testclient import TestClient

from src.app.main import app
from src.case_data import load_example_processes
from src.scoring.mock import MockScoringService


client = TestClient(app)


@pytest.mark.parametrize(
    ("scenario", "resolution", "state", "votes", "review"),
    [
        ("consensus", "consensus", "available", {"scorer_1", "scorer_2"}, False),
        ("arbiter", "arbiter", "available", {"scorer_1", "scorer_2", "arbiter"}, False),
        ("review", "arbiter", "available", {"scorer_1", "scorer_2", "arbiter"}, True),
        ("unavailable", "rules_fallback", "unavailable", set(), False),
    ],
)
def test_score_endpoint_exposes_development_provenance(scenario, resolution, state, votes, review, monkeypatch):
    monkeypatch.setattr(app.state, "scoring_service", MockScoringService(scenario=scenario))
    process = load_example_processes()["P001"]
    upload = client.post("/api/processes", json=process).json()
    response = client.post("/api/score", json={"session_id": upload["session_id"]})

    assert response.status_code == 200
    result = response.json()
    assert result["backend"] == "development_mock"
    assert {role["state"] for role in result["simulated_model_status"].values()} == {state}
    assert [step["step_id"] for step in result["steps"]] == [step["step_id"] for step in process["steps"]]
    for step in result["steps"]:
        assert step["resolved_by"] == resolution
        assert set(step["raw_scores"]) == votes
        assert step["needs_human_review"] is review
        assert bool(step["fallback_reason"]) is (scenario == "unavailable")
    manual = next(step for step in result["steps"] if step["automation_policy"] == "manual_only")
    assert manual["final_score"] == 1
    assert manual["recommended_technology"] == "manual"
    assert manual["score"] < 1 and manual["constraint_applied"]
    controlled = next(step for step in result["steps"] if step["automation_policy"] == "human_review")
    assert controlled["human_control"]
    assert app.state.snapshots[upload["session_id"]].read() == process


def test_development_fallback_analyzes_unseen_input_and_scenario_recalculates(monkeypatch):
    monkeypatch.setattr(app.state, "scoring_service", MockScoringService(scenario="unavailable"))
    process = {
        "process_id": "unseen-inventory",
        "name": "Сверка складского журнала",
        "monthly_volume": 100,
        "hourly_cost_rub": 600,
        "steps": [
            {"step_id": "queue", "name": "Проверка строк", "role": "Кладовщик", "action_type": "rule_check",
             "automation_policy": "allow", "processing_min": 20, "waiting_min": 60, "next_steps": ["record"]},
            {"step_id": "record", "name": "Запись результата", "role": "Сервис", "action_type": "data_entry",
             "automation_policy": "allow", "processing_min": 1, "waiting_min": 0, "next_steps": []},
        ],
    }
    upload = client.post("/api/processes", json=process).json()
    data = client.post("/api/score", json={"session_id": upload["session_id"]}).json()
    first, second = data["steps"]
    assert first["source"] == "rules_fallback"
    assert first["recommended_technology"] == "rules_api"
    assert "waiting_min" in first["signals"]
    assert {"field": "steps[0].waiting_min", "quote": "60", "supports": "AI-suitable"} in first["verified_evidence"]
    assert second["recommended_technology"] == "none"
    assert not second["signals"]

    scenario = {
        "process_id": process["process_id"], "scenario_id": "test", "name": "Проверка гипотезы",
        "step_overrides": [{"step_id": "queue", "technology": first["recommended_technology"],
                            "rationale": first["rationale"], "processing_factor": 0.5,
                            "processing_assumption": "Гипотеза после подключения правил."}],
    }
    url = f"/api/processes/{upload['session_id']}/scenario"
    response = client.post(url, json=scenario)
    comparison = response.json()["comparison"]
    assert comparison["as_is_metrics"]["cycle_minutes"] == 81
    assert comparison["to_be_metrics"]["cycle_minutes"] == 71
    assert [step["next_steps"] for step in comparison["to_be"]["steps"]] == [["record"], []]
    assert client.post(url, json=scenario).json()["comparison"] == comparison


def test_scoring_handles_backend_failure_without_blocking_scenario_work(monkeypatch):
    def failed(*args):
        raise TimeoutError("scoring provider timed out")

    process = load_example_processes()["P003"]
    upload = client.post("/api/processes", json=process).json()
    service = MockScoringService()
    monkeypatch.setattr(service, "score_process", failed)
    monkeypatch.setattr(app.state, "scoring_service", service)
    assert client.post("/api/score", json={"session_id": "missing"}).status_code == 404
    response = client.post("/api/score", json={"session_id": upload["session_id"]})
    assert response.status_code == 503
    assert "Повторите анализ" in response.json()["detail"]
    assert client.post(f"/api/processes/{upload['session_id']}/reset").status_code == 200
