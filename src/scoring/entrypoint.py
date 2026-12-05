"""Uvicorn factories for the offline and LM Studio workbenches."""

from os import getenv

from fastapi import FastAPI

from src.app.main import create_app
from .rules_baseline import RulesBaselineService


def create_rules_app() -> FastAPI:
    return create_app(scoring_service=RulesBaselineService())


def create_live_app() -> FastAPI:
    from .process_service import ProcessScoringService

    service = ProcessScoringService(arbiter_id=getenv("HIH_ARBITER_MODEL_ID"))
    return create_app(scoring_service=service, fallback_service=service.baseline)
