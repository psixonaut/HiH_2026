"""Connect the workbench to a T00 scorer when one is configured."""

import logging
from typing import Literal

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from src.app.routes.processes import get_snapshot
from src.constraints.scoring import MissingHumanControl
from src.i18n import label
from src.report.scoring import ScoringReport, build_scoring_report
from src.scoring.contract import BaselineTable, ModelStatus, ScoringService
from src.scoring.mock import MockScoringService


router = APIRouter(prefix="/api")
logger = logging.getLogger(__name__)


class ScoreRequest(BaseModel):
    session_id: str
    mode: Literal["auto", "rules_only"] = "auto"


Backend = Literal["unconfigured", "development_mock", "configured"]


class ScoringMetadata(BaseModel):
    backend: Backend
    model_status: ModelStatus | None = None
    baseline: BaselineTable | None = None


class ScoreResponse(ScoringReport):
    backend: Backend
    simulated_model_status: ModelStatus | None = None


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


@router.get("/score/status")
def scoring_status(request: Request) -> ScoringMetadata:
    service = request.app.state.scoring_service
    metadata = ScoringMetadata(backend=_backend(service))
    if service is None:
        return metadata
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
    if service is None:
        return ScoreResponse(backend=backend, steps=[])
    try:
        report = build_scoring_report(snapshot, service, mode=body.mode)
    except MissingHumanControl as error:
        logger.warning("Scoring response omitted required human control")
        raise HTTPException(status_code=503, detail=str(error)) from error
    except Exception as error:
        logger.exception("Scoring failed")
        raise HTTPException(status_code=503, detail=label("scoringFailed")) from error
    simulated_status = _read_model_status(service) if backend == "development_mock" else None
    return ScoreResponse(steps=report.steps, backend=backend, simulated_model_status=simulated_status)
