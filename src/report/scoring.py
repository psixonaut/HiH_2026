"""Build a workbench report from the scoring service and the immutable process snapshot."""

from pydantic import BaseModel

from src.constraints.scoring import ReportedStep, apply_scoring_policy
from src.report.diagnostics import diagnose_process
from src.scoring.contract import ScoringConfig, ScoringService
from src.to_be.comparison import ProcessSnapshot


class ScoringReport(BaseModel):
    steps: list[ReportedStep]


def build_scoring_report(snapshot: ProcessSnapshot, service: ScoringService) -> ScoringReport:
    process = snapshot.read()
    diagnostics = diagnose_process(process)
    results = service.score_process(snapshot.read(), ScoringConfig(signals_by_step=diagnostics.signals_by_step))
    return ScoringReport(steps=[
        apply_scoring_policy(step, result)
        for step, result in zip(process["steps"], results, strict=True)
    ])
