"""Build a workbench report from the scoring service and the immutable process snapshot."""

import logging
from typing import Literal

from pydantic import BaseModel, Field, PrivateAttr

from src.analysis.ai_tool import ToolAssessment, assess_tool
from src.analysis.classic_ml import ClassicMLAssessment, assess_classic_ml
from src.analysis.diagnostics import diagnose_process
from src.analysis.technology_options import KEEP_CONTROL, PRIOR, TechnologyOption, technology_options
from src.analysis.text_categorization import refine_text_categorization
from src.analysis.verdicts import StepVerdict, assess_verdict
from src.constraints.scenario import MANUAL_TECHNOLOGIES
from src.constraints.scoring import MissingHumanControl, ReportedStep, apply_scoring_policy
from src.i18n import label
from src.scoring.contract import Evidence, ModelRole, ScoringConfig, ScoringService, StepScore, Technology
from src.scoring.evidence import verify_evidence
from src.to_be.comparison import ProcessSnapshot


logger = logging.getLogger(__name__)


class ScoredStep(ReportedStep, StepVerdict, ToolAssessment, ClassicMLAssessment):
    technology_options: list[TechnologyOption] = Field(default_factory=list)
    needs_user_decision: bool = False
    human_decision: ModelRole | None = None


class ScoringReport(BaseModel):
    steps: list[ScoredStep]
    _choices: dict[str, dict[ModelRole, ScoredStep]] = PrivateAttr(default_factory=dict)

    @property
    def has_choices(self) -> bool:
        return bool(self._choices)

    def select_technology(self, step_id: str, scorer: ModelRole) -> ScoredStep:
        choice = self._choices[step_id][scorer]
        index = next(i for i, step in enumerate(self.steps) if step.step_id == step_id)
        confirmed = choice.model_copy(update={
            "technology_options": self.steps[index].technology_options,
            "human_decision": scorer,
        })
        self.steps[index] = confirmed
        return confirmed

    def restore_choices(self, previous: "ScoringReport") -> None:
        prior = {step.step_id: step for step in previous.steps if step.human_decision is not None}
        for step in self.steps:
            if step.step_id not in prior:
                continue
            old = prior[step.step_id]
            old_option = next((option for option in old.technology_options if option.scorer == old.human_decision), None)
            if old_option in step.technology_options:
                self.select_technology(step.step_id, old_option.scorer)


def _assess_step(
    process: dict, step: dict, raw: StepScore, signals: list[str], *,
    explanation: object = None, suggestion: object = None, keep_control: bool = False,
) -> ScoredStep:
    raw = refine_text_categorization(step, raw)
    checked, ml = assess_classic_ml(process, step, raw, signals, explanation)
    report = apply_scoring_policy(step, checked, keep_control=keep_control)
    verdict = assess_verdict(step, report)
    tool = assess_tool(step["action_type"], report, verdict, suggestion if not ml.technology_adjustment else None)
    values = report.model_dump()
    values.update(verdict.model_dump())
    values.update(tool.model_dump())
    values.update(ml.model_dump())
    values.update(technology_options=[], needs_user_decision=False, human_decision=None)
    if ml.technology_adjustment:
        values["constraint_applied"] = True
    return ScoredStep.model_validate(values)


def _with_technology(
    raw: StepScore, technology: Technology, reason: str, evidence: list[Evidence], control: str | None,
) -> StepScore:
    values = {"recommended_technology": technology, "rationale": reason, "verified_evidence": evidence,
              "human_control": control}
    if technology != raw.recommended_technology:
        values.update(limitation=label("decisionLimit"), effect_hypothesis=label("decisionEffect"))
    return raw.model_copy(update=values)


def build_scoring_report(
    snapshot: ProcessSnapshot, service: ScoringService, *, mode: Literal["auto", "rules_only"] = "auto",
) -> ScoringReport:
    process = snapshot.read()
    diagnostics = diagnose_process(process)
    cfg = ScoringConfig(mode=mode, signals_by_step=diagnostics.signals_by_step)
    results = service.score_process(snapshot.read(), cfg)
    result_report = ScoringReport(steps=[])
    for index, (step, result) in enumerate(zip(process["steps"], results, strict=True)):
        raw = StepScore.model_validate(result)
        evidence = verify_evidence(process, step["step_id"], raw.verified_evidence)
        if not evidence.verified_evidence:
            raise ValueError(f"Scoring result has no verified citations for step {step['step_id']!r}")
        raw = raw.model_copy(update={"verified_evidence": evidence.verified_evidence})
        signals = diagnostics.signals_by_step.get(step["step_id"], [])
        options = technology_options(process, step, raw)
        explanation = getattr(raw, "why_not_simpler", None)
        suggestion = getattr(raw, "suggested_ai_tool", None)
        technology_mismatch = len({option.technology for option in options}) > 1
        control_mismatch = len({bool(option.human_control) for option in options}) > 1
        if not (technology_mismatch or control_mismatch):
            result_report.steps.append(_assess_step(
                process, step, raw, signals, explanation=explanation, suggestion=suggestion,
                keep_control=raw.source == "models" and bool(raw.human_control),
            ))
            continue

        control = raw.human_control
        if KEEP_CONTROL and not control:
            control = next((option.human_control for option in options if option.human_control), None)
        choices = {}
        visible = []
        for option in options:
            choice = _with_technology(raw, option.technology, option.reason, option.verified_evidence,
                                      option.human_control or control)
            try:
                scored = _assess_step(process, step, choice, signals, keep_control=KEEP_CONTROL,
                                      explanation=option.why_not_simpler)
            except MissingHumanControl:
                continue
            if scored.recommended_technology == option.technology:
                choices[option.scorer] = scored
                visible.append(option)

        # Live resolution has already selected the arbiter or the step-specific rules proposal.
        uses_service_proposal = (
            raw.resolved_by == "arbiter" or getattr(raw, "technology_user_choice", False) or not technology_mismatch
        )
        provisional = raw.model_copy(update={"human_control": control})
        if not uses_service_proposal:
            action_evidence = [Evidence(field=f"steps[{index}].action_type", quote=step["action_type"], supports="keep-current")]
            provisional = _with_technology(raw, PRIOR[step["action_type"]], label("provisionalRulesReason"), action_evidence, control)
        if step["automation_policy"] == "human_review" and provisional.recommended_technology not in MANUAL_TECHNOLOGIES and not control:
            provisional = _with_technology(raw, "manual", label("provisionalManualReason"), raw.verified_evidence, None)
        default = _assess_step(
            process, step, provisional, signals, keep_control=KEEP_CONTROL,
            explanation=explanation if uses_service_proposal else None,
            suggestion=suggestion if uses_service_proposal else None,
        )
        if choices:
            result_report._choices[step["step_id"]] = choices
            default = default.model_copy(update={"technology_options": visible, "needs_user_decision": True})
        result_report.steps.append(default)
    return result_report


def score_with_recovery(
    snapshot: ProcessSnapshot, service: ScoringService, *, mode: Literal["auto", "rules_only"],
    fallback: ScoringService | None,
) -> ScoringReport:
    if fallback is None:
        return build_scoring_report(snapshot, service, mode=mode)

    if mode == "auto":
        try:
            return build_scoring_report(snapshot, service, mode=mode)
        except Exception:
            logger.exception("Primary scoring failed; rebuilding the report with offline rules")

    report = build_scoring_report(snapshot, fallback, mode="rules_only")
    if any(step.source != "rules_fallback" for step in report.steps):
        raise ValueError("Offline scoring must return rules fallback results")
    if mode == "auto":
        reason = label("primaryScoringFailed")
        for step in report.steps:
            step.fallback_reason = reason
    return report
