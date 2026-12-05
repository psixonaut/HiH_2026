"""Run one step through live LM Studio scorers and bounded dispute resolution."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

from src.analysis.classic_ml import assess_classic_ml
from src.analysis.diagnostics import diagnose_process
from src.analysis.verdicts import assess_verdict
from src.constraints.scoring import apply_scoring_policy
from src.scoring.arbiter_lm import DisputeCallbacks
from src.scoring.contract import ScoringConfig
from src.scoring.evidence import verify_evidence
from src.scoring.lm_studio import LMStudioClient, ModelCallError
from src.scoring.model_vote import ParsedVote, parse_vote
from src.scoring.process_service import ProcessScoringService
from src.scoring.resolution import resolve_step
from src.scoring.small_runners import Attempt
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


def _summary(vote):
    return {"score": vote.raw_score.score, "technology": vote.raw_score.recommended_technology,
            "rationale": vote.rationale, "human_control": vote.human_control,
            "evidence_quality": vote.raw_score.evidence_quality}


def _show_stage(model_id, stage):
    labels = {"initial": "первичный голос", "assessment": "разбор спора",
              "assessment_retry": "повтор краткого разбора", "decision": "структурированное решение",
              "reassessment": "переоценка нового предложения"}
    if stage == "assessment":
        print("Спорный шаг: арбитраж с независимой переоценкой новых вариантов.", file=sys.stderr, flush=True)
    print(f"{model_id} — {labels.get(stage, stage)}", file=sys.stderr, flush=True)


def evaluate(args):
    process = ProcessSnapshot.capture(json.loads(args.process.read_text(encoding="utf-8"))).read()
    index = next((i for i, step in enumerate(process["steps"]) if step["step_id"] == args.step), None)
    if index is None:
        raise ValueError(f"В процессе нет шага {args.step!r}.")
    step = process["steps"][index]
    service = ProcessScoringService(models_path=args.models, arbiter_id=args.arbiter_id,
                                    client=LMStudioClient(timeout=240))
    models, settings = service.models, service.settings
    cfg = ScoringConfig(signals_by_step=diagnose_process(process).signals_by_step)
    baseline = service.baseline.score_process(process, cfg)[index]
    callbacks = DisputeCallbacks(service.client, models, process, index, baseline,
                                 fields=settings["evidence"]["allowed_fields"],
                                 retries=settings["retries_on_invalid_output"],
                                 reasoning_tokens=service.reasoning_tokens, on_stage=_show_stage)
    if args.initial_votes:
        initial = _replay(args.initial_votes, process, step, models)
        attempts = {role: Attempt(attempts=0, vote=vote) for role, vote in initial.items()}
    else:
        attempts = {}
        for role in _ROLES:
            before = len(callbacks.call_seconds)
            try:
                vote = callbacks.initial(role)
            except (ModelCallError, ValueError) as exc:
                issue = exc.issue if isinstance(exc, ModelCallError) else "invalid_output"
                attempts[role] = Attempt(attempts=max(1, len(callbacks.call_seconds) - before),
                                         issue=issue, detail=str(exc))
            else:
                attempts[role] = Attempt(attempts=max(1, len(callbacks.call_seconds) - before), vote=vote)
        initial = {role: row.vote for role, row in attempts.items() if row.vote is not None}
    if args.save_initial and len(initial) == 2:
        records = {role: {"model_id": models[role].api_id, "vote": vote.model_dump(mode="json"),
                          "citation_count": round(len(vote.verified_evidence) / vote.raw_score.evidence_quality)}
                   for role, vote in initial.items()}
        with args.save_initial.open("x", encoding="utf-8") as file:
            json.dump({"process_sha256": _digest(process), "step_id": args.step, "votes": records},
                      file, indent=2, ensure_ascii=False)

    result = resolve_step(baseline, attempts, callbacks=callbacks, settings=settings)
    arbitration = result.arbitration
    arbiter_assessment = arbitration.arbiter_assessment if arbitration else None
    selected_proposal = arbitration.selected_proposal if arbitration else None
    adjusted, _ = assess_classic_ml(process, step, result, baseline.signals, result.why_not_simpler)
    keep_control = result.needs_user_decision or step["automation_policy"] == "human_review"
    checked = apply_scoring_policy(step, adjusted, keep_control=keep_control)
    return {
        "step_id": args.step, "initial_source": "recorded" if args.initial_votes else "live",
        "model_ids": {key: model.api_id for key, model in models.items()},
        "initial_votes": {k: _summary(v) for k, v in initial.items()},
        "initial_errors": {role: row.detail for role, row in attempts.items() if row.issue},
        "model_issues": result.model_issues,
        "rules_prior": baseline.score, "revision_rounds": [
            {"id": r.candidate_id, "change": r.change, "candidate": _summary(r.candidate),
             "reviews": {role: _summary(v) for role, v in r.reviews.items()}, "errors": r.errors} for r in (arbitration.rounds if arbitration else [])
        ],
        "resolved_by": result.resolved_by, "selected_id": result.selected_id,
        "selected_change": arbitration.selected_change if arbitration else None,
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
        "technology_user_choice": result.technology_user_choice, "control_user_choice": result.control_user_choice,
        "needs_user_decision": result.needs_user_decision, "needs_human_review": checked.needs_human_review,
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
