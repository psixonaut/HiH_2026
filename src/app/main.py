from dataclasses import asdict

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from src.app.routes.processes import router as processes_router
from src.validate.issues import InvalidDocument


app = FastAPI(title="Архитектор процессов")
app.state.snapshots = {}
app.include_router(processes_router)


@app.exception_handler(InvalidDocument)
async def invalid_document(_request: Request, error: InvalidDocument) -> JSONResponse:
    return JSONResponse(status_code=422, content={"issues": [asdict(issue) for issue in error.issues]})


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
