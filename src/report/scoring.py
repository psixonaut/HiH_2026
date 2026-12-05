"""Build a workbench report from the scoring service and the immutable process snapshot."""

from typing import Literal

from pydantic import BaseModel

from src.constraints.scoring import ReportedStep, apply_scoring_policy
from src.analysis.diagnostics import diagnose_process
from src.scoring.contract import ScoringConfig, ScoringService, StepScore
from src.to_be.comparison import ProcessSnapshot


class ScoringReport(BaseModel):
    steps: list[ReportedStep]


def build_scoring_report(
    snapshot: ProcessSnapshot, service: ScoringService, *, mode: Literal["auto", "rules_only"] = "auto",
) -> ScoringReport:
    process = snapshot.read()
    diagnostics = diagnose_process(process)
    cfg = ScoringConfig(mode=mode, signals_by_step=diagnostics.signals_by_step)
    results = service.score_process(snapshot.read(), cfg)
    return ScoringReport(steps=[
        apply_scoring_policy(step, StepScore.model_validate(result))
        for step, result in zip(process["steps"], results, strict=True)
    ])
