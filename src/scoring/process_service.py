"""Score a complete validated process through local models and the offline baseline."""

from pathlib import Path
from threading import Lock

from yaml import safe_load

from .arbiter_lm import DisputeCallbacks
from .baseline_table import load_baseline_table
from .contract import BaselineTable, ModelStatus, Process, ScoringConfig, StepScore
from .lm_studio import LMStudioClient, SmallModelConfig
from .resolution import resolve_step
from .rules_baseline import RulesBaselineService
from .small_runners import SmallModelRunners


_CONFIG = Path(__file__).resolve().parents[2] / "config"


class ProcessScoringService:
    def __init__(
        self, *, models_path: Path = _CONFIG / "models.yaml",
        scoring_path: Path = _CONFIG / "scoring.yaml", arbiter_id: str | None = None,
        client: LMStudioClient | None = None,
    ) -> None:
        deployment = safe_load(models_path.read_text(encoding="utf-8"))
        self.settings = safe_load(scoring_path.read_text(encoding="utf-8"))
        self.client = client if client is not None else LMStudioClient(
            timeout=deployment.get("lm_studio", {}).get("request_timeout_seconds", 120.0),
        )
        self.runners = SmallModelRunners(client=self.client, models_path=models_path, scoring_path=scoring_path)
        arbiter = deployment["arbiter"].copy()
        if arbiter_id is not None:
            arbiter["model_id"] = arbiter_id
        self.arbiter = SmallModelConfig.model_validate(arbiter)
        self.models = {**self.runners.models, "arbiter": self.arbiter}
        if len({model.api_id.casefold() for model in self.models.values()}) != len(self.models):
            raise ValueError("У оценщиков и арбитра должны быть разные model_id.")
        self.reasoning_tokens = arbiter.get("reasoning_tokens_by_model_id", {}).get(
            self.arbiter.api_id, arbiter["max_reasoning_tokens"],
        )
        self._table = load_baseline_table(config_path=scoring_path)
        self.baseline = RulesBaselineService(table=self._table)
        # Keep scorer batches and their subsequent arbitration together on a single-model machine.
        self._inference_lock = Lock()

    def get_baseline_table(self) -> BaselineTable:
        return self.baseline.get_baseline_table()

    def models_available(self) -> ModelStatus:
        return self.runners.models_available(arbiter=self.arbiter)

    def deterministic_reason(self, step: dict, baseline: StepScore) -> str | None:
        if step["automation_policy"] == "manual_only":
            return "Шаг оставлен ручным по обязательной политике. Модели не вызывались."
        if (step["automation_policy"] == "allow" and baseline.recommended_technology == "none"
                and not baseline.signals and step["role"] in self._table.already_automated_roles
                and step["processing_min"] <= self._table.max_processing_min):
            return "Шаг уже автоматизирован, диагностические пороги не превышены. Модели не вызывались."
        return None

    def score_process(self, process: Process, cfg: ScoringConfig) -> list[StepScore]:
        results = self.baseline.score_process(process, cfg)
        if cfg.mode == "rules_only":
            return results

        eligible = []
        for index, (step, baseline) in enumerate(zip(process["steps"], results, strict=True)):
            reason = self.deterministic_reason(step, baseline)
            if reason is None:
                eligible.append(index)
                continue
            results[index] = baseline.model_copy(update={"fallback_reason": reason})
        if not eligible:
            return results

        if not self._inference_lock.acquire(blocking=False):
            reason = ("Модели заняты другим процессом. Для этого шага применены правила. "
                      "Модельный анализ можно запустить позже.")
            for index in eligible:
                results[index] = results[index].model_copy(update={"fallback_reason": reason})
            return results

        try:
            votes = self.runners.collect(process, cfg, step_ids=[results[i].step_id for i in eligible])
            for index in eligible:
                baseline = results[index]
                callbacks = DisputeCallbacks(
                    self.client, self.models, process, index, baseline,
                    fields=self.settings["evidence"]["allowed_fields"], retries=self.runners.retries,
                    reasoning_tokens=self.reasoning_tokens, coherence=self.runners.coherence,
                )
                results[index] = resolve_step(baseline, votes[baseline.step_id], callbacks=callbacks,
                                              settings=self.settings)
        finally:
            self._inference_lock.release()
        return results
