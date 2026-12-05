"""Offline test double for the workbench. Its model votes and baseline table are synthetic."""

from pathlib import Path
from typing import Literal, get_args

from .contract import (
    BaselineTable, Evidence, ModelStatus, Process, RawScore, RoleStatus,
    ScoringConfig, StepScore, Technology,
)
from .evidence import verify_evidence


MockScenario = Literal["consensus", "arbiter", "review", "unavailable"]
_FIXTURE = Path(__file__).resolve().parents[2] / "eval" / "fixtures" / "mock_baseline.json"
_SIGNAL_FIELDS = {
    "processing_min": "processing_min", "heavy_active": "processing_min",
    "waiting_min": "waiting_min", "long_wait": "waiting_min",
    "error_rate": "error_rate", "high_error_rate": "error_rate",
}


class MockScoringService:
    """Choose one repeatable UI scenario. The 'other' fixture row covers unlisted action types."""

    def __init__(
        self, scenario: MockScenario = "consensus", *, baseline_table: BaselineTable | None = None
    ) -> None:
        if scenario not in get_args(MockScenario):
            raise ValueError(f"Unknown mock scenario: {scenario!r}")
        self._scenario = scenario
        self._baseline = (
            BaselineTable.model_validate_json(_FIXTURE.read_bytes())
            if baseline_table is None else baseline_table.model_copy(deep=True)
        )
        if "other" not in self._baseline.by_action_type:
            raise ValueError("The mock baseline needs an 'other' row for unseen action types")

    def get_baseline_table(self) -> BaselineTable:
        return self._baseline.model_copy(deep=True)

    def models_available(self) -> ModelStatus:
        def role() -> RoleStatus:
            return RoleStatus(
                state="unavailable" if self._scenario == "unavailable" else "available",
                detail="Тестовый режим. Состояние роли задано сценарием проверки интерфейса.",
            )

        return ModelStatus(scorer_1=role(), scorer_2=role(), arbiter=role())

    def score_process(self, process: Process, cfg: ScoringConfig) -> list[StepScore]:
        return [
            self._score_step(process, index, cfg) for index in range(len(process["steps"]))
        ]

    def _score_step(self, process: Process, index: int, cfg: ScoringConfig) -> StepScore:
        step = process["steps"][index]
        signals = cfg.signals_by_step.get(step["step_id"], [])
        table = self._baseline.by_action_type
        entry = table.get(step["action_type"], table["other"])
        policy = step["automation_policy"]
        technology = entry.recommended_technology if signals else "none"
        if policy == "manual_only":
            technology = "manual"
        keep = technology in {"none", "manual"}
        proposed = _step_evidence(index, step, signals, technology)
        evidence = verify_evidence(process, step["step_id"], proposed)
        control = None
        if policy == "human_review" and not keep:
            control = f"Исполнитель «{step['role']}» сверяет результат с источником и утверждает его."

        return StepScore(
            step_id=step["step_id"], automation_policy=policy,
            rules_baseline=entry.score, recommended_technology=technology,
            signals=signals, verified_evidence=evidence.verified_evidence, human_control=control,
            finding=(
                f"У шага «{step['name']}» есть показатели, которые требуют проверки."
                if signals else f"Для шага «{step['name']}» диагностика не отметила отклонений."
            ),
            rationale=(
                "Тестовый пример. Предлагается сохранить текущий способ выполнения."
                if keep else "Тестовый пример. Технология выбрана по типу операции из таблицы макета."
            ),
            limitation="Применимость предложения нужно проверить на практике.",
            effect_hypothesis=(
                "В этом примере время шага сохраняется." if keep else
                "Время ручной работы может сократиться после проверки и принятия предложения."
            ),
            **self._resolution(entry.score, technology, cfg.mode == "rules_only", evidence.evidence_quality),
        )

    def _resolution(self, baseline: float, technology: Technology, rules_only: bool, quality: float) -> dict:
        if rules_only or self._scenario == "unavailable":
            issues = {} if rules_only else dict.fromkeys(("scorer_1", "scorer_2", "arbiter"), "unavailable")
            return {
                "source": "rules_fallback", "resolved_by": "rules_fallback", "score": baseline,
                "fallback_reason": (
                    "Тестовый режим. Выбран расчёт по правилам." if rules_only else
                    "Тестовый режим. Имитируется недоступность сервера моделей."
                ),
                "model_issues": issues,
            }

        def vote(score: float) -> RawScore:
            return RawScore(score=score, confidence=1.0, evidence_quality=quality, recommended_technology=technology)

        if self._scenario == "consensus":
            return {
                "source": "models", "resolved_by": "consensus", "score": baseline,
                "raw_scores": {"scorer_1": vote(baseline), "scorer_2": vote(baseline)},
            }
        review = self._scenario == "review"
        return {
            "source": "models", "resolved_by": "arbiter", "score": baseline,
            "raw_scores": {"scorer_1": vote(0.0), "scorer_2": vote(1.0), "arbiter": vote(baseline)},
            "needs_human_review": review,
            "review_reason": "Тестовый пример. Требуется экспертная проверка рекомендации." if review else None,
        }


def _step_evidence(index: int, step: dict, signals: list[str], technology: Technology) -> list[Evidence]:
    fields = ["action_type", "automation_policy"]
    for signal in signals:
        field = _SIGNAL_FIELDS.get(signal)
        if field is not None and field in step and field not in fields:
            fields.append(field)
    if technology == "manual":
        supports = "human-needed"
    elif technology == "none":
        supports = "keep-current"
    else:
        supports = "AI-suitable"
    citations = []
    for field in fields:
        reason = "human-needed" if field == "automation_policy" and step[field] == "human_review" else supports
        citations.append(Evidence(field=f"steps[{index}].{field}", quote=str(step[field]), supports=reason))
    return citations
