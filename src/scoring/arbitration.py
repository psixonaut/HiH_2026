"""Bound the independent re-evaluation of new proposals for a disputed step.

The adapter supplies votes parsed against the same As-Is and handles transport
and JSON retries. This module owns only proposal selection and the round limit.
"""

from collections.abc import Callable
from copy import deepcopy
from dataclasses import dataclass, field

import httpx

from .contract import ModelIssue, ModelRole
from .lm_studio import ModelCallError, SmallRole
from .model_vote import ParsedVote


@dataclass(frozen=True)
class Decision:
    selection: str | None
    vote: ParsedVote
    # For a new solution: the concrete change in technology, work or responsibility.
    change: str | None = None


@dataclass
class ReviewRound:
    candidate_id: str
    change: str
    candidate: ParsedVote
    reviews: dict[SmallRole, ParsedVote] = field(default_factory=dict)
    errors: dict[SmallRole, str] = field(default_factory=dict)
    issues: dict[SmallRole, ModelIssue] = field(default_factory=dict)


@dataclass
class ArbitrationResult:
    vote: ParsedVote | None
    selected_id: str | None
    rounds: list[ReviewRound]
    error: str | None = None
    needs_human_review: bool = False
    selected_proposal: ParsedVote | None = None
    selected_change: str | None = None
    arbiter_assessment: ParsedVote | None = None
    model_issues: dict[ModelRole, ModelIssue] = field(default_factory=dict)


Decide = Callable[[dict[str, ParsedVote], list[ReviewRound], bool], Decision]
Reassess = Callable[[SmallRole, ParsedVote, str], ParsedVote]
_ROLES: tuple[SmallRole, ...] = ("scorer_1", "scorer_2")
_CALL_ERRORS = (ModelCallError, ValueError, httpx.HTTPError, OSError, RuntimeError)


def _issue(exc: Exception) -> ModelIssue:
    if isinstance(exc, ModelCallError):
        return exc.issue
    if isinstance(exc, (TimeoutError, httpx.TimeoutException)):
        return "timeout"
    if isinstance(exc, (OSError, httpx.RequestError)):
        return "unavailable"
    return "invalid_output"


def _has_evidence(vote: ParsedVote) -> bool:
    return bool(vote.verified_evidence) and vote.raw_score.evidence_quality > 0


def _require_evidence(vote: ParsedVote, step_id: str) -> None:
    if vote.step_id != step_id:
        raise ValueError("Модель ответила для другого шага.")
    if not _has_evidence(vote):
        raise ModelCallError("unverified_evidence", "У ответа нет подтверждённых цитат.")


def _adopt(decision: Decision, selected: ParsedVote, change: str | None) -> ParsedVote:
    if decision.vote.raw_score.recommended_technology != selected.raw_score.recommended_technology:
        raise ValueError("Технология в оценке арбитра расходится с выбранным предложением.")
    # The free-form final justification may describe a different plan. Keep it
    # separately and display exactly the work, controls and risks that were selected.
    rationale = selected.rationale
    if change and change not in rationale:
        rationale = f"{rationale} Доработка: {change}"
    # The score, its evidence and correction history belong to the judge. Keep the chosen plan intact.
    return decision.vote.model_copy(update={
        "rationale": rationale,
        "software_task": selected.software_task, "human_task": selected.human_task,
        "human_control": selected.human_control, "limitation": selected.limitation,
        "effect_hypothesis": selected.effect_hypothesis, "why_not_simpler": selected.why_not_simpler,
        "suggested_ai_tool": selected.suggested_ai_tool,
    }, deep=True)


def _normalize(text: str | None) -> str:
    return " ".join((text or "").casefold().split())


def _same_plan(left: ParsedVote, right: ParsedVote) -> bool:
    return (left.raw_score.recommended_technology == right.raw_score.recommended_technology
            and _normalize(left.human_control) == _normalize(right.human_control)
            and _normalize(left.software_task) == _normalize(right.software_task)
            and _normalize(left.human_task) == _normalize(right.human_task))


def run_arbitration(
    initial: dict[str, ParsedVote], *, decide: Decide, reassess: Reassess, max_rounds: int = 3,
) -> ArbitrationResult:
    """Resolve a routed dispute. No vote in the result asks the caller for rules fallback."""
    if type(max_rounds) is not int or not 0 <= max_rounds <= 3:
        raise ValueError("Число раундов переоценки должно быть целым от 0 до 3.")
    if not initial or not set(initial).issubset(_ROLES):
        raise ValueError("Ожидались исходные голоса оценщиков.")
    step_id = next(iter(initial.values())).step_id
    if any(v.step_id != step_id for v in initial.values()):
        raise ValueError("Все исходные голоса должны относиться к одному шагу.")

    options = {role: vote.model_copy(deep=True) for role, vote in initial.items() if _has_evidence(vote)}
    issues: dict[ModelRole, ModelIssue] = {role: "unverified_evidence" for role in initial if role not in options}
    if not options:
        return ArbitrationResult(None, None, [], error="У исходных предложений нет подтверждённых цитат.",
                                 needs_human_review=True, model_issues=issues)
    rounds: list[ReviewRound] = []
    failed_reviews = False
    while True:
        can_revise = len(rounds) < max_rounds and not failed_reviews
        try:
            decision = decide(deepcopy(options), deepcopy(rounds), can_revise)
            _require_evidence(decision.vote, step_id)
            selected_id = decision.selection
            change = _normalize(decision.change)
            if selected_id is None:
                # The adapter requests an explicit work/technology/control change.
                # A rescore or an exact repeat can adopt an existing solution directly.
                for key, option in options.items():
                    if not _same_plan(decision.vote, option):
                        continue
                    if not change or change == _normalize(option.rationale):
                        selected_id = key
                        break
                for previous in rounds:
                    if change == _normalize(previous.change) and _same_plan(decision.vote, previous.candidate):
                        selected_id = previous.candidate_id
                        break
            if selected_id is not None:
                if selected_id not in options:
                    raise ValueError("Арбитр выбрал неизвестное или не полностью переоценённое предложение.")
                selected = options[selected_id]
                selected_change = next((r.change for r in rounds if r.candidate_id == selected_id), None)
                final_vote = _adopt(decision, selected, selected_change)
                return ArbitrationResult(
                    final_vote, selected_id, rounds, needs_human_review=failed_reviews,
                    selected_proposal=selected, selected_change=selected_change, arbiter_assessment=decision.vote,
                    model_issues=issues,
                )
            if not can_revise or not change:
                raise ValueError("Арбитр должен выбрать существующее проверенное предложение.")
        except _CALL_ERRORS as exc:
            issues["arbiter"] = _issue(exc)
            return ArbitrationResult(None, None, rounds, error=str(exc), needs_human_review=True,
                                     model_issues=issues)

        candidate_id = f"revision_{len(rounds) + 1}"
        candidate = decision.vote.model_copy(deep=True)
        record = ReviewRound(candidate_id, decision.change.strip(), candidate)
        for role in _ROLES:
            try:
                review = reassess(role, candidate.model_copy(deep=True), record.change)
                _require_evidence(review, step_id)
                record.reviews[role] = review
                if review.coherence_conflict:
                    record.errors[role] = (review.coherence_correction_detail or
                                           "После уточнения оценка не согласована с распределением работы.")
                    if review.coherence_correction_issue:
                        record.issues[role] = review.coherence_correction_issue
            except _CALL_ERRORS as exc:
                record.errors[role] = str(exc)
                record.issues[role] = _issue(exc)
        issues.update(record.issues)
        rounds.append(record)
        failed_reviews = bool(record.errors)
        if not failed_reviews:
            options[candidate_id] = candidate
