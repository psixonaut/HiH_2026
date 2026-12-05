from dataclasses import asdict
from os import getenv
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from src.app.routes.about import router as about_router
from src.app.routes.processes import router as processes_router
from src.app.routes.scoring import router as scoring_router
from src.i18n import label
from src.scoring.mock import MockScoringService
from src.validate.issues import InvalidDocument


app = FastAPI(title=label("appName"))
app.state.snapshots = {}
app.state.scoring_service = MockScoringService(scenario=getenv("HIH_SCORING_MOCK", "unavailable"))
app.include_router(processes_router)
app.include_router(scoring_router)
app.include_router(about_router)
_APP_DIR = Path(__file__).resolve().parent
app.mount("/static", StaticFiles(directory=_APP_DIR / "static"), name="static")
app.mount("/i18n", StaticFiles(directory=_APP_DIR / "i18n"), name="i18n")


@app.get("/", include_in_schema=False)
def workbench() -> FileResponse:
    return FileResponse(_APP_DIR / "templates" / "index.html")


@app.exception_handler(InvalidDocument)
async def invalid_document(_request: Request, error: InvalidDocument) -> JSONResponse:
    return JSONResponse(status_code=422, content={"issues": [asdict(issue) for issue in error.issues]})


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
