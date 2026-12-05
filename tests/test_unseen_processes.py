import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from src.app.main import app
from src.scoring.mock import MockScoringService


client = TestClient(app)
FIXTURES = Path(__file__).with_name("fixtures")


@pytest.mark.parametrize(
    ("name", "count", "work", "wait", "hours", "cost", "signals"),
    [
        ("archive_receipt", 1, 0.25, 0.75, 1, 450, {}),
        ("physical_inventory", 3, 25, 30, 10, 7200, {"inspect": ["processing_min", "waiting_min"]}),
        ("catalog_revision", 7, 16, 44, 16, 14400, {"review": ["processing_min", "waiting_min"]}),
    ],
)
def test_unseen_process_uses_uploaded_data(monkeypatch, name, count, work, wait, hours, cost, signals):
    monkeypatch.setattr(app.state, "scoring_service", MockScoringService(scenario="unavailable"))
    process = json.loads((FIXTURES / f"{name}.json").read_bytes())
    response = client.post("/api/processes", json=process)
    assert response.status_code == 201
    upload = response.json()
    session = upload["session_id"]
    assert upload["as_is"] == process
    steps = upload["as_is"]["steps"]
    assert len(steps) == count
    assert sum(len(step["next_steps"]) for step in steps) == count - 1
    assert upload["as_is_metrics"] == {
        "active_minutes": work,
        "waiting_minutes": wait,
        "cycle_minutes": work + wait,
        "monthly_labor_hours": hours,
        "monthly_labor_cost_rub": cost,
    }
    assert upload["diagnostics"]["signals_by_step"] == signals

    response = client.post("/api/score", json={"session_id": session})
    assert response.status_code == 200
    scores = response.json()["steps"]
    for step, score in zip(steps, scores, strict=True):
        assert score["step_id"] == step["step_id"]
        assert score["source"] == "rules_fallback"
        assert score["signals"] == signals.get(step["step_id"], [])
        if step["automation_policy"] == "manual_only":
            assert score["final_score"] == 1
            assert score["recommended_technology"] == "manual"
        elif step["automation_policy"] == "human_review":
            assert score["recommended_technology"] == "ocr_llm_human_review"
            assert score["human_control"]
        else:
            assert score["recommended_technology"] == "none"

    reset = client.post(f"/api/processes/{session}/reset").json()
    assert reset["as_is"] == reset["to_be"] == process
