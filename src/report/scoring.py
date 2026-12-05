"""Build a workbench report from the scoring service and the immutable process snapshot."""

from typing import Literal

from pydantic import BaseModel

from src.analysis.ai_tool import ToolAssessment, assess_tool
from src.analysis.classic_ml import ClassicMLAssessment, assess_classic_ml
from src.analysis.diagnostics import diagnose_process
from src.analysis.verdicts import StepVerdict, assess_verdict
from src.constraints.scoring import ReportedStep, apply_scoring_policy
from src.scoring.contract import ScoringConfig, ScoringService, StepScore
from src.to_be.comparison import ProcessSnapshot


class ScoredStep(ReportedStep, StepVerdict, ToolAssessment, ClassicMLAssessment):
    pass


class ScoringReport(BaseModel):
    steps: list[ScoredStep]


def build_scoring_report(
    snapshot: ProcessSnapshot, service: ScoringService, *, mode: Literal["auto", "rules_only"] = "auto",
) -> ScoringReport:
    process = snapshot.read()
    diagnostics = diagnose_process(process)
    cfg = ScoringConfig(mode=mode, signals_by_step=diagnostics.signals_by_step)
    results = service.score_process(snapshot.read(), cfg)
    reports = []
    for step, result in zip(process["steps"], results, strict=True):
        raw = StepScore.model_validate(result)
        signals = diagnostics.signals_by_step.get(step["step_id"], [])
        checked, ml = assess_classic_ml(process, step, raw, signals, getattr(raw, "why_not_simpler", None))
        report = apply_scoring_policy(step, checked)
        verdict = assess_verdict(step, report, signals)
        # T83 will add the optional proposal to the shared scorer contract.
        values = report.model_dump()
        tool = assess_tool(step["action_type"], report, verdict, getattr(raw, "suggested_ai_tool", None))
        values.update(verdict.model_dump())
        values.update(tool.model_dump())
        values.update(ml.model_dump())
        if ml.technology_adjustment:
            values["constraint_applied"] = True
        reports.append(ScoredStep.model_validate(values))
    return ScoringReport(steps=reports)
