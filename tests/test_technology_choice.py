from fastapi.testclient import TestClient

from src.app.main import create_app
from src.case_data import load_example_processes
from src.scoring.contract import StepScore
from src.scoring.mock import MockScoringService


class DisputedStep(StepScore):
    needs_user_decision: bool = True
    technology_options: list[dict]


class ChoiceScorer(MockScoringService):
    def score_process(self, process, cfg):
        steps = super().score_process(process, cfg)
        raw = steps[1].model_dump()
        evidence = [{"field": "steps[1].action_type", "quote": "document_analysis", "supports": "AI-suitable"}]
        raw.update(recommended_technology="llm_assistant", human_control=None, technology_options=[
            {"scorer": "scorer_1", "technology": "llm_assistant", "reason": "Подготовить черновик.",
             "verified_evidence": evidence},
            {"scorer": "scorer_2", "technology": "rules_api", "reason": "Проверять комплектность по правилам.",
             "verified_evidence": evidence, "human_control": "Специалист подтверждает результаты."},
            {"scorer": "arbiter", "technology": "classic_ml", "reason": "Нужна модель.",
             "verified_evidence": [{"field": "steps[0].action_type", "quote": "data_entry", "supports": "AI-suitable"}]},
        ])
        steps[1] = DisputedStep.model_validate(raw)
        return steps


def test_choice_keeps_human_control_and_uses_the_provisional_rules_default():
    client = TestClient(create_app(ChoiceScorer()))
    process = load_example_processes()["P001"]
    session = client.post("/api/processes", json=process).json()["session_id"]
    report = client.post("/api/score", json={"session_id": session}).json()
    step = report["steps"][1]
    assert step["recommended_technology"] == "ocr_llm_human_review"
    assert step["human_control_required"] and step["human_control"] == "Специалист подтверждает результаты."
    assert step["needs_user_decision"] and step["human_decision"] is None
    assert [option["scorer"] for option in step["technology_options"]] == ["scorer_1", "scorer_2"]

    choice = {"session_id": session, "revision": report["decision_revision"], "step_id": "s2", "scorer": "scorer_1"}
    assert client.post("/api/score/choice", json={**choice, "scorer": "arbiter"}).status_code == 422
    assert client.post("/api/score/choice", json={**choice, "revision": "old"}).status_code == 409
    response = client.post("/api/score/choice", json=choice)
    assert response.status_code == 200
    selected = response.json()
    assert selected["recommended_technology"] == "llm_assistant"
    assert selected["rationale"] == "Подготовить черновик."
    assert selected["human_control"] == step["human_control"]
    assert selected["human_decision"] == "scorer_1" and not selected["needs_user_decision"]
    assert selected["final_score"] == step["final_score"]

    repeated = client.post("/api/score", json={"session_id": session}).json()
    assert repeated["steps"][1]["human_decision"] == "scorer_1"
    assert repeated["decision_revision"] != report["decision_revision"]
    assert client.post("/api/score/choice", json=choice).status_code == 409
    other_session = client.post("/api/processes", json=process).json()["session_id"]
    assert client.post("/api/score/choice", json={**choice, "session_id": other_session}).status_code == 409
