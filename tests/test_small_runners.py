import json
from copy import deepcopy
from pathlib import Path

import httpx
import pytest
from yaml import safe_dump, safe_load

from src.analysis.diagnostics import diagnose_process
from src.scoring.contract import ScoringConfig
from src.scoring.lm_studio import LMStudioClient, load_small_models
from src.scoring.small_runners import SmallModelRunners


_FIXTURE = Path(__file__).parent / "fixtures" / "physical_inventory.json"
_SCORING_CONFIG = Path(__file__).resolve().parents[1] / "config" / "scoring.yaml"


@pytest.fixture
def process():
    return json.loads(_FIXTURE.read_text())


@pytest.fixture
def role_ids():
    return {role: model.api_id for role, model in load_small_models().items()}


def cfg(process, mode="auto"):
    return ScoringConfig(mode=mode, signals_by_step=diagnose_process(process).signals_by_step)


def answer(step_data, *, score=0.9, rationale="Решение принимает ответственный сотрудник."):
    step = step_data["step"]
    return {
        "step_id": step["step_id"],
        "score": score,
        "confidence": 0.8,
        "recommended_technology": "manual",
        "software_task": None, "human_task": "Сотрудник проверяет документы.",
        "rationale": rationale,
        "limitation": "Проверка остаётся ручной.",
        "effect_hypothesis": "Предполагаем сохранить порядок работы.",
        "evidence": [{
            "field": f"{step_data['step_path']}.automation_policy",
            "quote": step["automation_policy"], "supports": "human-needed",
        }],
        "human_control": None,
        "suggested_ai_tool": None,
        "why_not_simpler": None,
    }


def completion(content):
    return httpx.Response(200, json={
        "choices": [{"finish_reason": "stop", "message": {"role": "assistant", "content": content}}],
    })


def wire(respond, **runner_options):
    calls = []

    def handler(request):
        assert request.method == "POST"
        assert request.url.path.endswith("/chat/completions")
        body = json.loads(request.content)
        user_data = json.loads(next(m["content"] for m in body["messages"] if m["role"] == "user"))
        calls.append((body, user_data))
        return respond(body, user_data)

    client = LMStudioClient(transport=httpx.MockTransport(handler))
    return SmallModelRunners(client=client, **runner_options), calls


def test_each_model_scores_every_step_independently_in_one_pass(process, role_ids):
    before = deepcopy(process)
    marker = "Контрольная фраза только первого оценщика."

    def reply(body, data):
        if body["model"] == role_ids["scorer_1"]:
            vote = answer(data, score=0.86, rationale=marker)
        else:
            assert marker not in str(body["messages"])
            vote = answer(data, score=0.92)
        return completion(json.dumps(vote, ensure_ascii=False))

    runners, calls = wire(reply)
    votes = runners.collect(process, cfg(process))
    ids = [step["step_id"] for step in process["steps"]]
    assert list(votes) == ids
    assert [(body["model"], data["step"]["step_id"]) for body, data in calls] == [
        (role_ids[role], step_id) for role in ("scorer_1", "scorer_2") for step_id in ids
    ]
    n = len(ids)
    assert [data for _, data in calls[:n]] == [data for _, data in calls[n:]]
    for i, step_id in enumerate(ids):
        for role, score in (("scorer_1", 0.86), ("scorer_2", 0.92)):
            outcome = votes[step_id][role]
            assert outcome.attempts == 1 and outcome.issue is None
            assert outcome.vote.raw_score.score == score
            assert outcome.vote.raw_score.evidence_quality == 1
            assert outcome.vote.verified_evidence[0].field == f"steps[{i}].automation_policy"
    assert process == before


def test_single_step_keeps_original_index_and_rules_only_skips_network(process):
    def reply(body, data):
        return completion(json.dumps(answer(data)))

    runners, calls = wire(reply)
    step_id = process["steps"][1]["step_id"]
    assert runners.collect(process, cfg(process, "rules_only"), step_id=step_id) == {step_id: {}}
    assert not calls
    votes = runners.collect(process, cfg(process), step_id=step_id)
    assert list(votes) == [step_id]
    assert [data["step_path"] for _, data in calls] == ["steps[1]", "steps[1]"]
    for attempt in votes[step_id].values():
        assert attempt.vote.verified_evidence[0].field == "steps[1].automation_policy"


def test_subset_scores_only_requested_ids_in_process_order_with_original_citations(process, role_ids):
    runners, calls = wire(lambda _, data: completion(json.dumps(answer(data))))
    first, _, last = [step["step_id"] for step in process["steps"]]
    votes = runners.collect(process, cfg(process), step_ids=[last, first])
    assert list(votes) == [first, last]
    assert [(body["model"], data["step_path"]) for body, data in calls] == [
        (role_ids[role], path) for role in role_ids for path in ("steps[0]", "steps[2]")
    ]
    for _, data in calls:
        assert {"field": data["step_path"] + ".automation_policy",
                "quote": data["step"]["automation_policy"]} in data["source_fields"]
        assert all(row["field"] == "description" or row["field"].startswith(data["step_path"] + ".")
                   for row in data["source_fields"])


def test_empty_and_invalid_subsets_make_no_requests(process):
    runners, calls = wire(lambda *_: pytest.fail("No generation expected"))
    assert runners.collect(process, cfg(process), step_ids=[]) == {}
    with pytest.raises(ValueError, match="missing"):
        runners.collect(process, cfg(process), step_ids=[process["steps"][0]["step_id"], "missing"])
    with pytest.raises(ValueError, match="step_ids"):
        runners.collect(process, cfg(process), step_id="missing", step_ids=[])
    assert not calls


@pytest.mark.parametrize("eventual_success", [True, False], ids=["retry-succeeds", "retry-exhausted"])
def test_malformed_content_retries_only_the_failing_model(process, role_ids, tmp_path, eventual_success):
    params = safe_load(_SCORING_CONFIG.read_text())
    params["retries_on_invalid_output"] = 1
    scoring_path = tmp_path / "scoring.yaml"
    scoring_path.write_text(safe_dump(params))
    first_attempts = 0

    def reply(body, data):
        nonlocal first_attempts
        if body["model"] == role_ids["scorer_1"]:
            first_attempts += 1
            if first_attempts == 1 or not eventual_success:
                return completion('{"step_id":')
        return completion(json.dumps(answer(data)))

    runners, calls = wire(reply, scoring_path=scoring_path)
    step_id = process["steps"][0]["step_id"]
    votes = runners.collect(process, cfg(process), step_id=step_id)[step_id]
    first = votes["scorer_1"]
    assert first.attempts == 2 and len(calls) == 3
    assert calls[0][0]["messages"] != calls[1][0]["messages"]
    assert calls[0][1] == calls[1][1]
    if eventual_success:
        assert first.vote and first.issue is None
    else:
        assert first.vote is None and first.issue == "invalid_output"
    second = votes["scorer_2"]
    assert second.attempts == 1 and second.vote and second.issue is None


def test_unavailable_first_model_does_not_block_second_model_or_later_runs(process, role_ids):
    first_offline = True

    def reply(body, data):
        if first_offline and body["model"] == role_ids["scorer_1"]:
            raise httpx.ConnectError("model server offline")
        return completion(json.dumps(answer(data)))

    runners, calls = wire(reply)
    votes = runners.collect(process, cfg(process))
    for i, row in enumerate(votes.values()):
        assert row["scorer_1"].issue == "unavailable"
        assert row["scorer_1"].attempts == (1 if i == 0 else 0)
        assert row["scorer_1"].vote is None
        assert row["scorer_2"].issue is None and row["scorer_2"].vote
    assert len(calls) == 1 + len(process["steps"])

    first_offline = False
    first_id = process["steps"][0]["step_id"]
    again = runners.collect(process, cfg(process), step_id=first_id)
    assert again[first_id]["scorer_1"].issue is None and again[first_id]["scorer_1"].vote


@pytest.mark.parametrize(("http_status", "issue"), [(413, "unavailable"), (408, "timeout")])
def test_error_on_one_step_allows_the_same_model_to_score_the_next(process, role_ids, http_status, issue):
    first, second = [step["step_id"] for step in process["steps"][:2]]

    def reply(body, data):
        if body["model"] == role_ids["scorer_1"] and data["step"]["step_id"] == first:
            return httpx.Response(http_status)
        return completion(json.dumps(answer(data)))

    runners, _ = wire(reply)
    votes = runners.collect(process, cfg(process))
    assert votes[first]["scorer_1"].issue == issue
    assert votes[first]["scorer_1"].attempts == 1
    assert votes[second]["scorer_1"].issue is None and votes[second]["scorer_1"].vote
    assert all(roles["scorer_2"].issue is None for roles in votes.values())


def test_unverified_quote_has_zero_weight_without_poisoning_the_other_vote(process, role_ids):
    def reply(body, data):
        vote = answer(data)
        if body["model"] == role_ids["scorer_1"]:
            vote["evidence"][0]["quote"] = "allow"
        return completion(json.dumps(vote))

    runners, calls = wire(reply)
    step_id = process["steps"][-1]["step_id"]
    outcomes = runners.collect(process, cfg(process), step_id=step_id)[step_id]
    unverified = outcomes["scorer_1"]
    assert unverified.issue == "unverified_evidence" and unverified.attempts == 1
    assert unverified.vote.raw_score.evidence_quality == 0
    assert unverified.vote.verified_evidence == []
    assert outcomes["scorer_2"].vote.raw_score.evidence_quality == 1
    assert len(calls) == 2


def test_status_checks_exact_ids_listed_by_the_server(role_ids, tmp_path):
    models_config = safe_load(_SCORING_CONFIG.with_name("models.yaml").read_text())
    for role in role_ids:
        models_config[role]["endpoint"] = "http://lm-studio.test/v1"
    models_path = tmp_path / "models.yaml"
    models_path.write_text(safe_dump(models_config))
    paths = []

    def handler(request):
        assert request.method == "GET"
        paths.append(request.url.path)
        return httpx.Response(200, json={"data": [
            {"id": role_ids["scorer_1"] + "-similar"},
            {"id": role_ids["scorer_2"]},
        ]})

    client = LMStudioClient(transport=httpx.MockTransport(handler))
    status = SmallModelRunners(client=client, models_path=models_path).models_available()
    assert paths == ["/v1/models"]
    assert status.scorer_1.state == "unavailable"
    assert status.scorer_2.state == "available"
    assert status.arbiter.state == "unchecked"


@pytest.mark.parametrize("separate_endpoint", [False, True])
def test_three_role_status_reads_each_endpoint_once_without_generation(role_ids, separate_endpoint):
    urls = []
    def handler(request):
        assert request.method == "GET"
        urls.append(str(request.url))
        return httpx.Response(200, json={"data": [{"id": role_ids["scorer_1"]}, {"id": "test-arbiter"}]})

    runners = SmallModelRunners(client=LMStudioClient(transport=httpx.MockTransport(handler)))
    small_model = runners.models["scorer_1"]
    endpoint = "http://arbiter.test/v1" if separate_endpoint else small_model.endpoint
    arbiter = small_model.model_copy(update={"endpoint": endpoint, "model_id": "test-arbiter"})
    status = runners.models_available(arbiter=arbiter)
    assert status.arbiter.state == "available" and status.arbiter.model_name == "test-arbiter"
    assert status.scorer_1.state == "available" and status.scorer_2.state == "unavailable"
    assert urls == [f"{url}/models" for url in dict.fromkeys([small_model.endpoint, endpoint])]


@pytest.mark.parametrize(("score", "software", "human", "conflict"), [
    (0.2499, None, "Проверить комплект.", True),
    (0.25, None, "Проверить комплект.", False),
    (0.7499, "Проверить поля.", None, False),
    (0.75, "Проверить поля.", None, True),
])
def test_work_split_boundary_retries_only_the_conflicting_scorer(process, role_ids, score, software, human, conflict):
    process["steps"][0]["automation_policy"] = "allow"
    step_id = process["steps"][0]["step_id"]
    peer_note = "Фраза, которую второй оценщик не должен видеть."

    def reply(body, data):
        if body["model"] == role_ids["scorer_1"]:
            vote = answer(data, rationale=peer_note)
        else:
            assert peer_note not in str(body["messages"])
            vote = dict(answer(data, score=score), software_task=software, human_task=human)
        return completion(json.dumps(vote, ensure_ascii=False))

    runner, calls = wire(reply)
    row = runner.collect(process, cfg(process), step_id=step_id)[step_id]
    assert [body["model"] for body, _ in calls] == [role_ids["scorer_1"]] + [role_ids["scorer_2"]] * (1 + conflict)
    assert row["scorer_2"].vote.coherence_conflict is conflict
    assert row["scorer_2"].vote.raw_score.score == score


@pytest.mark.parametrize("enabled", [True, False])
def test_correction_can_reconcile_the_score_and_can_be_disabled(process, role_ids, enabled, tmp_path):
    process["steps"][0]["automation_policy"] = "allow"
    first_id = process["steps"][0]["step_id"]
    config = safe_load(_SCORING_CONFIG.read_text())
    config["coherence_check"]["enabled"] = enabled
    path = tmp_path / "scoring.yaml"
    path.write_text(safe_dump(config))
    calls_to_second = 0

    def reply(body, data):
        nonlocal calls_to_second
        vote = answer(data)
        if body["model"] == role_ids["scorer_2"]:
            calls_to_second += 1
            vote["score"] = 0.1 if calls_to_second == 1 else 0.85
        return completion(json.dumps(vote, ensure_ascii=False))

    runner, _ = wire(reply, scoring_path=path)
    outcome = runner.collect(process, cfg(process), step_id=first_id)[first_id]["scorer_2"]
    assert calls_to_second == (2 if enabled else 1)
    assert outcome.vote.raw_score.score == (0.85 if enabled else 0.1)
    assert not outcome.vote.coherence_conflict and outcome.issue is None


def test_missing_both_tasks_uses_invalid_output_budget(process, role_ids, tmp_path):
    process["steps"][0]["automation_policy"] = "allow"
    step_id = process["steps"][0]["step_id"]
    config = safe_load(_SCORING_CONFIG.read_text())
    config["retries_on_invalid_output"] = 2
    path = tmp_path / "scoring.yaml"
    path.write_text(safe_dump(config))

    def reply(body, data):
        vote = answer(data)
        if body["model"] == role_ids["scorer_1"]:
            vote.update(software_task=None, human_task=None)
        return completion(json.dumps(vote))

    runner, calls = wire(reply, scoring_path=path)
    attempts = runner.collect(process, cfg(process), step_id=step_id)[step_id]
    assert attempts["scorer_1"].issue == "invalid_output" and attempts["scorer_1"].vote is None
    assert [body["model"] for body, _ in calls] == [role_ids["scorer_1"]] * 3 + [role_ids["scorer_2"]]


def test_timed_out_coherence_retry_preserves_the_evidenced_vote_and_its_original_score(process, role_ids):
    process["steps"][0]["automation_policy"] = "allow"
    step_id = process["steps"][0]["step_id"]

    def reply(body, data):
        if body["model"] == role_ids["scorer_1"]:
            if "previous_assessment" in data:
                assert data["previous_assessment"]["score"] == 0.1
                return httpx.Response(504)
            return completion(json.dumps(answer(data, score=0.1)))
        return completion(json.dumps(answer(data)))

    runner, calls = wire(reply)
    row = runner.collect(process, cfg(process), step_id=step_id)[step_id]
    vote = row["scorer_1"].vote
    assert len(calls) == 3 and row["scorer_2"].vote
    assert vote.coherence_conflict and vote.coherence_retry_attempted
    assert vote.coherence_correction_issue == "timeout"
    assert vote.coherence_previous_assessment.score == vote.raw_score.score == 0.1
    assert vote.raw_score.confidence == 0.8 and vote.raw_score.evidence_quality == 1
