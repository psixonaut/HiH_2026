import pytest
from fastapi.testclient import TestClient

from src.app.main import create_app
from src.case_data import load_example_processes
from src.scoring.contract import StepScore
from src.scoring.mock import MockScoringService
from src.scoring.resolution import ResolvedStep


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
    proposed = next(item for item in selected["proposed_variant"]["scenario"]["step_overrides"] if item["step_id"] == "s2")
    assert proposed["technology"] == "llm_assistant"
    assert proposed["processing_factor"] == 0.9
    assert proposed["human_control"] == step["human_control"]

    repeated = client.post("/api/score", json={"session_id": session}).json()
    assert repeated["steps"][1]["human_decision"] == "scorer_1"
    assert repeated["decision_revision"] != report["decision_revision"]
    assert client.post("/api/score/choice", json=choice).status_code == 409
    other_session = client.post("/api/processes", json=process).json()["session_id"]
    assert client.post("/api/score/choice", json={**choice, "session_id": other_session}).status_code == 409


@pytest.mark.parametrize("kind", ["control", "technology", "agreed"])
def test_workbench_preserves_live_proposals_and_named_review(kind):
    class LiveChoiceScorer(ChoiceScorer):
        def score_process(self, process, cfg):
            steps = super().score_process(process, cfg)
            result = steps[1].model_dump()
            options = result["technology_options"][:2]
            control = options[1]["human_control"]
            for option in options:
                option.setdefault("human_control", None)
                option.update(software_task=None, human_task="Проверить документы.",
                              why_not_simpler=None, coherence_conflict=False)
                if kind == "control":
                    option["technology"] = "manual"
            steps[1] = ResolvedStep.model_validate({
                **result, "initial_attempts": {}, "recommended_technology": "manual",
                "human_control": control, "rationale": "Применимая рекомендация сервиса.",
                "needs_user_decision": kind != "agreed", "technology_user_choice": kind == "technology",
                "control_user_choice": kind == "control", "technology_options": options if kind != "agreed" else [],
            })
            return steps

    client = TestClient(create_app(LiveChoiceScorer()))
    session = client.post("/api/processes", json=load_example_processes()["P001"]).json()["session_id"]
    response = client.post("/api/score", json={"session_id": session})
    assert response.status_code == 200
    report = response.json()
    step = report["steps"][1]
    assert step["recommended_technology"] == "manual"
    assert step["rationale"] == "Применимая рекомендация сервиса."
    assert step["human_control_required"] and step["human_control"] == "Специалист подтверждает результаты."
    assert step["needs_user_decision"] is (kind != "agreed")
    if kind == "control":
        assert [option["human_control"] for option in step["technology_options"]] == [None, step["human_control"]]
        response = client.post("/api/score/choice", json={
            "session_id": session, "revision": report["decision_revision"], "step_id": "s2", "scorer": "scorer_1",
        })
        assert response.status_code == 200
        assert response.json()["human_decision"] == "scorer_1"
        assert response.json()["human_control"] == step["human_control"]
