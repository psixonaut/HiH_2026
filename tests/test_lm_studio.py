import json

import httpx
import pytest
from pydantic import ValidationError
from yaml import safe_dump

from src.scoring.lm_studio import LMStudioClient, ModelCallError, SmallModelConfig, load_small_models


def config_for(i):
    return {"name": f"Display {i}", "model_id": f"vendor{i}/model-q4", "provider": f"company {i}",
            "endpoint": f"http://server{i}.test/v1/", "seed": i, "temperature": 0.0}


@pytest.fixture
def model():
    return SmallModelConfig(**config_for(1))


def test_config_reads_exact_role_parameters_and_model_id(tmp_path):
    entries = {role: config_for(i) for i, role in enumerate(("scorer_1", "scorer_2", "arbiter"), 1)}
    del entries["scorer_1"]["model_id"]
    entries["scorer_2"]["max_tokens"] = 400
    entries["scorer_2"]["language_note"] = "Text kept for human evaluation"
    path = tmp_path / "models.yaml"
    path.write_text(safe_dump(entries))
    models = load_small_models(path)
    assert list(models) == ["scorer_1", "scorer_2"]
    assert models["scorer_1"].api_id == "Display 1"
    assert models["scorer_2"].api_id == "vendor2/model-q4"
    assert models["scorer_2"].endpoint == "http://server2.test/v1"
    assert models["scorer_2"].seed == 2 and models["scorer_2"].max_tokens == 400


@pytest.mark.parametrize(("field", "duplicate"), [
    ("provider", "  COMPANY 1 "), ("model_id", "  VENDOR1/model-Q4 "),
])
def test_config_blocks_duplicate_roles_even_for_the_arbiter(tmp_path, field, duplicate):
    entries = {role: config_for(i) for i, role in enumerate(("scorer_1", "scorer_2", "arbiter"), 1)}
    entries["arbiter"][field] = duplicate
    path = tmp_path / "models.yaml"
    path.write_text(safe_dump(entries))
    with pytest.raises(ValueError, match="distinct"):
        load_small_models(path)


@pytest.mark.parametrize("extra", [
    {"thinking": True}, {"endpoint": "not-a-url"}, {"seed": "1"}, {"max_tokens": 0},
])
def test_invalid_config_fails_before_network(extra):
    with pytest.raises(ValidationError):
        SmallModelConfig(**(config_for(1) | extra))


def test_structured_request_uses_exact_model_id_and_keeps_reasoning_out(model):
    content = '{"name": "Проверка"}'
    messages = [{"role": "user", "content": "Шаг 1"}]
    schema = {"type": "object", "properties": {"name": {"type": "string"}}}

    def handle(request):
        assert request.method == "POST"
        assert str(request.url) == "http://server1.test/v1/chat/completions"
        payload = json.loads(request.content)
        assert payload["model"] == model.api_id
        assert payload["messages"] == messages
        assert payload["temperature"] == 0.0 and payload["seed"] == 1
        assert payload["top_k"] == 1 and payload["max_tokens"] == model.max_tokens and payload["stream"] is False
        assert payload["response_format"]["type"] == "json_schema"
        assert payload["reasoning_effort"] == "none"
        spec = payload["response_format"]["json_schema"]
        assert spec["name"] and spec["strict"] is True and spec["schema"] == schema
        message = {"role": "assistant", "content": content, "reasoning_content": "discard me"}
        return httpx.Response(200, json={"model": model.api_id, "choices": [{"message": message, "finish_reason": "stop"}]})

    client = LMStudioClient(transport=httpx.MockTransport(handle))
    assert client.complete(model, messages, schema) == content


def test_arbiter_free_pass_is_separate_from_structured_output(model):
    def handle(request):
        payload = json.loads(request.content)
        assert "response_format" not in payload and "reasoning_effort" not in payload
        assert payload["max_tokens"] == 200
        return httpx.Response(200, json={"choices": [{
            "message": {"content": "Краткий вывод"}, "finish_reason": "stop"
        }]})

    client = LMStudioClient(transport=httpx.MockTransport(handle))
    assert client.generate(model, [], None, max_tokens=200, thinking=True) == "Краткий вывод"
    with pytest.raises(ValueError):
        client.generate(model, [], {"type": "object"}, thinking=True)


def test_catalog_preserves_ids_and_empty_list_is_valid(model):
    catalogs = iter([[], ["third-party/first-visible", model.api_id]])

    def handle(request):
        assert request.method == "GET" and request.url.path == "/v1/models"
        return httpx.Response(200, json={"data": [{"id": item} for item in next(catalogs)]})

    client = LMStudioClient(transport=httpx.MockTransport(handle))
    assert client.list_models(model) == []
    assert client.list_models(model) == ["third-party/first-visible", model.api_id]


@pytest.mark.parametrize(("status", "issue", "stop_role"), [
    (400, "unavailable", False), (413, "unavailable", False), (422, "unavailable", False),
    (404, "unavailable", True), (429, "unavailable", True), (503, "unavailable", True),
    (408, "timeout", False), (504, "timeout", False),
])
def test_server_error_has_typed_outcome_without_echoing_body(model, status, issue, stop_role):
    client = LMStudioClient(transport=httpx.MockTransport(lambda req: httpx.Response(status, text="private data")))
    with pytest.raises(ModelCallError) as failure:
        client.complete(model, [], {})
    assert failure.value.issue == issue
    assert failure.value.stop_role is stop_role
    assert "private data" not in str(failure.value)


@pytest.mark.parametrize(("error", "issue"), [(httpx.ReadTimeout, "timeout"), (httpx.ConnectError, "unavailable")])
def test_transport_errors_remain_distinguishable(model, error, issue):
    def handle(request):
        raise error("internal details", request=request)

    client = LMStudioClient(transport=httpx.MockTransport(handle))
    with pytest.raises(ModelCallError) as failure:
        client.complete(model, [], {})
    assert failure.value.issue == issue
    assert failure.value.stop_role == (issue == "unavailable")
    assert "internal details" not in str(failure.value)


@pytest.mark.parametrize("data", [
    {"choices": []},
    {"choices": [{"message": {"content": "{}"}, "finish_reason": "length"}]},
    {"choices": [{"message": {"content": "{}"}}]},
    {"choices": [{"message": {"content": "{}", "refusal": "declined"}, "finish_reason": "stop"}]},
    {"choices": [{"message": {"reasoning_content": "no final result"}, "finish_reason": "stop"}]},
    {"choices": [{"message": {"content": []}, "finish_reason": "stop"}]},
])
def test_incomplete_or_refused_answers_do_not_produce_a_vote(model, data):
    client = LMStudioClient(transport=httpx.MockTransport(lambda request: httpx.Response(200, json=data)))
    with pytest.raises(ModelCallError) as failure:
        client.complete(model, [], {})
    assert failure.value.issue == "invalid_output"


def test_rejects_answer_attributed_to_a_different_model(model):
    data = {"model": "another-model", "choices": [{"finish_reason": "stop", "message": {"content": "{}"}}]}
    client = LMStudioClient(transport=httpx.MockTransport(lambda request: httpx.Response(200, json=data)))
    with pytest.raises(ModelCallError) as failure:
        client.complete(model, [], {})
    assert failure.value.issue == "unavailable"


@pytest.mark.parametrize("response", [
    httpx.Response(200, text="not JSON"), httpx.Response(200, json=[]),
    httpx.Response(200, json={"data": [None]}),
])
def test_malformed_catalog_fails_explicitly(model, response):
    client = LMStudioClient(transport=httpx.MockTransport(lambda request: response))
    with pytest.raises(ModelCallError) as failure:
        client.list_models(model)
    assert failure.value.issue == "invalid_output"
