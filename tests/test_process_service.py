"""Exercise the process scorer through the same HTTP and model boundaries as the workbench."""

import json
from copy import deepcopy

import httpx
import pytest
from fastapi.testclient import TestClient

from src.app.main import create_app
from src.scoring.contract import ScoringConfig
from src.scoring.evidence import verify_evidence
from src.scoring.lm_studio import LMStudioClient, load_small_models
from src.scoring.process_service import ProcessScoringService
from src.scoring.rules_baseline import RulesBaselineService


def repair_process():
    rows = [
        ("open", "Ввести код заказа", "Диспетчер", "data_entry", "allow", 4),
        ("inspect", "Осмотреть прибор", "Мастер", "expert_judgment", "manual_only", 11),
        ("notify", "Отправить квитанцию", "Сервис", "notification", "allow", 0.4),
        ("release", "Проверить поля акта", "Приёмщик", "rule_check", "human_review", 5),
    ]
    steps = [
        {"step_id": key, "name": name, "role": role, "action_type": action, "automation_policy": policy,
         "processing_min": minutes, "waiting_min": 2, "next_steps": []}
        for key, name, role, action, policy, minutes in rows
    ]
    for current, following in zip(steps, steps[1:]):
        current["next_steps"].append(following["step_id"])
    return {"process_id": "repair_orders", "name": "Выдача прибора из ремонта",
            "monthly_volume": 130, "hourly_cost_rub": 800, "steps": steps}


def chat_response(content):
    return httpx.Response(200, json={
        "choices": [{"finish_reason": "stop", "message": {"role": "assistant", "content": content}}],
    })


class Server:
    """Return controlled independent votes over LMStudioClient's real HTTP protocol."""

    def __init__(self):
        self.ids = {r: m.api_id for r, m in load_small_models().items()}
        self.ids["arbiter"] = "test-arbiter"
        self.requests = []
        self.failure = None

    def handle(self, request):
        if request.method == "GET":
            assert request.url.path.endswith("/models")
            self.requests.append(("inventory", None))
            return httpx.Response(200, json={"data": [{"id": name} for name in self.ids.values()]})

        body = json.loads(request.content)
        payload = json.loads(body["messages"][-1]["content"])
        step = payload["step"]
        role = next(role for role, name in self.ids.items() if name == body["model"])
        self.requests.append((role, step["step_id"]))
        if self.failure == "unavailable":
            return httpx.Response(503)
        if self.failure == "timeout":
            raise httpx.ReadTimeout("test timeout", request=request)
        if self.failure == "invalid_output":
            return chat_response("truncated")

        if role == "arbiter" and "response_format" not in body:
            return chat_response("Приёмщик проверяет поля перед передачей.")
        second = role == "scorer_2"
        manual = step["step_id"] == "release" and second
        score = 0.30 if second else 0.20
        if manual:
            score = 0.95
        elif role == "arbiter":
            score = 0.35
        vote = {
            "step_id": step["step_id"], "score": score, "confidence": 0.5 if second else 0.9,
            "recommended_technology": "manual" if manual else "rules_api",
            "software_task": None if manual else "Сверить поля со справочником.",
            "human_task": "Проверить расхождения и утвердить акт." if step["automation_policy"] == "human_review" else None,
            "rationale": "Приёмщик проводит проверку." if manual else "Поля можно проверить по правилам.",
            "limitation": "Расхождения разбирает сотрудник.",
            "effect_hypothesis": "Часть повторяющихся проверок может занять меньше времени.",
            "human_control": "Приёмщик сверяет поля акта." if step["automation_policy"] == "human_review" else None,
            "suggested_ai_tool": None, "why_not_simpler": None,
            "evidence": [{"field": payload["step_path"] + ".action_type",
                          "quote": "absent" if self.failure == "unverified_evidence" else step["action_type"],
                          "supports": "human-needed" if manual else "AI-suitable"}],
        }
        if self.failure == "coherence_conflict" and role == "scorer_2" and step["step_id"] == "open":
            vote.update(score=0.2, software_task=None, human_task="Диспетчер вручную вводит код.",
                        recommended_technology="manual")
        if role == "arbiter":
            vote.update(selection="scorer_1", change="")
        return chat_response(json.dumps(vote, ensure_ascii=False))

    def service(self):
        client = LMStudioClient(transport=httpx.MockTransport(self.handle))
        return ProcessScoringService(client=client, arbiter_id=self.ids["arbiter"])


def test_process_api_returns_ordered_live_results_and_accepts_a_verified_choice():
    process = repair_process()
    server = Server()
    app = create_app(scoring_service=server.service(), fallback_service=RulesBaselineService())
    with TestClient(app) as client:
        status = client.get("/api/score/status").json()
        assert status["backend"] == "configured"
        assert {info["state"] for info in status["model_status"].values()} == {"available"}
        assert server.requests == [("inventory", None)]
        upload = client.post("/api/processes", json=process)
        assert upload.status_code == 201
        session_id = upload.json()["session_id"]
        response = client.post("/api/score", json={"session_id": session_id, "mode": "auto"})
        assert response.status_code == 200
        report = response.json()
        assert [row["step_id"] for row in report["steps"]] == [step["step_id"] for step in process["steps"]]
        opened, inspected, notified, released = report["steps"]
        assert opened["resolved_by"] == "consensus" and opened["source"] == "models"
        assert opened["final_score"] == pytest.approx((0.2 * 0.9 + 0.3 * 0.5) / 1.4)
        assert inspected["verdict"] == "human" and inspected["final_score"] == 1
        assert notified["verdict"] == "no_change" and notified["already_automated"]
        assert not inspected["raw_scores"] and not notified["raw_scores"]
        assert all(step_id not in {"inspect", "notify"} for _, step_id in server.requests)
        assert released["resolved_by"] == "arbiter" and released["final_score"] == 0.35
        assert released["needs_user_decision"] and released["human_control"]
        assert set(released["raw_scores"]) == {"scorer_1", "scorer_2", "arbiter"}
        decision = client.post("/api/score/choice", json={
            "session_id": session_id, "revision": report["decision_revision"],
            "step_id": "release", "scorer": "scorer_2",
        })
        assert decision.status_code == 200
        assert decision.json()["recommended_technology"] == "manual"
        assert client.post(f"/api/processes/{session_id}/reset").json()["as_is"] == process
    for row in report["steps"]:
        assert verify_evidence(process, row["step_id"], row["verified_evidence"]).evidence_quality == 1


@pytest.mark.parametrize("failure", ["unavailable", "timeout", "invalid_output", "unverified_evidence"])
def test_failed_models_preserve_typed_issues_and_the_input_baseline(failure):
    process = repair_process()
    before = deepcopy(process)
    cfg = ScoringConfig(signals_by_step={"open": ["long_wait"]})
    server = Server()
    server.failure = failure
    scores = server.service().score_process(process, cfg)
    baseline = RulesBaselineService().score_process(process, cfg)
    assert process == before
    for score, prior in zip(scores, baseline, strict=True):
        assert score.step_id == prior.step_id
        assert score.source == score.resolved_by == "rules_fallback"
        assert score.verified_evidence and score.fallback_reason
        assert score.score == score.rules_baseline == prior.score
        assert score.recommended_technology == prior.recommended_technology
        assert score.signals == prior.signals
        if score.step_id in {"open", "release"}:
            assert score.model_issues["scorer_1"] == failure and score.model_issues["scorer_2"] == failure
    assert all(role != "arbiter" for role, _ in server.requests)


def test_rules_only_makes_no_http_requests_even_on_model_eligible_steps():
    process = repair_process()
    server = Server()
    cfg = ScoringConfig(mode="rules_only", signals_by_step={})
    scores = server.service().score_process(process, cfg)
    assert scores == RulesBaselineService().score_process(process, cfg)
    assert server.requests == []


def test_long_running_service_step_is_still_scored():
    process = repair_process()
    process["steps"][2]["processing_min"] = 4
    server = Server()
    scores = server.service().score_process(process, ScoringConfig(signals_by_step={}))
    assert scores[2].step_id == "notify" and scores[2].resolved_by == "consensus"
    assert ("scorer_1", "notify") in server.requests and ("scorer_2", "notify") in server.requests


def test_persistent_conflict_has_zero_weight_and_routes_matching_scores_to_arbitration():
    process = repair_process()
    process["steps"] = [dict(process["steps"][0], next_steps=[])]
    server = Server()
    server.failure = "coherence_conflict"
    service = server.service()
    result, = service.score_process(process, ScoringConfig(signals_by_step={}))
    assert result.coherence_conflict and result.coherence_conflict_roles == ["scorer_2"]
    assert result.effective_weights["scorer_2"] == 0
    assert result.effective_weights["scorer_1"] == pytest.approx(0.9)
    assert result.raw_scores["scorer_2"].confidence == 0.5
    assert result.raw_scores["scorer_2"].evidence_quality == 1
    assert result.software_task == "Сверить поля со справочником."
    assert result.resolved_by == "arbiter" and result.arbitration.selected_id == "scorer_1"
    assert server.requests.count(("scorer_2", "open")) == 2

    app = create_app(scoring_service=service, fallback_service=RulesBaselineService())
    with TestClient(app) as client:
        session_id = client.post("/api/processes", json=process).json()["session_id"]
        response = client.post("/api/score", json={"session_id": session_id})
    assert response.status_code == 200
    step, = response.json()["steps"]
    assert step["source"] == "models" and step["resolved_by"] == "arbiter"
    assert step["raw_scores"]["scorer_1"]["score"] == step["raw_scores"]["scorer_2"]["score"] == 0.2
