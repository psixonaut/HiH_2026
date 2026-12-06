import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from src.app.main import app
from src.scoring.contract import Evidence
from src.scoring.entrypoint import create_rules_app
from src.scoring.evidence import verify_evidence
from src.scoring.mock import MockScoringService


client = TestClient(app)
FIXTURES = Path(__file__).with_name("fixtures")


@pytest.mark.parametrize(
    ("name", "count", "work", "wait", "hours", "cost", "signals"),
    [
        ("archive_receipt", 1, 0.25, 0.75, 1, 450, {}),
        ("physical_inventory", 3, 25, 30, 10, 7200, {"inspect": ["heavy_active"]}),
        ("catalog_revision", 7, 16, 44, 16, 14400, {"review": ["long_wait", "heavy_active"]}),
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


def test_scoring_stress_fixture_runs_through_workbench_rules_and_comparison():
    process = json.loads((FIXTURES / "scoring_stress.json").read_bytes())
    with TestClient(create_rules_app()) as workbench:
        imported = workbench.post("/api/processes", json=process)
        assert imported.status_code == 201
        data = imported.json()
        session_id = data["session_id"]
        assert data["as_is"] == process
        assert data["as_is_metrics"]["cycle_minutes"] == pytest.approx(1507.86)
        assert data["as_is_metrics"]["monthly_labor_cost_rub"] == pytest.approx(10731910.75)

        response = workbench.post("/api/score", json={"session_id": session_id, "mode": "rules_only"})
        assert response.status_code == 200
        report = response.json()
        scores = {score["step_id"]: score for score in report["steps"]}
        assert len(scores) == 30
        assert list(scores) == [step["step_id"] for step in process["steps"]]
        for step_id, score in scores.items():
            citations = [Evidence.model_validate(item) for item in score["verified_evidence"]]
            assert citations and verify_evidence(process, step_id, citations).verified_evidence == citations
            assert score["source"] == "rules_fallback" and score["recommended_technology"] != "classic_ml"
        assert scores["receive"]["already_automated"] and scores["receive"]["verdict"] == "no_change"
        assert not scores["reserve"]["already_automated"]
        assert scores["service_with_errors"]["signals"] == ["high_error_rate"]
        assert scores["fixed_warranty"]["recommended_technology"] == "rules_api"
        assert scores["fixed_warranty"]["signals"] == ["high_error_rate"]
        assert scores["retype"]["signals"] == []
        assert set(scores["predict_fault"]["signals"]) == {"high_error_rate", "heavy_active"}
        assert scores["scan"]["human_control_required"] and scores["scan"]["human_control"]
        assert scores["approve_exception"]["signals"] == ["long_wait"]
        assert scores["approve_exception"]["final_score"] == 1

        proposed = report["proposed_variant"]
        assert proposed["comparison"]["as_is"] == process
        assert proposed["comparison"]["to_be_metrics"]["cycle_minutes"] < data["as_is_metrics"]["cycle_minutes"]
        overrides = {item["step_id"]: item for item in proposed["scenario"]["step_overrides"]}
        assert overrides["retype"]["processing_factor"] == 0.8
        assert overrides["scan"]["human_control"] == scores["scan"]["human_control"]
        assert overrides["scan"]["processing_factor"] == 0.9
        assert not {"receive", "check_shape", "approve_exception"}.intersection(overrides)
        for original, changed in zip(process["steps"], proposed["comparison"]["to_be"]["steps"], strict=True):
            assert original["waiting_min"] == changed["waiting_min"]
            assert original["next_steps"] == changed["next_steps"]
        proposal_url = f"/api/processes/{session_id}/scenario"
        reapplied = workbench.post(proposal_url, json=proposed["scenario"])
        assert reapplied.status_code == 200 and reapplied.json() == proposed

        scenario = json.loads((FIXTURES / "scoring_stress_to_be.json").read_bytes())
        applied = workbench.post(f"/api/processes/{session_id}/scenario", json=scenario)
        assert applied.status_code == 200
        comparison = applied.json()["comparison"]
        assert comparison["as_is"] == process
        assert comparison["to_be_metrics"]["cycle_minutes"] == pytest.approx(1263.86)
        assert comparison["delta"]["gross_labor_saving_rub_per_month"] == pytest.approx(132550)
        assert [step["next_steps"] for step in comparison["to_be"]["steps"]] == [
            step["next_steps"] for step in process["steps"]
        ]
        reset = workbench.post(f"/api/processes/{session_id}/reset").json()
        assert reset["to_be"] == reset["as_is"] == process


def test_optimized_process_has_no_automatic_timing_proposal():
    with TestClient(create_rules_app()) as workbench:
        response = workbench.get("/api/processes/examples")
        process = next(item for item in response.json() if item["process_id"] == "P003")
        uploaded = workbench.post("/api/processes", json=process)
        response = workbench.post("/api/score", json={"session_id": uploaded.json()["session_id"]})
        assert response.status_code == 200
        assert response.json()["proposed_variant"] is None
