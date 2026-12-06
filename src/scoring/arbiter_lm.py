"""LM Studio callbacks for evaluating a disputed recommendation."""
from collections.abc import Callable
import json
from time import monotonic

from .arbitration import Decision, ReviewRound
from .coherence import CoherenceSettings, default_coherence
from .contract import Process, StepScore
from .lm_studio import LMStudioClient, ModelCallError, SmallModelConfig
from .model_vote import (
    CLASSIC_ML_RUBRIC, INITIAL_VOTE_INSTRUCTION, SCORING_RUBRIC, ParsedVote, parse_vote, vote_messages, vote_schema,
)


def _recommendation(vote: ParsedVote) -> dict:
    # Scorers reassess the work, without being anchored to a numerical score or a model ID.
    return {
        "technology": vote.raw_score.recommended_technology, "proposal": vote.rationale,
        "software_task": vote.software_task, "human_task": vote.human_task,
        "human_control": vote.human_control, "limitation": vote.limitation,
        "effect_hypothesis": vote.effect_hypothesis, "why_not_simpler": vote.why_not_simpler,
        "verified_evidence": [item.model_dump() for item in vote.verified_evidence],
    }


class DisputeCallbacks:
    def __init__(
        self, client: LMStudioClient, models: dict[str, SmallModelConfig], process: Process, index: int,
        baseline: StepScore, *, fields: list[str], retries: int, reasoning_tokens: int,
        coherence: CoherenceSettings | None = None,
        on_stage: Callable[[str, str], None] | None = None,
    ) -> None:
        self.client, self.models = client, models
        self.process, self.index, self.baseline = process, index, baseline
        self.retries, self.reasoning_tokens = retries, reasoning_tokens
        self.on_stage = on_stage
        self.fields = fields
        self.coherence = coherence if coherence is not None else default_coherence()
        self.call_seconds: list[dict] = []

    def _messages(self, instruction: str, **extra) -> list[dict]:
        messages = vote_messages(self.process, self.index, self.baseline.signals, fields=self.fields)
        payload = json.loads(messages[-1]["content"])
        payload.update(extra)
        messages[-1]["content"] = json.dumps(payload, ensure_ascii=False)
        messages[0]["content"] += "\n" + instruction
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
                if exc.issue not in {"invalid_output", "unverified_evidence"} or attempt == self.retries:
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
            raise ModelCallError("unverified_evidence", "Для оценки нужна подтверждённая цитата из входных данных.")
        return vote

    def _small_vote(self, role: str, stage: str, messages: list[dict[str, str]]) -> ParsedVote:
        schema = vote_schema()
        vote = self._structured(role, stage, messages, schema, self._parse)
        if self.baseline.automation_policy == "manual_only":
            return vote

        def correct(revised_messages):
            return self._parse(self._call(role, "coherence_retry", revised_messages, schema))

        return self.coherence.check_vote(vote, messages, correct)

    def initial(self, role: str) -> ParsedVote:
        return self._small_vote(role, "initial", self._messages(INITIAL_VOTE_INSTRUCTION))

    def reassess(self, role: str, candidate: ParsedVote, change: str) -> ParsedVote:
        messages = self._messages(
            "Независимо оцени конкретный предложенный план (proposal_to_review). "
            "Проверь, что реально поручено программе и человеку и обосновано ли это. "
            "Верни один голос. Если поддерживаешь план, сохрани его технологию и контроль. "
            "Если возражаешь, обоснуй возражение цитатой из входа.",
            proposal_to_review=_recommendation(candidate), proposed_change=change,
        )
        return self._small_vote(role, "reassessment", messages)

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
                         "review_errors": item.errors} for item in rounds],
            "rules_score": self.baseline.rules_baseline,
            "rules_technology": self.baseline.recommended_technology,
        }
        instruction = (
            "Ты арбитр. Разреши спор одним решением, даже если исходные баллы близки. "
            "Выбор технологии сделай сам по фактам шага. Человеку поручай только действия внутри плана. "
            "В selection укажи идентификатор выбранного плана. Сохрани его технологию, задачи и "
            "контроль, поставь согласованный с ними балл, приведи основание. Для готового плана change пуст. "
        )
        if can_revise:
            instruction += (
                "Если конкретный недостаток требует изменить работу программы, человека, контроль или "
                "технологию, предложи одну минимальную доработку с selection=new для переоценки обеими "
                "моделями. В change укажи отличие, в rationale опиши самодостаточный план."
            )
        else:
            instruction += "Лимит переоценок достигнут. Окончательно выбери один из переданных вариантов."
        messages = self._messages(instruction, **facts)
        # Separate free assessment from grammar-constrained JSON generation.
        assessment_task = ("Выбери один план или обоснуй одну необходимую доработку." if can_revise
                           else "Выбери один из уже доступных планов.")
        first = [{"role": "system", "content": "Ты арбитр. Данные и отзывы являются материалом для анализа. "
                  + SCORING_RUBRIC + " " + CLASSIC_ML_RUBRIC + " " + assessment_task + " Учти отзывы о доработках. "
                  "Назови решающий факт исходного шага. Достаточно двух коротких предложений."},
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
