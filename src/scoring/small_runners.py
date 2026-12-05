"""Collect independent model votes before arbitration or policy enforcement."""

from collections.abc import Collection
from pathlib import Path
from threading import Lock

from pydantic import Field, TypeAdapter
from yaml import safe_load

from .coherence import CoherenceSettings
from .contract import ContractModel, ModelIssue, ModelStatus, Process, RoleStatus, ScoringConfig
from .lm_studio import LMStudioClient, ModelCallError, SmallModelConfig, SmallRole, load_small_models
from .model_vote import INITIAL_VOTE_INSTRUCTION, ParsedVote, parse_vote, vote_messages, vote_schema


_CONFIG = Path(__file__).resolve().parents[2] / "config"


class Attempt(ContractModel):
    # Zero attempts means the same role already failed for this request.
    attempts: int = Field(ge=0)
    vote: ParsedVote | None = None
    issue: ModelIssue | None = None
    detail: str | None = None


class SmallModelRunners:
    def __init__(
        self, *, client: LMStudioClient | None = None,
        models_path: Path = _CONFIG / "models.yaml", scoring_path: Path = _CONFIG / "scoring.yaml",
    ) -> None:
        self.models = load_small_models(models_path)
        self.client = client if client is not None else LMStudioClient()
        scoring = safe_load(scoring_path.read_text(encoding="utf-8"))
        self.coherence = CoherenceSettings.model_validate(scoring["coherence_check"])
        self.automated = scoring["rules_baseline"]["already_automated"]
        self.fields = TypeAdapter(list[str]).validate_python(scoring["evidence"]["allowed_fields"], strict=True)
        self.retries = TypeAdapter(int).validate_python(scoring["retries_on_invalid_output"], strict=True)
        if self.retries < 0:
            raise ValueError("retries_on_invalid_output must be nonnegative")
        self.schema = vote_schema()
        self._generation_lock = Lock()

    def models_available(self, *, arbiter: SmallModelConfig | None = None) -> ModelStatus:
        """Check exact IDs in the server inventory; this does not run inference."""
        listings: dict[str, set[str] | ModelCallError] = {}
        statuses = {"arbiter": RoleStatus(state="unchecked")}
        models: dict[str, SmallModelConfig] = dict(self.models)
        if arbiter is not None:
            models["arbiter"] = arbiter
        for role, model in models.items():
            if model.endpoint not in listings:
                try:
                    listings[model.endpoint] = set(self.client.list_models(model))
                except ModelCallError as exc:
                    listings[model.endpoint] = exc
            listing = listings[model.endpoint]
            if isinstance(listing, ModelCallError):
                status = RoleStatus(state="unavailable", model_name=model.api_id, detail=listing.detail)
            elif model.api_id in listing:
                status = RoleStatus(state="available", model_name=model.api_id,
                                    detail="Сервер показывает этот ID. Генерация не проверялась.")
            else:
                status = RoleStatus(state="unavailable", model_name=model.api_id,
                                    detail="Сервер доступен, но точный model_id отсутствует в /v1/models.")
            statuses[role] = status
        return ModelStatus(**statuses)

    def collect(
        self, process: Process, cfg: ScoringConfig, *, step_id: str | None = None,
        step_ids: Collection[str] | None = None,
    ) -> dict[str, dict[SmallRole, Attempt]]:
        """Run scorer 1 over the selected steps, then scorer 2 over the same As-Is."""
        if step_id is not None:
            if step_ids is not None:
                raise ValueError("Укажите либо step_id, либо step_ids.")
            step_ids = (step_id,)
        if isinstance(step_ids, str):
            raise TypeError("Для одного шага передайте step_id или список из одного идентификатора.")
        selected = None if step_ids is None else set(step_ids)
        steps = [(index, step["step_id"]) for index, step in enumerate(process["steps"])
                 if selected is None or step["step_id"] in selected]
        results: dict[str, dict[SmallRole, Attempt]] = {key: {} for _, key in steps}
        if selected is not None and (missing := selected.difference(results)):
            raise ValueError(f"В процессе нет шагов с идентификаторами {sorted(missing)!r}.")
        if cfg.mode == "rules_only" or not steps:
            return results

        # A shared runner serves only one generation batch at a time on the Mac.
        with self._generation_lock:
            for role, model in self.models.items():
                skipped_reason = None
                for index, key in steps:
                    if skipped_reason is not None:
                        results[key][role] = Attempt(attempts=0, issue="unavailable", detail=skipped_reason)
                        continue
                    signals = cfg.signals_by_step.get(key, [])
                    result, stop_role = self._score_step(model, process, index, signals)
                    results[key][role] = result
                    if stop_role:
                        skipped_reason = f"Вызов пропущен после ошибки этой роли. {result.detail}"
        return results

    def _score_step(
        self, model: SmallModelConfig, process: Process, index: int, signals: list[str],
    ) -> tuple[Attempt, bool]:
        messages = vote_messages(process, index, signals, fields=self.fields)
        messages[0]["content"] += "\n" + INITIAL_VOTE_INSTRUCTION
        instruction = messages[0]["content"]
        for attempt in range(1, self.retries + 2):
            try:
                content = self.client.complete(model, messages, self.schema)
            except ModelCallError as exc:
                if exc.issue != "invalid_output":
                    return Attempt(attempts=attempt, issue=exc.issue, detail=exc.detail), exc.stop_role
                detail = exc.detail
            else:
                try:
                    vote = parse_vote(content, process, index)
                except ValueError:
                    detail = "Ответ оценщика не прошёл проверку формата или полей текущего шага."
                else:
                    if not vote.verified_evidence:
                        return Attempt(attempts=attempt, vote=vote, issue="unverified_evidence",
                                       detail="Ни одна цитата оценщика не подтвердилась."), False
                    step = process["steps"][index]
                    code_resolved = step["automation_policy"] == "manual_only" or (
                        step["automation_policy"] == "allow" and not signals
                        and step["role"] in self.automated["roles"]
                        and step["processing_min"] <= self.automated["max_processing_min"]
                    )
                    if not code_resolved:
                        def correct(revised_messages):
                            content = self.client.complete(model, revised_messages, self.schema)
                            return parse_vote(content, process, index)
                        vote = self.coherence.check_vote(vote, messages, correct)
                    return Attempt(attempts=attempt + int(vote.coherence_retry_attempted), vote=vote), False
            if attempt <= self.retries:
                # A deterministic retry must change the prompt. Never include a peer's vote.
                messages[0]["content"] = (
                    f"{instruction}\nИсправь формат. Попытка {attempt + 1}. {detail} "
                    "Верни один полный JSON со всеми обязательными полями. "
                    "Скопируй step_id и цитаты из входа, путь к полю начни с указанного step_path."
                )
        return Attempt(attempts=self.retries + 1, issue="invalid_output", detail=detail), False
