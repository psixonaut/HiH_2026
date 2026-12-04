import json
from uuid import uuid4

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from src.kpi.calculator import ProcessMetrics, calculate_metrics
from src.report.diagnostics import Diagnostics, diagnose_process
from src.to_be.comparison import Comparison, ProcessSnapshot
from src.validate.issues import InvalidDocument, ValidationIssue


router = APIRouter(prefix="/api/processes")


class UploadedProcess(BaseModel):
    session_id: str
    as_is: dict
    as_is_metrics: ProcessMetrics
    diagnostics: Diagnostics


class AppliedScenario(BaseModel):
    scenario: dict
    comparison: Comparison


async def read_json(request: Request) -> object:
    try:
        return json.loads(await request.body())
    except json.JSONDecodeError as error:
        message = f"Проверьте синтаксис JSON. Строка {error.lineno}, столбец {error.colno}."
    except (UnicodeError, ValueError, RecursionError):
        message = "Не удалось прочитать файл JSON."
    raise InvalidDocument([ValidationIssue((), "invalid_json", message)])


@router.post("", status_code=201)
async def upload_process(request: Request) -> UploadedProcess:
    snapshot = ProcessSnapshot.capture(await read_json(request))
    as_is = snapshot.read()
    metrics = calculate_metrics(as_is)
    session_id = uuid4().hex
    request.app.state.snapshots[session_id] = snapshot
    return UploadedProcess(
        session_id=session_id,
        as_is=as_is,
        as_is_metrics=metrics,
        diagnostics=diagnose_process(as_is),
    )
    return UploadedProcess(session_id=session_id, as_is=as_is, as_is_metrics=metrics)


def _snapshot(request: Request, session_id: str) -> ProcessSnapshot:
    snapshot = request.app.state.snapshots.get(session_id)
    if snapshot is None:
        raise HTTPException(status_code=404, detail="Загрузите исходный процесс ещё раз.")
    return snapshot


@router.post("/{session_id}/scenario")
async def apply_process_scenario(request: Request, session_id: str) -> AppliedScenario:
    snapshot = _snapshot(request, session_id)
    scenario = await read_json(request)
    comparison = snapshot.compare(scenario)
    return AppliedScenario(scenario=scenario, comparison=comparison)


@router.post("/{session_id}/reset")
def reset_process_scenario(request: Request, session_id: str) -> Comparison:
    return _snapshot(request, session_id).reset()
