"""Run one step through live LM Studio scorers and bounded dispute resolution."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

from src.analysis.classic_ml import assess_classic_ml
from src.analysis.diagnostics import diagnose_process
from src.analysis.text_categorization import refine_text_categorization
from src.analysis.verdicts import assess_verdict
from src.constraints.scoring import apply_scoring_policy
from src.scoring.arbiter_lm import DisputeCallbacks
from src.scoring.coherence import default_coherence
from src.scoring.contract import ScoringConfig
from src.scoring.evidence import verify_evidence
from src.scoring.lm_studio import LMStudioClient, ModelCallError
from src.scoring.model_vote import ParsedVote, parse_vote
from src.scoring.process_service import ProcessScoringService
from src.scoring.resolution import ResolvedStep, resolve_step
from src.scoring.small_runners import Attempt
from src.to_be.comparison import ProcessSnapshot


_CONFIG = Path(__file__).resolve().parents[1] / "config"
_ROLES = ("scorer_1", "scorer_2")
_TASKS = {"software_task", "human_task"}
_COHERENCE_METADATA = {"coherence_conflict", "coherence_retry_attempted",
                       "coherence_correction_issue", "coherence_correction_detail", "coherence_previous_assessment"}


def _digest(process):
    canonical = json.dumps(process, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode()).hexdigest()


def _replay(path, process, step, models, *, coherence=None):
    data = json.loads(path.read_text(encoding="utf-8"))
    version = data.get("schema_version")
    if "schema_version" in data and (type(version) is not int or version not in (1, 2)):
        raise ValueError("Неизвестная версия сохранённых голосов.")
    if coherence is None:
        coherence = default_coherence()
    if data["process_sha256"] != _digest(process) or data["step_id"] != step["step_id"]:
        raise ValueError("Сохранённые голоса относятся к другому процессу или шагу.")
    if set(data["votes"]) != set(_ROLES):
        raise ValueError("Для повтора нужны два исходных голоса.")
    results = {}
    for role, record in data["votes"].items():
        present = _TASKS.intersection(record["vote"])
        legacy = not present
        if ((present and present != _TASKS) or (version == 2 and legacy)
                or (version == 1 and not legacy) or (legacy and _COHERENCE_METADATA.intersection(record["vote"]))):
            raise ValueError("Набор полей задач не соответствует версии сохранённого голоса.")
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
        excluded = {"raw_score", "verified_evidence"} | _COHERENCE_METADATA
        wire = vote.model_dump(exclude=excluded | _TASKS if legacy else excluded)
        wire.update(vote.raw_score.model_dump(exclude={"evidence_quality"}))
        wire["evidence"] = [citation.model_dump() for citation in vote.verified_evidence]
        parsed = parse_vote(json.dumps(wire, ensure_ascii=False), process, process["steps"].index(step),
                            legacy_archive=legacy)
        metadata = {k: getattr(vote, k) for k in _COHERENCE_METADATA}
        # A local archive can be edited. A recorded flag never determines voting weight.
        metadata["coherence_conflict"] = not legacy and coherence.conflicts(parsed)
        results[role] = parsed.model_copy(update={"raw_score": vote.raw_score, **metadata})
    if len({bool(v.software_task or v.human_task) for v in results.values()}) != 1:
        raise ValueError("Исходные голоса используют разные форматы распределения работы.")
    return results


def _summary(vote):
    split_recorded = vote.software_task is not None or vote.human_task is not None
    return {"score": vote.raw_score.score, "technology": vote.raw_score.recommended_technology,
            "rationale": vote.rationale, "human_control": vote.human_control,
            "software_task": vote.software_task, "human_task": vote.human_task,
            "work_split_recorded": split_recorded,
            "coherence_conflict": vote.coherence_conflict if split_recorded else None,
            "coherence_retry_attempted": vote.coherence_retry_attempted if split_recorded else None,
            "coherence_previous_assessment": (vote.coherence_previous_assessment.model_dump()
                                              if vote.coherence_previous_assessment else None),
            "coherence_correction_issue": vote.coherence_correction_issue,
            "coherence_correction_detail": vote.coherence_correction_detail,
            "evidence_quality": vote.raw_score.evidence_quality}


def _show_stage(model_id, stage):
    labels = {"initial": "первичный голос", "assessment": "разбор спора",
              "assessment_retry": "повтор краткого разбора", "decision": "структурированное решение",
              "reassessment": "переоценка нового предложения", "coherence_retry": "проверка балла и задач"}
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
    deterministic = service.deterministic_reason(step, baseline)
    callbacks = DisputeCallbacks(service.client, models, process, index, baseline,
                                 fields=settings["evidence"]["allowed_fields"],
                                 retries=settings["retries_on_invalid_output"],
                                 reasoning_tokens=service.reasoning_tokens, on_stage=_show_stage,
                                 coherence=service.runners.coherence)
    if deterministic:
        if args.initial_votes or args.save_initial:
            raise ValueError("Для этого шага модели не вызываются; запись и повтор голосов неприменимы.")
        initial, attempts = {}, {}
    elif args.initial_votes:
        initial = _replay(args.initial_votes, process, step, models, coherence=service.runners.coherence)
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
        version = 2 if all(v.software_task or v.human_task for v in initial.values()) else 1
        excluded = set() if version == 2 else _TASKS | _COHERENCE_METADATA
        records = {role: {"model_id": models[role].api_id, "vote": vote.model_dump(mode="json", exclude=excluded),
                          "citation_count": round(len(vote.verified_evidence) / vote.raw_score.evidence_quality)}
                   for role, vote in initial.items()}
        with args.save_initial.open("x", encoding="utf-8") as file:
            json.dump({"schema_version": version, "process_sha256": _digest(process), "step_id": args.step, "votes": records},
                      file, indent=2, ensure_ascii=False)

    if deterministic:
        result = ResolvedStep(**(baseline.model_dump() | {"fallback_reason": deterministic, "initial_attempts": {}}))
        initial_source = "not_applicable"
    else:
        result = resolve_step(baseline, attempts, callbacks=callbacks, settings=settings)
        initial_source = "recorded" if args.initial_votes else "live"
    arbitration = result.arbitration
    arbiter_assessment = arbitration.arbiter_assessment if arbitration else None
    selected_proposal = arbitration.selected_proposal if arbitration else initial.get(result.selected_id)
    recommendation = refine_text_categorization(step, result)
    adjusted, _ = assess_classic_ml(process, step, recommendation, baseline.signals, result.why_not_simpler)
    keep_control = result.source == "models" and bool(result.human_control)
    checked = apply_scoring_policy(step, adjusted, keep_control=keep_control)
    return {
        "step_id": args.step, "initial_source": initial_source,
        "model_ids": {key: model.api_id for key, model in models.items()},
        "initial_votes": {k: _summary(v) for k, v in initial.items()},
        "legacy_replay_roles": [role for role, v in initial.items() if not (v.software_task or v.human_task)],
        "initial_errors": {role: row.detail for role, row in attempts.items() if row.issue},
        "model_issues": result.model_issues,
        "rules_prior": baseline.score, "revision_rounds": [
            {"id": r.candidate_id, "change": r.change, "candidate": _summary(r.candidate),
             "reviews": {role: _summary(v) for role, v in r.reviews.items()}, "errors": r.errors} for r in (arbitration.rounds if arbitration else [])
        ],
        "resolved_by": result.resolved_by, "selected_id": result.selected_id,
        "selected_change": arbitration.selected_change if arbitration else None,
        "selected_proposal": ({"technology": selected_proposal.raw_score.recommended_technology,
                               "software_task": selected_proposal.software_task, "human_task": selected_proposal.human_task,
                               "rationale": selected_proposal.rationale, "human_control": selected_proposal.human_control,
                               "verified_evidence": [e.model_dump() for e in selected_proposal.verified_evidence]}
                              if selected_proposal else None),
        "arbiter_vote": ({"raw_score": arbiter_assessment.raw_score.model_dump(),
                          "software_task": arbiter_assessment.software_task, "human_task": arbiter_assessment.human_task,
                          "rationale": arbiter_assessment.rationale,
                          "verified_evidence": [e.model_dump() for e in arbiter_assessment.verified_evidence]}
                         if arbiter_assessment else None),
        "score_after_policy": checked.final_score, "technology": checked.recommended_technology,
        "rationale": checked.rationale,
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
    return int(result["resolved_by"] == "rules_fallback" and result["initial_source"] != "not_applicable")


if __name__ == "__main__":
    raise SystemExit(main())
