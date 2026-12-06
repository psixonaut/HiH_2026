"""Callbacks keep reviews blind, validate evidence and prohibit unreviewed new choices at the cap."""
import json
from pathlib import Path

import pytest

from eval.check_arbitration import _digest, _replay
from src.scoring.arbiter_lm import DisputeCallbacks
from src.scoring.contract import ScoringConfig
from src.scoring.lm_studio import ModelCallError, SmallModelConfig
from src.scoring.model_vote import parse_vote
from src.scoring.rules_baseline import RulesBaselineService


_CASE = Path(__file__).resolve().parents[1] / "tests" / "fixtures" / "catalog_revision.json"


class ScriptedClient:
    def __init__(self, *answers):
        self.answers = iter(answers)
        self.calls = []

    def generate(self, model, messages, schema, **options):
        self.calls.append((model.api_id, [dict(item) for item in messages], schema, options))
        return next(self.answers)


def case(*answers):
    process = json.loads(_CASE.read_text())
    step = process["steps"][0]
    baseline = RulesBaselineService().score_process(process, ScoringConfig(signals_by_step={}))[0]
    models = {k: SmallModelConfig(name=k, provider=k, seed=1, temperature=0, endpoint="http://test/v1")
              for k in ("scorer_1", "scorer_2", "arbiter")}
    client = ScriptedClient(*answers)
    callbacks = DisputeCallbacks(client, models, process, 0, baseline, fields=["action_type", "role"],
                                 retries=0, reasoning_tokens=200)
    wire = {"step_id": step["step_id"], "score": 0.6, "confidence": 0.8, "recommended_technology": "manual",
            "evidence": [{"field": "steps[0].role", "quote": step["role"], "supports": "human-needed"}],
            "rationale": "Проверка специалистом", "limitation": "Требуется сотрудник",
            "effect_hypothesis": "Исходное время сохранится", "human_control": None,
            "software_task": None, "human_task": "Проверить исходный документ.",
            "suggested_ai_tool": None, "why_not_simpler": None}
    return callbacks, wire


def test_reviewer_only_receives_blinded_candidate_and_exact_change():
    callbacks, wire = case()
    vote = parse_vote(json.dumps(wire), callbacks.process, 0)
    callbacks.client.answers = iter([json.dumps(wire)])
    callbacks.reassess("scorer_1", vote, "Специалист отдельно проверяет дату")
    role, messages, _, opts = callbacks.client.calls[0]
    data = json.loads(messages[-1]["content"])
    assert role == "scorer_1" and opts["thinking"] is False
    assert data["proposed_change"] == "Специалист отдельно проверяет дату"
    assert data["proposal_to_review"]["technology"] == "manual"
    assert "options" not in data and "reviews" not in data
    assert "score" not in data["proposal_to_review"]
    assert data["proposal_to_review"]["human_task"] == vote.human_task
    assert data["proposal_to_review"]["software_task"] is None
    assert "Для rule_check используй явные правила" in messages[0]["content"]


def test_final_arbiter_has_unstructured_then_schema_call_and_cannot_revise():
    callbacks, wire = case()
    vote = parse_vote(json.dumps(wire), callbacks.process, 0)
    callbacks.client.answers = iter(["Краткая предварительная оценка",
                                     json.dumps(dict(wire, selection="new", change="Иной контроль"))])
    with pytest.raises(ValueError):
        callbacks.decide({"scorer_1": vote}, [], False)
    first, second = callbacks.client.calls
    assert first[2] is None and first[3]["thinking"] is True
    assert second[3]["thinking"] is False
    assert all("Для rule_check используй явные правила" in call[1][0]["content"] for call in (first, second))
    assert second[2]["properties"]["selection"]["enum"] == ["scorer_1"]
    assert json.loads(second[1][-1]["content"])["preliminary_assessment"] == "Краткая предварительная оценка"


def test_arbiter_reports_unverified_evidence_after_exhausting_repairs():
    callbacks, wire = case()
    vote = parse_vote(json.dumps(wire), callbacks.process, 0)
    false_quote = dict(wire["evidence"][0], quote="Выдуманная роль")
    response = json.dumps(dict(wire, selection="scorer_1", change="", evidence=[false_quote]))
    callbacks.client.answers = iter(["Оценка", response, response])
    callbacks.retries = 1
    with pytest.raises(ModelCallError) as error:
        callbacks.decide({"scorer_1": vote}, [], False)
    assert error.value.issue == "unverified_evidence"
    assert len(callbacks.client.calls) == 3


def test_replay_checks_process_model_and_original_citation_quality(tmp_path):
    callbacks, wire = case()
    vote = parse_vote(json.dumps(wire), callbacks.process, 0)
    record = {"vote": vote.model_dump(mode="json"), "citation_count": 1}
    archive = {"process_sha256": _digest(callbacks.process), "step_id": wire["step_id"],
               "votes": {role: dict(record, model_id=role) for role in ("scorer_1", "scorer_2")}}
    archive_path = tmp_path / "votes.json"

    def replay():
        archive_path.write_text(json.dumps(archive))
        return _replay(archive_path, callbacks.process, callbacks.process["steps"][0], callbacks.models)

    assert replay()["scorer_1"] == vote
    archive["votes"]["scorer_2"]["citation_count"] = 2
    with pytest.raises(ValueError, match="цитаты"):
        replay()
    archive["process_sha256"] = "stale"
    with pytest.raises(ValueError, match="другому процессу"):
        replay()


def test_cli_applies_project_policy_and_distinguishes_selected_work_from_arbiter_score(monkeypatch, tmp_path):
    from argparse import Namespace

    from eval import check_arbitration
    from src.scoring.arbitration import Decision

    _, wire = case()
    process = json.loads(_CASE.read_text())
    process["steps"][0]["automation_policy"] = "human_review"
    test_process = tmp_path / "review.json"
    test_process.write_text(json.dumps(process), encoding="utf-8")
    wire["human_control"] = "Исполнитель сверяет документ и подтверждает результат."

    def vote(score):
        return parse_vote(json.dumps(dict(wire, score=score)), process, 0)

    class Callbacks:
        call_seconds = []

        def __init__(self, *args, **kwargs):
            pass

        def initial(self, role):
            return vote(0.2 if role == "scorer_1" else 0.9)

        def decide(self, options, rounds, can_revise):
            return Decision("scorer_1", vote(0.3))

        def reassess(self, *args):
            pytest.fail("A selection-only decision cannot request reassessment")

    monkeypatch.setattr(check_arbitration, "DisputeCallbacks", Callbacks)
    path = tmp_path / "initial.json"
    args = Namespace(process=test_process, step=wire["step_id"], models=check_arbitration._CONFIG / "models.yaml",
                     arbiter_id=None, initial_votes=None, save_initial=path)
    output = check_arbitration.evaluate(args)
    assert output["resolved_by"] == "arbiter" and output["initial_source"] == "live"
    assert output["selected_id"] == "scorer_1" and output["revision_rounds"] == []
    assert output["arbiter_vote"]["raw_score"]["score"] == 0.3
    assert output["selected_proposal"]["verified_evidence"]
    args.initial_votes, args.save_initial = path, None
    again = check_arbitration.evaluate(args)
    assert again["initial_source"] == "recorded"
    assert again["arbiter_vote"] == output["arbiter_vote"]


@pytest.mark.parametrize("fixed", [True, False])
def test_reassessment_corrects_only_the_reviewer_and_preserves_a_persistent_conflict(fixed):
    callbacks, wire = case()
    candidate = parse_vote(json.dumps(wire), callbacks.process, 0)
    conflict = dict(wire, score=0.1, software_task=None, human_task="Проверить исходный документ.")
    correction = dict(conflict, score=0.9) if fixed else conflict
    callbacks.client.answers = iter([json.dumps(conflict), json.dumps(correction)])
    result = callbacks.reassess("scorer_2", candidate, "Сверять поле с оригиналом вручную.")
    assert [r for r, *_ in callbacks.client.calls] == ["scorer_2", "scorer_2"]
    assert result.coherence_conflict is not fixed
    assert result.raw_score.score == correction["score"]
    for _, messages, _, _ in callbacks.client.calls:
        user_data = json.loads(messages[-1]["content"])
        assert "options" not in user_data and "reviews" not in user_data


def test_cli_short_service_step_uses_no_models_and_cannot_record_initial_votes(monkeypatch, tmp_path):
    from argparse import Namespace

    from eval import check_arbitration
    def unexpected_request(*args, **kwargs):
        pytest.fail("Deterministic step contacted LM Studio")

    monkeypatch.setattr(check_arbitration.LMStudioClient, "_request", unexpected_request)
    args = Namespace(process=_CASE, step="read", models=check_arbitration._CONFIG / "models.yaml",
                     arbiter_id=None, initial_votes=None, save_initial=None)
    result = check_arbitration.evaluate(args)
    assert result["technology"] == "none" and result["verdict"] == "no_change"
    assert not result["initial_votes"] and not result["timings"]
    args.save_initial = tmp_path / "votes.json"
    with pytest.raises(ValueError):
        check_arbitration.evaluate(args)
    assert not args.save_initial.exists()


def test_mac_archive_keeps_original_scores_without_inventing_a_work_split():
    from src.scoring.lm_studio import load_small_models
    from src.to_be.comparison import ProcessSnapshot

    root = _CASE.parents[2]
    process = ProcessSnapshot.capture(json.loads((root / "case_files/processes/P001.json").read_text())).read()
    target = next(step for step in process["steps"] if step["step_id"] == "s2")
    path = root / "eval/fixtures/P001_s2_mac_votes.json"
    records = json.loads(path.read_text())["votes"]
    votes = _replay(path, process, target, load_small_models())
    for role, vote in votes.items():
        assert vote.software_task is None and vote.human_task is None
        assert not vote.coherence_conflict and not vote.coherence_retry_attempted
        assert vote.raw_score.score == records[role]["vote"]["raw_score"]["score"]
        assert vote.verified_evidence
