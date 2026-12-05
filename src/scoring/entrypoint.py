"""Run the workbench with the configured, offline rules scorer."""

from fastapi import FastAPI

from src.app.main import create_app
from .rules_baseline import RulesBaselineService


def create_rules_app() -> FastAPI:
    return create_app(scoring_service=RulesBaselineService())
