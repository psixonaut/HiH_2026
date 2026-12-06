"""Connect the workbench to a T00 scorer when one is configured."""

import logging
from typing import Literal
from uuid import uuid4

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from src.app.routes.processes import AppliedScenario, get_snapshot
from src.constraints.scoring import MissingHumanControl
from src.i18n import label
from src.report.scoring import ScoredStep, ScoringReport, score_with_recovery
from src.scoring.contract import BaselineTable, ModelRole, ModelStatus, ScoringService
from src.scoring.mock import MockScoringService
from src.to_be.comparison import ProcessSnapshot
from src.to_be.proposal import propose_scenario


router = APIRouter(prefix="/api")
logger = logging.getLogger(__name__)


class ScoreRequest(BaseModel):
    session_id: str
    mode: Literal["auto", "rules_only"] = "auto"


Backend = Literal["unconfigured", "development_mock", "configured"]


class ScoringMetadata(BaseModel):
    backend: Backend
    has_rules_fallback: bool = False
    model_status: ModelStatus | None = None
    baseline: BaselineTable | None = None


class ScoreResponse(ScoringReport):
    backend: Backend
    simulated_model_status: ModelStatus | None = None
    decision_revision: str | None = None
    proposed_variant: AppliedScenario | None = None


class ChosenStep(ScoredStep):
    proposed_variant: AppliedScenario | None = None


class TechnologyChoice(BaseModel):
    session_id: str
    revision: str
    step_id: str
    scorer: ModelRole


def _backend(service: ScoringService | None) -> Backend:
    if service is None:
        return "unconfigured"
    return "development_mock" if isinstance(service, MockScoringService) else "configured"


def _read_model_status(service: ScoringService) -> ModelStatus | None:
    try:
        return ModelStatus.model_validate(service.models_available())
    except Exception:
        logger.exception("Could not read scoring model status")
        return None


def _proposed_variant(snapshot: ProcessSnapshot, report: ScoringReport) -> AppliedScenario | None:
    scenario = propose_scenario(snapshot.read(), report)
    if scenario is None:
        return None
    return AppliedScenario(scenario=scenario, comparison=snapshot.compare(scenario))


@router.get("/score/status")
def scoring_status(request: Request) -> ScoringMetadata:
    service = request.app.state.scoring_service
    metadata = ScoringMetadata(backend=_backend(service))
    if service is None:
        return metadata
    metadata.has_rules_fallback = request.app.state.scoring_fallback is not None
    metadata.model_status = _read_model_status(service)
    try:
        metadata.baseline = BaselineTable.model_validate(service.get_baseline_table())
    except Exception:
        logger.exception("Could not read scoring baseline")
    return metadata


@router.post("/score")
def score_process(body: ScoreRequest, request: Request) -> ScoreResponse:
    snapshot = get_snapshot(request, body.session_id)
    service = request.app.state.scoring_service
    backend = _backend(service)
    decisions = request.app.state.scoring_decisions
    previous = decisions.pop(body.session_id, None)
    if service is None:
        return ScoreResponse(backend=backend, steps=[])
    try:
        report = score_with_recovery(snapshot, service, mode=body.mode, fallback=request.app.state.scoring_fallback)
    except MissingHumanControl as error:
        logger.warning("Scoring response omitted required human control")
        raise HTTPException(status_code=503, detail=str(error)) from error
    except Exception as error:
        logger.exception("Scoring failed")
        raise HTTPException(status_code=503, detail=label("scoringFailed")) from error
    simulated_status = _read_model_status(service) if backend == "development_mock" else None
    if previous:
        report.restore_choices(previous[1])
    revision = uuid4().hex if report.has_choices else None
    if revision:
        decisions[body.session_id] = (revision, report)
    return ScoreResponse(steps=report.steps, backend=backend, simulated_model_status=simulated_status,
                         decision_revision=revision, proposed_variant=_proposed_variant(snapshot, report))


@router.post("/score/choice")
def choose_technology(body: TechnologyChoice, request: Request) -> ChosenStep:
    snapshot = get_snapshot(request, body.session_id)
    record = request.app.state.scoring_decisions.get(body.session_id)
    if record is None or record[0] != body.revision:
        raise HTTPException(status_code=409, detail=label("decisionExpired"))
    try:
        chosen = record[1].select_technology(body.step_id, body.scorer)
    except KeyError as error:
        raise HTTPException(status_code=422, detail=label("decisionInvalid")) from error
    return ChosenStep(**chosen.model_dump(), proposed_variant=_proposed_variant(snapshot, record[1]))
