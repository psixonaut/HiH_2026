import pytest
from fastapi.testclient import TestClient

from src.app.main import app, create_app
from src.case_data import load_example_processes
from src.scoring.contract import Evidence
from src.scoring.entrypoint import create_rules_app
from src.scoring.mock import MockScoringService
from src.scoring.rules_baseline import RulesBaselineService
from tests.test_process_service import Server, repair_process


client = TestClient(app)


@pytest.mark.parametrize(("name", "description", "expected"), [
    ("Классифицировать комментарии", "Свободный текст от оператора.", "llm_assistant"),
    ("Classify support notes", "Unstructured text entered in a web form.", "llm_assistant"),
    ("Распределить документы по категориям", "Классификация текста по сканам форм.", "ocr_llm_human_review"),
    ("Проверить документ", "Проверить полноту и содержание документа.", "ocr_llm_human_review"),
])
def test_rules_recommendation_distinguishes_text_categorization_from_visual_input(name, description, expected):
    process = load_example_processes()["P001"]
    process["process_id"] = "service_note_tech_check"
    process["steps"][1].update(name=name, description=description)
    with TestClient(create_rules_app()) as workbench:
        imported = workbench.post("/api/processes", json=process)
        assert imported.status_code == 201
        response = workbench.post("/api/score", json={"session_id": imported.json()["session_id"]})
        assert response.status_code == 200
        report = response.json()
        step = report["steps"][1]
        assert step["recommended_technology"] == expected
        assert step["source"] == "rules_fallback" and step["human_control_required"]
        assert step["score"] == step["rules_baseline"]
        assert any(c["field"] == "steps[1].description" and c["quote"] == description for c in step["verified_evidence"])
        if expected == "llm_assistant":
            assert "подтверждает её до маршрутизации" in step["human_control"]
            variant = report["proposed_variant"]
            override = next(item for item in variant["scenario"]["step_overrides"] if item["step_id"] == step["step_id"])
            assert override["technology"] == expected and override["human_control"] == step["human_control"]
            assert variant["comparison"]["as_is"] == process


@pytest.mark.parametrize("failure", ["invalid_output", "timeout", "unverified_evidence"])
def test_model_failures_keep_a_verified_report_available_through_the_api(failure):
    transport = Server()
    transport.failure = failure
    process = repair_process()
    with TestClient(create_app(transport.service(), fallback_service=RulesBaselineService())) as client:
        imported = client.post("/api/processes", json=process)
        assert imported.status_code == 201
        session_id = imported.json()["session_id"]
        response = client.post("/api/score", json={"session_id": session_id})
        assert response.status_code == 200
        steps = response.json()["steps"]
        assert [step["step_id"] for step in steps] == [step["step_id"] for step in process["steps"]]
        assert all(step["source"] == "rules_fallback" and step["verified_evidence"] for step in steps)
        assert steps[0]["model_issues"] == {"scorer_1": failure, "scorer_2": failure}
        assert steps[0]["fallback_reason"]
        assert steps[1]["final_score"] == 1 and steps[1]["recommended_technology"] == "manual"
        assert client.post(f"/api/processes/{session_id}/reset").json()["as_is"] == process
    assert all(role != "arbiter" for role, _ in transport.requests)


@pytest.mark.parametrize(("mode", "invalid_report", "expected_calls"), [
    ("auto", False, 1),
    ("auto", True, 1),
    ("rules_only", False, 0),
])
def test_configured_rules_recover_failed_score_or_run_without_models(mode, invalid_report, expected_calls):
    class Primary:
        calls = 0

        def score_process(self, process, cfg):
            self.calls += 1
            process["steps"][0]["waiting_min"] = 0
            if invalid_report:
                return []
            raise TimeoutError("provider timed out")

    primary = Primary()
    client = TestClient(create_app(primary, fallback_service=RulesBaselineService()))
    assert client.get("/api/score/status").json()["has_rules_fallback"] is True
    process = load_example_processes()["P003"]
    process["process_id"] = "unseen-scoring-recovery"
    process["steps"][0]["waiting_min"] = 400
    session = client.post("/api/processes", json=process).json()["session_id"]
    response = client.post("/api/score", json={"session_id": session, "mode": mode})
    assert response.status_code == 200
    report = response.json()
    assert report["backend"] == "configured"
    assert not report["simulated_model_status"] and not report["decision_revision"]
    steps = report["steps"]
    assert [step["step_id"] for step in steps] == [step["step_id"] for step in process["steps"]]
    assert all(step["source"] == "rules_fallback" and not step["raw_scores"] for step in steps)
    assert ("Основной оценщик" in steps[0]["fallback_reason"]) is (mode == "auto")
    assert steps[0]["signals"] == ["long_wait"]
    assert any(e["field"] == "steps[0].waiting_min" and e["quote"] == "400" for e in steps[0]["verified_evidence"])
    assert steps[2]["final_score"] == 1 and steps[2]["recommended_technology"] == "manual"
    assert primary.calls == expected_calls
    assert client.post(f"/api/processes/{session}/reset").json()["as_is"] == process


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
    assert controlled["human_control_required"]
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
    assert "long_wait" in first["signals"]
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


@pytest.mark.parametrize("failure", ["timeout", "wrong_step_count"])
def test_scoring_handles_backend_failure_without_blocking_scenario_work(monkeypatch, failure):
    def failed(*args):
        if failure == "wrong_step_count":
            return []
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


def test_unconfigured_app_returns_blank_scoring_and_keeps_comparison_available():
    client = TestClient(create_app())
    process = load_example_processes()["P001"]
    upload = client.post("/api/processes", json=process).json()
    session = upload["session_id"]

    assert client.get("/api/score/status").json() == {
        "backend": "unconfigured", "has_rules_fallback": False, "model_status": None, "baseline": None,
    }
    response = client.post("/api/score", json={"session_id": session})
    assert response.status_code == 200
    assert response.json() == {
        "backend": "unconfigured", "steps": [], "simulated_model_status": None, "decision_revision": None,
        "proposed_variant": None,
    }
    assert upload["as_is_metrics"]["cycle_minutes"] == 313
    assert client.post(f"/api/processes/{session}/reset").json()["to_be"] == process


def test_missing_human_control_returns_actionable_scoring_error():
    class Service(MockScoringService):
        def score_process(self, process, cfg):
            scores = super().score_process(process, cfg)
            return [score.model_copy(update={"human_control": None}) for score in scores]

    client = TestClient(create_app(scoring_service=Service()))
    upload = client.post("/api/processes", json=load_example_processes()["P001"]).json()
    session = upload["session_id"]
    response = client.post("/api/score", json={"session_id": session})
    assert response.status_code == 503
    assert "кто и как проверяет результат" in response.json()["detail"]
    assert client.post(f"/api/processes/{session}/reset").status_code == 200


@pytest.mark.parametrize("keep_valid", [True, False])
def test_scoring_report_checks_citations_against_the_stored_snapshot(keep_valid):
    class Service(MockScoringService):
        def score_process(self, process, cfg):
            scores = super().score_process(process, cfg)
            citations = [
                Evidence(field="steps[0].processing_min", quote="999", supports="AI-suitable"),
                Evidence(field="steps[1].processing_min", quote=str(process["steps"][1]["processing_min"]),
                         supports="AI-suitable"),
            ]
            if keep_valid:
                citations.insert(0, Evidence(field="steps[0].processing_min",
                                             quote=str(process["steps"][0]["processing_min"]),
                                             supports="AI-suitable"))
            process["steps"][0]["processing_min"] = 999
            scores[0] = scores[0].model_copy(update={"verified_evidence": citations})
            return scores

    client = TestClient(create_app(scoring_service=Service(scenario="consensus")))
    process = load_example_processes()["P001"]
    session = client.post("/api/processes", json=process).json()["session_id"]
    response = client.post("/api/score", json={"session_id": session})

    if keep_valid:
        assert response.status_code == 200
        assert response.json()["steps"][0]["verified_evidence"] == [
            {"field": "steps[0].processing_min", "quote": str(process["steps"][0]["processing_min"]),
             "supports": "AI-suitable"},
        ]
    else:
        assert response.status_code == 503
        assert "Повторите анализ" in response.json()["detail"]
    assert client.post(f"/api/processes/{session}/reset").json()["as_is"] == process


def test_app_factory_accepts_a_scorer_and_keeps_health_failure_independent():
    scorer = MockScoringService(scenario="consensus")
    requests = []

    class Service:
        def score_process(self, process, cfg):
            requests.append(cfg)
            return scorer.score_process(process, cfg)

        def get_baseline_table(self):
            return scorer.get_baseline_table()

        def models_available(self):
            raise TimeoutError("test health timeout")

    client = TestClient(create_app(scoring_service=Service()))
    process = load_example_processes()["P001"]
    upload = client.post("/api/processes", json=process).json()
    metadata = client.get("/api/score/status").json()
    assert metadata["backend"] == "configured"
    assert metadata["model_status"] is None
    assert metadata["baseline"] == scorer.get_baseline_table().model_dump(mode="json")

    response = client.post("/api/score", json={"session_id": upload["session_id"], "mode": "rules_only"})
    assert response.status_code == 200
    report = response.json()
    assert report["backend"] == "configured"
    assert report["simulated_model_status"] is None
    assert [step["step_id"] for step in report["steps"]] == [step["step_id"] for step in process["steps"]]
    assert all(step["source"] == "rules_fallback" and not step["raw_scores"] for step in report["steps"])
    [request] = requests
    assert request.mode == "rules_only"
    assert request.signals_by_step == upload["diagnostics"]["signals_by_step"]
