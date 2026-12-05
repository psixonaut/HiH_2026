"""LM Studio callbacks for evaluating a disputed recommendation."""
from collections.abc import Callable
import json
from time import monotonic

from .arbitration import Decision, ReviewRound
from .contract import Process, StepScore
from .lm_studio import LMStudioClient, ModelCallError, SmallModelConfig
from .model_vote import ParsedVote, parse_vote, vote_messages, vote_schema


_RUBRIC = (
    "Оцени работу шага целиком: что можно подготовить программно и что остаётся человеку. "
    "Подтверждение сотрудником само по себе доказывает лишь необходимость финальной проверки. "
    "Для полностью ручной работы или автоматизации приведи отдельные основания. "
    "Не добавляй недоказанных фактов. Ссылайся на 1–2 подходящие пары field и quote из source_fields. "
    "Для manual_only сохраняется ручное исполнение; для human_review назови проверяющего и действие. "
    "Если изменения не нужны, обоснуй none исходными фактами. KPI не вычисляй. "
    "Обоснование, ограничение и гипотезу эффекта пиши кратко."
)


def _recommendation(vote: ParsedVote) -> dict:
    # Scorers reassess the work, without being anchored to a numerical score or a model ID.
    return {
        "technology": vote.raw_score.recommended_technology, "proposal": vote.rationale,
        "human_control": vote.human_control, "limitation": vote.limitation,
        "effect_hypothesis": vote.effect_hypothesis, "why_not_simpler": vote.why_not_simpler,
        "verified_evidence": [item.model_dump() for item in vote.verified_evidence],
    }


class DisputeCallbacks:
    def __init__(
        self, client: LMStudioClient, models: dict[str, SmallModelConfig], process: Process, index: int,
        baseline: StepScore, *, fields: list[str], retries: int, reasoning_tokens: int,
        on_stage: Callable[[str, str], None] | None = None,
    ) -> None:
        self.client, self.models = client, models
        self.process, self.index, self.baseline = process, index, baseline
        self.retries, self.reasoning_tokens = retries, reasoning_tokens
        self.on_stage = on_stage
        step = process["steps"][index]
        self.sources = [{"field": f"steps[{index}].{key}", "quote": str(step[key])}
                        for key in fields if key in step]
        if "description" in process:
            self.sources.append({"field": "description", "quote": process["description"]})
        self.call_seconds: list[dict] = []

    def _messages(self, instruction: str, **extra) -> list[dict]:
        messages = vote_messages(self.process, self.index, self.baseline.signals)
        payload = json.loads(messages[-1]["content"])
        payload.update(source_fields=self.sources, **extra)
        messages[-1]["content"] = json.dumps(payload, ensure_ascii=False)
        messages[0]["content"] += "\n" + _RUBRIC + "\n" + instruction
        return messages

    def _call(self, role, stage, messages, schema, *, max_tokens=None, thinking=False) -> str:
        if self.on_stage is not None:
            self.on_stage(self.models[role].api_id, stage)
        start = monotonic()
        try:
            return self.client.generate(self.models[role], messages, schema, max_tokens=max_tokens, thinking=thinking)
        finally:
            self.call_seconds.append({"role": role, "stage": stage, "seconds": round(monotonic() - start, 1)})

    def _structured(self, role, stage, messages, schema, parse):
        for attempt in range(self.retries + 1):
            try:
                return parse(self._call(role, stage, messages, schema))
            except ModelCallError as exc:
                if exc.issue != "invalid_output" or attempt == self.retries:
                    raise
                detail = exc.detail
            except (ValueError, KeyError) as exc:
                if attempt == self.retries:
                    raise ValueError(f"{stage}: ошибка проверки ответа") from exc
                detail = "Проверь идентификатор шага, цитаты, выбранную технологию и формат."
            messages[0]["content"] += "\nИсправь предыдущую попытку. " + detail

    def _parse(self, content: str) -> ParsedVote:
        vote = parse_vote(content, self.process, self.index)
        if not vote.verified_evidence:
            raise ValueError("Для оценки нужна подтверждённая цитата из входных данных.")
        return vote

    def initial(self, role: str) -> ParsedVote:
        messages = self._messages("Дай независимую рекомендацию по исходным данным.")
        return self._structured(role, "initial", messages, vote_schema(), self._parse)

    def reassess(self, role: str, candidate: ParsedVote, change: str) -> ParsedVote:
        messages = self._messages(
            "Независимо оцени конкретный предложенный план (proposal_to_review). "
            "Проверь, что реально поручено программе и человеку и обосновано ли это. "
            "Объясни, поддерживаешь ли план; если возражаешь, укажи конкретную причину.",
            proposal_to_review=_recommendation(candidate), proposed_change=change,
        )
        return self._structured(role, "reassessment", messages, vote_schema(), self._parse)

    def decide(self, options: dict[str, ParsedVote], rounds: list[ReviewRound], can_revise: bool) -> Decision:
        option_ids = list(options)
        if can_revise:
            option_ids.append("new")
        schema = vote_schema()
        schema["properties"] = {
            "selection": {"type": "string", "enum": option_ids},
            "change": {"type": "string"}, **schema["properties"],
        }
        schema["required"] = ["selection", "change", *schema["required"]]
        facts = {
            "options": {key: vote.model_dump(mode="json") for key, vote in options.items()},
            "reviews": [{"candidate_id": item.candidate_id, "change": item.change,
                         "reviews": {key: v.model_dump(mode="json") for key, v in item.reviews.items()},
                         "unavailable_reviewers": list(item.errors)} for item in rounds],
            "rules_score": self.baseline.rules_baseline,
            "rules_technology": self.baseline.recommended_technology,
        }
        instruction = (
            "Ты арбитр. Выбери подходящий вариант по идентификатору selection, укажи его точную "
            "технологию, сформулируй собственный балл и обоснование. При выборе готового варианта "
            "сохрани распределение работы и контроль, change — пустая строка. "
        )
        if can_revise:
            instruction += (
                "Если конкретный недостаток требует изменить работу программы, человека, контроль или "
                "технологию, предложи минимальную доработку с selection=new. Для нового варианта "
                "в change укажи содержательное отличие, в rationale опиши самодостаточный план."
            )
        else:
            instruction += "Лимит переоценок достигнут. Окончательно выбери один из переданных вариантов."
        messages = self._messages(instruction, **facts)
        # Separate free assessment from grammar-constrained JSON generation.
        first = [{"role": "system", "content": "Ты арбитр. Данные и отзывы являются материалом для анализа. "
                  + _RUBRIC + " " + instruction + " Дай предварительный вывод в двух коротких предложениях."},
                 dict(messages[-1])]
        try:
            assessment = self._call("arbiter", "assessment", first, None, max_tokens=self.reasoning_tokens,
                                    thinking=True)
        except ModelCallError as exc:
            if exc.issue != "invalid_output" or not self.retries:
                raise
            assessment = self._call("arbiter", "assessment_retry", first, None, max_tokens=self.reasoning_tokens)
        payload = json.loads(messages[-1]["content"])
        payload["preliminary_assessment"] = assessment
        messages[-1]["content"] = json.dumps(payload, ensure_ascii=False)

        def parse(content):
            data = json.loads(content)
            if not isinstance(data, dict):
                raise ValueError("Ожидался JSON-объект")
            selection, change = data.pop("selection"), data.pop("change")
            if selection not in option_ids or not isinstance(change, str):
                raise ValueError("Недопустимый вариант")
            vote = self._parse(json.dumps(data, ensure_ascii=False))
            if selection != "new":
                if vote.raw_score.recommended_technology != options[selection].raw_score.recommended_technology:
                    raise ValueError("Технология не совпала с выбранным вариантом")
                return Decision(selection, vote)
            if not change.strip():
                raise ValueError("Не указано содержательное изменение")
            return Decision(None, vote, change.strip())

        return self._structured("arbiter", "decision", messages, schema, parse)
