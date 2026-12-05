from dataclasses import asdict
from os import getenv
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from src.app.routes.about import router as about_router
from src.app.routes.processes import router as processes_router
from src.app.routes.scoring import router as scoring_router
from src.i18n import label, workbench_language
from src.scoring.contract import ScoringService
from src.scoring.mock import MockScoringService
from src.validate.issues import InvalidDocument


_APP_DIR = Path(__file__).resolve().parent


def workbench() -> FileResponse:
    return FileResponse(_APP_DIR / "templates" / "index.html")


async def invalid_document(_request: Request, error: InvalidDocument) -> JSONResponse:
    return JSONResponse(status_code=422, content={"issues": [asdict(issue) for issue in error.issues]})


def health() -> dict[str, str]:
    return {"status": "ok"}


async def localize_request(request: Request, call_next):
    language = request.headers.get("X-Workbench-Language") or request.query_params.get("lang")
    with workbench_language(language):
        return await call_next(request)


def create_app(
    scoring_service: ScoringService | None = None, *, fallback_service: ScoringService | None = None,
) -> FastAPI:
    """Mount a T00 scorer, optionally with a local rules-only recovery service."""
    app = FastAPI(title=label("appName"))
    app.middleware("http")(localize_request)
    app.state.snapshots = {}
    app.state.scoring_service = scoring_service
    app.state.scoring_fallback = fallback_service
    app.state.scoring_decisions = {}
    app.include_router(processes_router)
    app.include_router(scoring_router)
    app.include_router(about_router)
    app.mount("/static", StaticFiles(directory=_APP_DIR / "static"), name="static")
    app.mount("/i18n", StaticFiles(directory=_APP_DIR / "i18n"), name="i18n")
    app.add_api_route("/", workbench, include_in_schema=False)
    app.add_api_route("/api/health", health)
    app.add_exception_handler(InvalidDocument, invalid_document)
    return app


_mock_scenario = getenv("HIH_SCORING_MOCK")
app = create_app(MockScoringService(scenario=_mock_scenario) if _mock_scenario else None)
