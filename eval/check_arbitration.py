"""Run one step through live LM Studio scorers and bounded dispute resolution."""
import argparse
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import sys

from yaml import safe_load

from src.analysis.classic_ml import assess_classic_ml
from src.analysis.diagnostics import diagnose_process
from src.analysis.verdicts import assess_verdict
from src.constraints.scoring import apply_scoring_policy
from src.scoring.arbitration import run_arbitration
from src.scoring.arbiter_lm import DisputeCallbacks
from src.scoring.contract import ScoringConfig, StepScore
from src.scoring.evidence import verify_evidence
from src.scoring.lm_studio import LMStudioClient, ModelCallError, SmallModelConfig, load_small_models
from src.scoring.model_vote import ParsedVote, parse_vote
from src.scoring.rules_baseline import RulesBaselineService
from src.to_be.comparison import ProcessSnapshot


_CONFIG = Path(__file__).resolve().parents[1] / "config"
_ROLES = ("scorer_1", "scorer_2")


def _digest(process):
    canonical = json.dumps(process, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode()).hexdigest()


def _replay(path, process, step, models):
    data = json.loads(path.read_text(encoding="utf-8"))
    if data["process_sha256"] != _digest(process) or data["step_id"] != step["step_id"]:
        raise ValueError("Сохранённые голоса относятся к другому процессу или шагу.")
    if set(data["votes"]) != set(_ROLES):
        raise ValueError("Для повтора нужны два исходных голоса.")
    results = {}
    for role, record in data["votes"].items():
        vote = ParsedVote.model_validate(record["vote"], strict=True)
        if record["model_id"] != models[role].api_id or vote.step_id != step["step_id"]:
            raise ValueError("Модель или шаг в сохранённом голосе не совпадает с запросом.")
        total = record["citation_count"]
        evidence = verify_evidence(process, vote.step_id, vote.verified_evidence)
        if (type(total) is not int or total < len(vote.verified_evidence) or total < 1
                or len(evidence.verified_evidence) != len(vote.verified_evidence)
                or len(evidence.verified_evidence) / total != vote.raw_score.evidence_quality
                or not evidence.verified_evidence):
            raise ValueError("Исходные цитаты или их сохранённая доля не подтвердились.")
        # Feed the archived proposal through the same step-policy/catalog checks as fresh votes.
        wire = vote.model_dump(exclude={"raw_score", "verified_evidence"})
        wire.update(vote.raw_score.model_dump(exclude={"evidence_quality"}))
        wire["evidence"] = [citation.model_dump() for citation in vote.verified_evidence]
        parsed = parse_vote(json.dumps(wire, ensure_ascii=False), process, process["steps"].index(step))
        results[role] = parsed.model_copy(update={"raw_score": vote.raw_score})
    return results


def _weight(vote):
    return Decimal(str(vote.raw_score.confidence)) * Decimal(str(vote.raw_score.evidence_quality))


def _summary(vote):
    return {"score": vote.raw_score.score, "technology": vote.raw_score.recommended_technology,
            "rationale": vote.rationale, "human_control": vote.human_control,
            "evidence_quality": vote.raw_score.evidence_quality}


def _show_stage(model_id, stage):
    labels = {"initial": "первичный голос", "assessment": "разбор спора",
              "assessment_retry": "повтор краткого разбора", "decision": "структурированное решение",
              "reassessment": "переоценка нового предложения"}
    print(f"{model_id} — {labels.get(stage, stage)}", file=sys.stderr, flush=True)


def evaluate(args):
    process = ProcessSnapshot.capture(json.loads(args.process.read_text(encoding="utf-8"))).read()
    index = next((i for i, step in enumerate(process["steps"]) if step["step_id"] == args.step), None)
    if index is None:
        raise ValueError(f"В процессе нет шага {args.step!r}.")
    step = process["steps"][index]
    settings = safe_load((_CONFIG / "scoring.yaml").read_text(encoding="utf-8"))
    models = load_small_models(args.models)
    arb = safe_load(args.models.read_text(encoding="utf-8"))["arbiter"]
    if args.arbiter_id:
        arb["model_id"] = args.arbiter_id
    models["arbiter"] = SmallModelConfig.model_validate(arb)
    if len({model.api_id.casefold() for model in models.values()}) != 3:
        raise ValueError("У оценщиков и арбитра должны быть разные model_id.")
    cfg = ScoringConfig(signals_by_step=diagnose_process(process).signals_by_step)
    baseline = RulesBaselineService().score_process(process, cfg)[index]
    callbacks = DisputeCallbacks(LMStudioClient(timeout=240), models, process, index, baseline,
                                 fields=settings["evidence"]["allowed_fields"],
                                 retries=settings["retries_on_invalid_output"],
                                 reasoning_tokens=arb.get("reasoning_tokens_by_model_id", {}).get(
                                     models["arbiter"].api_id, arb["max_reasoning_tokens"]), on_stage=_show_stage)
    initial, errors = {}, {}
    if args.initial_votes:
        initial = _replay(args.initial_votes, process, step, models)
    else:
        for role in _ROLES:
            try:
                initial[role] = callbacks.initial(role)
            except (ModelCallError, ValueError) as exc:
                errors[role] = str(exc)
    if args.save_initial and len(initial) == 2:
        records = {role: {"model_id": models[role].api_id, "vote": vote.model_dump(mode="json"),
                          "citation_count": round(len(vote.verified_evidence) / vote.raw_score.evidence_quality)}
                   for role, vote in initial.items()}
        with args.save_initial.open("x", encoding="utf-8") as file:
            json.dump({"process_sha256": _digest(process), "step_id": args.step, "votes": records},
                      file, indent=2, ensure_ascii=False)

    scores = [Decimal(str(v.raw_score.score)) for v in initial.values()]
    weights = [_weight(v) for v in initial.values()]
    agree = (len(scores) == 2
             and abs(scores[0] - scores[1]) < Decimal(str(settings["disagreement_threshold"]))
             and min(weights) >= Decimal(str(settings["consensus"]["min_weight"])))
    technology_mismatch = (step["automation_policy"] != "manual_only" and
                           len({v.raw_score.recommended_technology for v in initial.values()}) > 1)
    control_mismatch = (step["automation_policy"] != "manual_only" and
                        len({bool(v.human_control) for v in initial.values()}) > 1)
    keep_control = technology_mismatch or control_mismatch or step["automation_policy"] == "human_review"
    rounds, selected, vote, error = [], None, None, None
    arbiter_assessment, selected_proposal, selected_change = None, None, None
    review_reason = None
    chosen_score = baseline.score
    resolved_by = "rules_fallback"
    if agree:
        # Keep the rules technology provisionally when the models choose different technologies (Q10).
        chosen_score = float(sum(s*w for s, w in zip(scores, weights)) / sum(weights))
        selected = max(initial, key=lambda role: _weight(initial[role]))
        vote = initial[selected]
        resolved_by = "consensus"
    elif initial:
        print("Спорный шаг: арбитраж с независимой переоценкой новых вариантов.", file=sys.stderr, flush=True)
        arb_result = run_arbitration(initial, decide=callbacks.decide, reassess=callbacks.reassess,
                                     max_rounds=settings["arbitration"]["max_revision_rounds"])
        rounds, selected, vote, error = arb_result.rounds, arb_result.selected_id, arb_result.vote, arb_result.error
        arbiter_assessment = arb_result.arbiter_assessment
        selected_proposal = arb_result.selected_proposal
        selected_change = arb_result.selected_change
        if arb_result.needs_human_review:
            review_reason = error or "Не все модели завершили переоценку предложения."
        if vote:
            chosen_score = vote.raw_score.score
            resolved_by = "arbiter"
            threshold = Decimal(str(settings["consensus"]["escalate_threshold"]))
            if len(scores) != 2 or all(abs(Decimal(str(chosen_score)) - x) >= threshold
                                      for x in [*scores, Decimal(str(baseline.score))]):
                review_reason = review_reason or "Не хватает согласованных оценок для уверенного вывода."
    else:
        review_reason = "У оценщиков нет подтверждённых голосов."

    values = baseline.model_dump()
    raw_scores = {key: v.raw_score for key, v in initial.items()}
    if vote is not None:
        if resolved_by == "arbiter":
            raw_scores["arbiter"] = vote.raw_score
        values.update(source="models", resolved_by=resolved_by, score=chosen_score,
                      fallback_reason=None, raw_scores=raw_scores)
        if resolved_by == "arbiter" or not technology_mismatch:
            values.update(verified_evidence=vote.verified_evidence, recommended_technology=vote.raw_score.recommended_technology,
                          rationale=vote.rationale, limitation=vote.limitation, effect_hypothesis=vote.effect_hypothesis,
                          human_control=vote.human_control)
    else:
        values.update(fallback_reason=error or review_reason, raw_scores=raw_scores)
    values.update(needs_human_review=bool(review_reason), review_reason=review_reason)
    if keep_control and not values["human_control"]:
        values["human_control"] = next((v.human_control for v in initial.values() if v.human_control), None)
    result = StepScore.model_validate(values)
    result, _ = assess_classic_ml(process, step, result, baseline.signals, vote.why_not_simpler if vote else None)
    checked = apply_scoring_policy(step, result, keep_control=keep_control)
    return {
        "step_id": args.step, "initial_source": "recorded" if args.initial_votes else "live",
        "model_ids": {key: model.api_id for key, model in models.items()},
        "initial_votes": {k: _summary(v) for k, v in initial.items()}, "initial_errors": errors,
        "rules_prior": baseline.score, "revision_rounds": [
            {"id": r.candidate_id, "change": r.change, "candidate": _summary(r.candidate),
             "reviews": {role: _summary(v) for role, v in r.reviews.items()}, "errors": r.errors} for r in rounds
        ],
        "resolved_by": resolved_by, "selected_id": selected, "selected_change": selected_change,
        "selected_proposal": ({"technology": selected_proposal.raw_score.recommended_technology,
                               "rationale": selected_proposal.rationale, "human_control": selected_proposal.human_control,
                               "verified_evidence": [e.model_dump() for e in selected_proposal.verified_evidence]}
                              if selected_proposal else None),
        "arbiter_vote": ({"raw_score": arbiter_assessment.raw_score.model_dump(),
                          "rationale": arbiter_assessment.rationale,
                          "verified_evidence": [e.model_dump() for e in arbiter_assessment.verified_evidence]}
                         if arbiter_assessment else None),
        "score_after_policy": checked.final_score, "technology": checked.recommended_technology,
        "verdict": assess_verdict(step, checked).verdict, "human_control": checked.human_control,
        "technology_user_choice": technology_mismatch, "control_user_choice": control_mismatch,
        "needs_user_decision": technology_mismatch or control_mismatch, "needs_human_review": checked.needs_human_review,
        "review_reason": checked.review_reason, "fallback_reason": checked.fallback_reason,
        "verified_evidence": [e.model_dump() for e in checked.verified_evidence], "timings": callbacks.call_seconds,
        "model_seconds": round(sum(row["seconds"] for row in callbacks.call_seconds), 1),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--process", type=Path, required=True)
    parser.add_argument("--step", required=True)
    parser.add_argument("--models", type=Path, default=_CONFIG / "models.yaml")
    parser.add_argument("--arbiter-id", help="Идентификатор установленной сборки настроенного провайдера")
    parser.add_argument("--initial-votes", type=Path, help="Сохранённые голоса для повторения одного и того же спора")
    parser.add_argument("--save-initial", type=Path, help="Создать файл с обоими первичными голосами для повтора")
    args = parser.parse_args()
    try:
        result = evaluate(args)
    except (ValueError, KeyError, OSError, ModelCallError) as exc:
        parser.exit(2, f"Проверка не завершена: {exc}\n")
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return int(result["resolved_by"] == "rules_fallback")


if __name__ == "__main__":
    raise SystemExit(main())
