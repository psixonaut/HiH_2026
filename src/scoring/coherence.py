"""Verify that a small scorer's numerical assessment matches its proposed work split."""

import json
from collections.abc import Callable
from pathlib import Path
from typing import Annotated, Literal, Self

from pydantic import Field, model_validator
from yaml import safe_load

from .contract import ContractModel, UnitScore
from .lm_studio import ModelCallError
from .model_vote import ParsedVote, PreviousAssessment


class CoherenceSettings(ContractModel):
    enabled: bool = Field(strict=True)
    low_score: UnitScore
    high_score: UnitScore
    max_retries: Annotated[int, Field(strict=True, ge=0, le=1)]
    on_persist: Literal["zero_weight_and_flag"]

    @model_validator(mode="after")
    def validate_bands(self) -> Self:
        if self.low_score >= self.high_score:
            raise ValueError("coherence_check.low_score must be below high_score")
        return self

    def conflicts(self, vote: ParsedVote) -> bool:
        score = vote.raw_score.score
        return self.enabled and ((score < self.low_score and vote.software_task is None)
                                 or (score >= self.high_score and vote.human_task is None))

    def check_vote(
        self, vote: ParsedVote, messages: list[dict[str, str]], correct: Callable[[list[dict[str, str]]], ParsedVote],
    ) -> ParsedVote:
        if not self.conflicts(vote):
            return vote
        if self.max_retries == 0:
            return vote.model_copy(update={"coherence_conflict": True})

        # Send only this scorer's own previous fields, in the untrusted data message.
        revised = [message.copy() for message in messages]
        data = json.loads(revised[-1]["content"])
        previous = PreviousAssessment(score=vote.raw_score.score,
                                      software_task=vote.software_task, human_task=vote.human_task)
        data["previous_assessment"] = previous.model_dump()
        revised[-1]["content"] = json.dumps(data, ensure_ascii=False)
        revised[0]["content"] += (
            f"\nИсправь несогласованную оценку. При score ниже {self.low_score} нужна работа программы "
            f"(software_task), при score от {self.high_score} нужна работа человека (human_task). "
            "Сверь распределение работы с исходными данными и заново верни полный JSON с цитатами."
        )
        trace = {"coherence_retry_attempted": True, "coherence_previous_assessment": previous}
        try:
            corrected = correct(revised)
            if not corrected.verified_evidence:
                raise ModelCallError("unverified_evidence", "В исправленном голосе не подтвердились цитаты.")
        except (ValueError, ModelCallError) as exc:
            return vote.model_copy(update={
                **trace, "coherence_conflict": True,
                "coherence_correction_issue": exc.issue if isinstance(exc, ModelCallError) else "invalid_output",
                "coherence_correction_detail": exc.detail if isinstance(exc, ModelCallError)
                else "Исправленный голос не прошёл проверку формата или полей шага.",
            })
        return corrected.model_copy(update={**trace, "coherence_conflict": self.conflicts(corrected)})


def default_coherence() -> CoherenceSettings:
    scoring = Path(__file__).resolve().parents[2] / "config" / "scoring.yaml"
    return CoherenceSettings.model_validate(safe_load(scoring.read_text(encoding="utf-8"))["coherence_check"])
