"""Reconcile independent, verified votes for one step before application policy."""

from decimal import Decimal

from pydantic import Field

from .arbiter_lm import DisputeCallbacks
from .arbitration import ArbitrationResult, run_arbitration
from .contract import ContractModel, Evidence, ModelRole, StepScore, Technology, Text
from .lm_studio import SmallRole
from .model_vote import ParsedVote
from .small_runners import Attempt


class ScorerOption(ContractModel):
    scorer: ModelRole
    technology: Technology
    reason: Text
    verified_evidence: list[Evidence]
    human_control: Text | None
    why_not_simpler: Text | None
    software_task: Text | None
    human_task: Text | None
    coherence_conflict: bool


class ResolvedStep(StepScore):
    """Keep the original votes, selected plan and judge's evidence inspectable."""

    initial_attempts: dict[SmallRole, Attempt]
    arbitration: ArbitrationResult | None = None
    selected_id: str | None = None
    software_task: Text | None = None
    human_task: Text | None = None
    coherence_conflict: bool = False
    coherence_conflict_roles: list[SmallRole] = Field(default_factory=list)
    effective_weights: dict[SmallRole, float] = Field(default_factory=dict)
    technology_user_choice: bool = False
    control_user_choice: bool = False
    needs_user_decision: bool = False
    technology_options: list[ScorerOption] = Field(default_factory=list)
    suggested_ai_tool: dict[str, Text] | None = None
    why_not_simpler: Text | None = None


def _weight(vote: ParsedVote) -> Decimal:
    if vote.coherence_conflict:
        return Decimal(0)
    return Decimal(str(vote.raw_score.confidence)) * Decimal(str(vote.raw_score.evidence_quality))


def _consensus(votes: dict[SmallRole, ParsedVote], settings: dict) -> float | None:
    if len(votes) != 2:
        return None
    first, second = votes.values()
    scores = [Decimal(str(v.raw_score.score)) for v in (first, second)]
    weights = [_weight(v) for v in (first, second)]
    if (min(weights) <= 0 or min(weights) < Decimal(str(settings["consensus"]["min_weight"]))
            or abs(scores[0] - scores[1]) >= Decimal(str(settings["disagreement_threshold"]))):
        return None
    return float(sum(s * w for s, w in zip(scores, weights)) / sum(weights))


def _option(role: ModelRole, vote: ParsedVote) -> ScorerOption:
    return ScorerOption(scorer=role, technology=vote.raw_score.recommended_technology,
                        reason=vote.rationale, verified_evidence=vote.verified_evidence,
                        human_control=vote.human_control, why_not_simpler=vote.why_not_simpler,
                        software_task=vote.software_task, human_task=vote.human_task,
                        coherence_conflict=vote.coherence_conflict)


def _proposal(vote: ParsedVote) -> dict:
    return {
        "recommended_technology": vote.raw_score.recommended_technology,
        "rationale": vote.rationale, "limitation": vote.limitation,
        "software_task": vote.software_task, "human_task": vote.human_task,
        "effect_hypothesis": vote.effect_hypothesis, "human_control": vote.human_control,
        "verified_evidence": vote.verified_evidence, "why_not_simpler": vote.why_not_simpler,
        "suggested_ai_tool": vote.suggested_ai_tool.model_dump() if vote.suggested_ai_tool else None,
    }


def _review_reason(result: ArbitrationResult, votes: dict[SmallRole, ParsedVote],
                   baseline: StepScore, threshold: float) -> str | None:
    if result.vote is None:
        return "Арбитр не выдал подтверждённое решение. " + (result.error or "")
    if result.needs_human_review:
        return "Не все оценщики завершили независимую проверку предложенного изменения."
    if len(votes) != 2:
        return "Только один исходный голос подтвердился, решение арбитра требует проверки."
    score = Decimal(str(result.vote.raw_score.score))
    references = [baseline.rules_baseline, *(v.raw_score.score for v in votes.values())]
    if all(abs(score - Decimal(str(s))) >= Decimal(str(threshold)) for s in references):
        return "Оценка арбитра существенно расходится и с обеими оценками моделей, и с правилами."
    return None


def resolve_step(
    baseline: StepScore, attempts: dict[SmallRole, Attempt], *, callbacks: DisputeCallbacks, settings: dict,
) -> ResolvedStep:
    """Resolve the numerical score, preserving independent technology choices and failure provenance."""
    values = baseline.model_dump()
    issues = {role: row.issue for role, row in attempts.items() if row.issue}
    votes = {}
    conflicts = set()
    raw_scores = {}
    for role, attempt in attempts.items():
        vote = attempt.vote
        if vote is None:
            continue
        if vote.step_id != baseline.step_id:
            issues[role] = "invalid_output"
            continue
        raw_scores[role] = vote.raw_score
        if vote.coherence_conflict:
            conflicts.add(role)
        if not vote.verified_evidence or vote.raw_score.evidence_quality <= 0:
            issues[role] = "unverified_evidence"
        if role not in issues:
            votes[role] = vote
        # A failed correction gives this score zero weight but preserves the evidenced plan for arbitration.
        if vote.coherence_correction_issue and role not in issues:
            issues[role] = vote.coherence_correction_issue

    technology_mismatch = len({v.raw_score.recommended_technology for v in votes.values()}) > 1
    control_mismatch = len({bool(v.human_control) for v in votes.values()}) > 1
    needs_choice = baseline.automation_policy != "manual_only" and (technology_mismatch or control_mismatch)
    options = [_option(role, v) for role, v in votes.items()] if needs_choice else []
    score = _consensus(votes, settings)
    arbitration = None
    selected_id = None
    review_reason = None
    if score is not None:
        selected_id = max(votes, key=lambda role: _weight(votes[role]))
        values.update(source="models", resolved_by="consensus", score=score, fallback_reason=None)
        if not technology_mismatch:
            values.update(_proposal(votes[selected_id]))
    elif votes:
        arbitration = run_arbitration(votes, decide=callbacks.decide, reassess=callbacks.reassess,
                                      max_rounds=settings["arbitration"]["max_revision_rounds"])
        for review_round in arbitration.rounds:
            conflicts.update(role for role, review in review_round.reviews.items() if review.coherence_conflict)
        issues.update(arbitration.model_issues)
        review_reason = _review_reason(arbitration, votes, baseline, settings["consensus"]["escalate_threshold"])
        if arbitration.vote is None:
            values["fallback_reason"] = review_reason
        else:
            selected_id = arbitration.selected_id
            chosen = arbitration.vote
            raw_scores["arbiter"] = chosen.raw_score
            values.update(source="models", resolved_by="arbiter", score=chosen.raw_score.score,
                          fallback_reason=None, **_proposal(chosen))
            # The selected plan may cite different facts from the judge's scoring rationale.
            # Display both sets, while preserving their individual origins in the arbitration record.
            evidence = list(arbitration.selected_proposal.verified_evidence)
            evidence.extend(item for item in chosen.verified_evidence if item not in evidence)
            values["verified_evidence"] = evidence
            if needs_choice:
                options.append(_option("arbiter", chosen).model_copy(update={"verified_evidence": evidence}))
    else:
        review_reason = "У оценщиков нет подтверждённых голосов. Для шага применены локальные правила."
        values["fallback_reason"] = review_reason

    if ((needs_choice or baseline.automation_policy == "human_review") and not values["human_control"]):
        values["human_control"] = next((v.human_control for v in votes.values() if v.human_control),
                                       baseline.human_control)
    return ResolvedStep.model_validate({
        **values, "raw_scores": raw_scores, "model_issues": issues, "initial_attempts": attempts,
        "arbitration": arbitration, "selected_id": selected_id,
        "coherence_conflict": bool(conflicts), "coherence_conflict_roles": sorted(conflicts),
        "effective_weights": {role: float(_weight(votes[role])) if role in votes else 0.0 for role in attempts},
        "technology_user_choice": needs_choice and technology_mismatch,
        "control_user_choice": needs_choice and control_mismatch,
        "needs_user_decision": needs_choice, "technology_options": options,
        "needs_human_review": review_reason is not None, "review_reason": review_reason,
    })
