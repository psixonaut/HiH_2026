import socket
from copy import deepcopy

import pytest
from fastapi.testclient import TestClient

from src.analysis.diagnostics import diagnose_process
from src.app.main import create_app
from src.case_data import load_example_processes
from src.scoring.contract import ScoringConfig, StepScore
from src.scoring.entrypoint import create_rules_app
from src.scoring.evidence import verify_evidence
from src.scoring.rules_baseline import RulesBaselineService
from src.to_be.comparison import ProcessSnapshot


def deny_network(monkeypatch):
    def forbid_network(*args, **kwargs):
        pytest.fail("The rules backend attempted to use the network")

    monkeypatch.setattr(socket.socket, "connect", forbid_network)
    monkeypatch.setattr(socket.socket, "connect_ex", forbid_network)
    monkeypatch.setattr(socket, "getaddrinfo", forbid_network)


@pytest.fixture
def service(monkeypatch):
    deny_network(monkeypatch)
    return RulesBaselineService()


def new_process(size):
    ids = [f" Проверка №{i}/остатки " for i in range(size)]
    return {
        "process_id": f"store/{size}", "name": "Проверка остатков на складе",
        "monthly_volume": 640, "hourly_cost_rub": 620,
        "steps": [
            {
                "step_id": step_id, "name": "Сверка остатка с реестром", "role": "Кладовщик",
                "action_type": "rule_check", "automation_policy": "allow",
                "processing_min": 24 if i == 0 else 0,
                "waiting_min": 0,
                "next_steps": ids[i + 1 : i + 2],
            }
            for i, step_id in enumerate(ids)
        ],
    }


def score(service, process, mode="auto"):
    cfg = ScoringConfig(mode=mode, signals_by_step=diagnose_process(process).signals_by_step)
    return service.score_process(process, cfg)


@pytest.mark.parametrize("size", [1, 30])
@pytest.mark.parametrize("mode", ["auto", "rules_only"])
def test_offline_fallback_processes_unseen_inputs_with_sparse_fields(service, size, mode):
    process = ProcessSnapshot.capture(new_process(size)).read()
    before = deepcopy(process)
    results = score(service, process, mode)
    assert results == score(service, process, mode)
    assert process == before
    table = service.get_baseline_table()
    diagnostics = diagnose_process(process)
    for step, result in zip(process["steps"], results, strict=True):
        assert result.step_id == step["step_id"]
        assert result.source == result.resolved_by == "rules_fallback"
        assert result.fallback_reason
        assert result.raw_scores == {} and result.model_issues == {}
        assert result.score == result.rules_baseline == table.by_action_type[step["action_type"]].score
        assert result.signals == diagnostics.signals_by_step.get(step["step_id"], [])
        assert verify_evidence(process, result.step_id, result.verified_evidence).evidence_quality == 1
        assert StepScore.model_validate_json(result.model_dump_json()) == result
    assert "heavy_active" in results[0].signals
    assert results[0].recommended_technology == "rules_api"


def test_document_proposal_retains_the_human_check_and_its_evidence(service):
    process = load_example_processes()["P001"]
    result = next(row for row in score(service, process) if row.step_id == "s2")
    assert result.recommended_technology == "ocr_llm_human_review"
    assert result.human_control and result.human_control.strip()
    fields = {e.field for e in result.verified_evidence}
    assert "steps[1].automation_policy" in fields
    assert "steps[1].error_rate" in fields
    assert verify_evidence(process, result.step_id, result.verified_evidence).evidence_quality == 1


def test_fallback_reason_distinguishes_selected_rules_from_automatic_fallback(service):
    process = new_process(1)
    automatic, = score(service, process)
    selected, = score(service, process, "rules_only")
    assert automatic.fallback_reason != selected.fallback_reason
    assert automatic.model_dump(exclude={"fallback_reason"}) == selected.model_dump(exclude={"fallback_reason"})


def test_exposed_table_is_independent_of_the_internal_scoring_configuration(service):
    original = service.get_baseline_table()
    edited = service.get_baseline_table()
    edited.by_action_type["rule_check"].score = 1
    edited.already_automated_roles.clear()
    assert service.get_baseline_table() == original
    result, = score(service, new_process(1))
    assert result.score == original.by_action_type["rule_check"].score


@pytest.mark.parametrize("description", [
    None,
    "Сводная таблица по фиксированным полям с итогами за месяц.",
    "Отчёт состоит из итоговой таблицы без свободного текста.",
], ids=["sparse", "fixed-columns", "explicitly-no-prose"])
def test_tabular_reporting_alone_does_not_justify_a_language_model(service, description):
    process = new_process(1)
    step = process["steps"][0]
    step.update(action_type="reporting", name="Подсчёт итогов")
    if description is not None:
        step["description"] = description
    result, = score(service, process)
    assert result.recommended_technology not in {"llm_assistant", "ocr_llm_human_review"}


def test_narrative_reporting_grounds_a_draft_recommendation_in_the_step_description(service):
    process = new_process(1)
    step = process["steps"][0]
    step.update(action_type="reporting", automation_policy="human_review",
                description="Составляет пояснение к отклонениям показателей за месяц.")
    result, = score(service, process)
    assert result.recommended_technology == "llm_assistant"
    assert result.human_control and result.human_control.strip()
    assert any(e.field == "steps[0].description" for e in result.verified_evidence)
    assert verify_evidence(process, result.step_id, result.verified_evidence).evidence_quality == 1


def test_high_error_finding_preserves_the_numeric_evidence_at_a_full_error_rate(service):
    process = new_process(1)
    process["steps"][0]["error_rate"] = 1
    result, = score(service, process)
    assert "high_error_rate" in result.signals
    assert "100%" in result.finding.replace(" ", "")
    assert any(e.field == "steps[0].error_rate" and e.quote == "1" for e in result.verified_evidence)


def test_manual_approval_reports_waiting_as_an_organizational_issue(service):
    process = load_example_processes()["P002"]
    result = next(row for row in score(service, process) if row.step_id == "s4")
    assert result.recommended_technology == "manual"
    assert "long_wait" in result.signals
    assert any(e.field == "steps[3].waiting_min" for e in result.verified_evidence)
    assert verify_evidence(process, result.step_id, result.verified_evidence).evidence_quality == 1
    explanation = " ".join((result.finding, result.rationale, result.effect_hypothesis)).lower()
    assert any(word in explanation for word in ("ожидан", "очеред", "расписан", "организац"))


def through_api(client, process):
    upload = client.post("/api/processes", json=process)
    assert upload.status_code == 201
    response = client.post("/api/score", json={"session_id": upload.json()["session_id"]})
    assert response.status_code == 200
    return response.json()["steps"]


def test_app_applies_human_review_floor_after_scoring(monkeypatch):
    process = new_process(1)
    process["steps"][0]["automation_policy"] = "human_review"
    service = RulesBaselineService()
    with TestClient(create_app(scoring_service=service)) as client:
        # Windows asyncio creates a socket pair when the TestClient portal starts.
        deny_network(monkeypatch)
        report, = through_api(client, process)
    assert report["score"] == service.get_baseline_table().by_action_type["rule_check"].score
    assert report["final_score"] == 0.3
    assert report["recommended_technology"] == "rules_api"
    assert report["constraint_applied"] and report["human_control_required"]
    assert report["human_control"]


def test_api_keeps_service_automation_evidence_and_diagnostics_separate(monkeypatch):
    process = load_example_processes()["P003"]
    service = RulesBaselineService()
    with TestClient(create_rules_app()) as client:
        deny_network(monkeypatch)
        status = client.get("/api/score/status").json()
        assert status["backend"] == "configured"
        assert status["baseline"] == service.get_baseline_table().model_dump(mode="json")
        for role in ("scorer_1", "scorer_2", "arbiter"):
            assert status["model_status"][role]["state"] == "unchecked"

        for i, (step, report) in enumerate(zip(process["steps"], through_api(client, process), strict=True)):
            if step["role"] == "Сервис":
                assert report["recommended_technology"] == "none"
                assert report["verdict"] == "no_change"
                assert report["already_automated"]
                assert report["already_automated_note"] == "уже автоматизировано"
                assert report["suggested_ai_tool"] is None
                fields = {e["field"] for e in report["verified_evidence"]}
                assert {f"steps[{i}].role", f"steps[{i}].processing_min"} <= fields
            else:
                assert step["automation_policy"] == "manual_only"
                assert report["recommended_technology"] == "manual"
                assert report["score"] == service.get_baseline_table().by_action_type[step["action_type"]].score
                assert report["final_score"] == 1
                assert report["constraint_applied"]

        process["steps"][0]["waiting_min"] = 450
        changed = through_api(client, process)[0]
        assert "long_wait" in changed["signals"]
        assert changed["verdict"] == "no_change"
        assert changed["already_automated"]
        assert any(e["field"] == "steps[0].waiting_min" for e in changed["verified_evidence"])

        process["steps"][0]["role"] = "Оператор"
        manual_step = through_api(client, process)[0]
        assert manual_step["verdict"] == "no_change"
        assert not manual_step["already_automated"]
        assert manual_step["already_automated_note"] is None
        assert manual_step["verified_evidence"]
