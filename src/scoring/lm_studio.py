"""One OpenAI-compatible LM Studio request at a time for the configured scorers."""

from math import isfinite
from pathlib import Path
from typing import Any, Literal

import httpx
from pydantic import BaseModel, ConfigDict, Field, field_validator
from yaml import safe_load

from .contract import ModelIssue, Text


_MODEL_CONFIG = Path(__file__).resolve().parents[2] / "config" / "models.yaml"
SmallRole = Literal["scorer_1", "scorer_2"]


class ModelIdentity(BaseModel):
    # models.yaml also carries deployment/evaluation notes.
    model_config = ConfigDict(frozen=True, strict=True, allow_inf_nan=False)
    name: Text
    provider: Text
    model_id: Text | None = None

    @property
    def api_id(self) -> str:
        return self.model_id or self.name


class SmallModelConfig(ModelIdentity):
    endpoint: Text
    seed: int
    temperature: float = Field(ge=0, le=2)
    thinking: Literal[False] = False
    max_tokens: int = Field(default=1024, gt=0)

    @field_validator("endpoint")
    @classmethod
    def validate_endpoint(cls, value: str) -> str:
        try:
            url = httpx.URL(value)
        except httpx.InvalidURL:
            raise ValueError("Invalid LM Studio endpoint") from None
        if url.scheme not in {"http", "https"} or not url.host or url.query or url.fragment:
            raise ValueError("Expected an HTTP(S) API base URL without query or fragment")
        return value.rstrip("/")


def load_small_models(path: Path = _MODEL_CONFIG) -> dict[SmallRole, SmallModelConfig]:
    config = safe_load(path.read_text(encoding="utf-8"))
    roles = ("scorer_1", "scorer_2", "arbiter")
    if not isinstance(config, dict) or not all(role in config for role in roles):
        raise ValueError("Expected scorer_1, scorer_2 and arbiter in models.yaml")
    identities = [ModelIdentity.model_validate(config[role]) for role in roles]
    if len({model.provider.casefold() for model in identities}) != len(roles):
        raise ValueError("The scoring roles need three distinct providers")
    if len({model.api_id.casefold() for model in identities}) != len(roles):
        raise ValueError("The scoring roles need three distinct model IDs")
    return {role: SmallModelConfig.model_validate(config[role]) for role in ("scorer_1", "scorer_2")}


class ModelCallError(Exception):
    """Typed model-attempt failure. Details exclude model output and submitted texts."""

    def __init__(self, issue: ModelIssue, detail: str = "", *, stop_role: bool | None = None) -> None:
        self.issue = issue
        self.detail = detail or issue
        self.stop_role = issue == "unavailable" if stop_role is None else stop_role
        super().__init__(self.detail)


class LMStudioClient:
    def __init__(self, *, transport: httpx.BaseTransport | None = None, timeout: float = 120.0) -> None:
        if not isfinite(timeout) or timeout <= 0:
            raise ValueError("timeout must be a positive finite number of seconds")
        self._transport = transport
        self._timeout = httpx.Timeout(timeout, connect=min(timeout, 5.0))

    def _request(
        self, method: str, url: str, payload: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        try:
            with httpx.Client(transport=self._transport, timeout=self._timeout, trust_env=False) as client:
                response = client.request(method, url, json=payload)
        except httpx.TimeoutException:
            raise ModelCallError("timeout", "Истекло время ожидания ответа LM Studio.") from None
        except httpx.RequestError:
            raise ModelCallError("unavailable", "Не удалось связаться с LM Studio.") from None
        if response.status_code in {408, 504}:
            raise ModelCallError("timeout", f"Истекло время ожидания LM Studio (HTTP {response.status_code}).")
        if not response.is_success:
            # A request-specific rejection (e.g. a step exceeding the context window)
            # says nothing about whether the same model can handle the next step.
            stop_role = response.status_code not in {400, 413, 422}
            raise ModelCallError("unavailable", f"LM Studio отклонила запрос (HTTP {response.status_code}).",
                                 stop_role=stop_role)
        try:
            data = response.json()
        except ValueError:
            raise ModelCallError("invalid_output", "LM Studio вернула нечитаемый JSON.") from None
        if not isinstance(data, dict):
            raise ModelCallError("invalid_output", "В ответе LM Studio ожидался объект JSON.")
        if data.get("error"):
            raise ModelCallError("unavailable", "LM Studio сообщила об ошибке выполнения запроса.")
        return data

    def list_models(self, model: SmallModelConfig) -> list[str]:
        """Visible server IDs. With JIT enabled this list can include unloaded models."""
        data = self._request("GET", f"{model.endpoint}/models").get("data")
        if not isinstance(data, list) or not all(
            isinstance(item, dict) and isinstance(item.get("id"), str) and item["id"].strip()
            for item in data
        ):
            raise ModelCallError("invalid_output", "Не удалось прочитать список моделей LM Studio.")
        return [item["id"] for item in data]

    def complete(
        self, model: SmallModelConfig, messages: list[dict[str, str]], schema: dict[str, Any],
    ) -> str:
        return self.generate(model, messages, schema)

    def generate(
        self, model: SmallModelConfig, messages: list[dict[str, str]], schema: dict[str, Any] | None,
        *, max_tokens: int | None = None, thinking: bool = False,
    ) -> str:
        if thinking and schema is not None:
            raise ValueError("Arbiter reasoning and structured output require separate requests")
        payload = {
            "model": model.api_id,
            "messages": messages,
            "temperature": model.temperature,
            "seed": model.seed,
            "max_tokens": model.max_tokens if max_tokens is None else max_tokens,
            "stream": False,
        }
        if not thinking:
            payload["reasoning_effort"] = "none"
        if schema is not None:
            payload["response_format"] = {"type": "json_schema", "json_schema": {
                "name": "step_score", "strict": True, "schema": schema,
            }}
        if model.temperature == 0:
            payload["top_k"] = 1
        data = self._request("POST", f"{model.endpoint}/chat/completions", payload)
        if "model" in data and data["model"] != model.api_id:
            raise ModelCallError("unavailable", "LM Studio указала в ответе другую модель.")
        choices = data.get("choices")
        if not isinstance(choices, list) or len(choices) != 1 or not isinstance(choices[0], dict):
            raise ModelCallError("invalid_output", "Ожидался один ответ оценщика.")
        answer = choices[0]
        if answer.get("finish_reason") != "stop":
            raise ModelCallError("invalid_output", "Оценщик не завершил выдачу полного ответа.")
        message = answer.get("message")
        if not isinstance(message, dict) or message.get("refusal") or message.get("role", "assistant") != "assistant":
            raise ModelCallError("invalid_output", "Ответ оценщика отсутствует или отклонён.")
        content = message.get("content")
        if not isinstance(content, str) or not content.strip():
            raise ModelCallError("invalid_output", "Оценщик не вернул текст результата.")
        return content
