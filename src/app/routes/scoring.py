"""Serve development scoring separately from the workbench's confirmed process data."""

import logging
from typing import Literal

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from src.app.routes.processes import get_snapshot
from src.i18n import label
from src.report.scoring import ScoringReport, build_scoring_report
from src.scoring.contract import ModelStatus


router = APIRouter(prefix="/api")
logger = logging.getLogger(__name__)


class ScoreRequest(BaseModel):
    session_id: str


class DevelopmentScoreResponse(ScoringReport):
    backend: Literal["development_mock"] = "development_mock"
    simulated_model_status: ModelStatus


@router.post("/score")
def score_process(body: ScoreRequest, request: Request) -> DevelopmentScoreResponse:
    snapshot = get_snapshot(request, body.session_id)
    service = request.app.state.scoring_service
    try:
        report = build_scoring_report(snapshot, service)
        status = service.models_available()
    except Exception as error:
        logger.exception("Development scoring failed")
        raise HTTPException(status_code=503, detail=label("scoringFailed")) from error
    return DevelopmentScoreResponse(steps=report.steps, simulated_model_status=status)
