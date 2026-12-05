import json
from uuid import uuid4

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import Response
from pydantic import BaseModel

from src.app.process_csv import read_process_csv, write_process_csv
from src.case_data import load_example_processes
from src.i18n import message
from src.kpi.calculator import ProcessMetrics, calculate_metrics
from src.analysis.diagnostics import Diagnostics, diagnose_process
from src.to_be.comparison import Comparison, ProcessSnapshot
from src.to_be.sensitivity import labor_sensitivity
from src.validate.issues import InvalidDocument, ValidationIssue
from src.validate.process import validate_process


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
        description = message("invalid_json", line=error.lineno, column=error.colno)
    except (UnicodeError, ValueError, RecursionError):
        description = message("unreadable_json")
    raise InvalidDocument([ValidationIssue((), "invalid_json", description)])


@router.post("", status_code=201)
async def upload_process(request: Request) -> UploadedProcess:
    return store_process(request, await read_json(request))


@router.post("/csv", status_code=201)
async def upload_csv(request: Request) -> UploadedProcess:
    return store_process(request, read_process_csv(await request.body()))


def store_process(request: Request, process: object) -> UploadedProcess:
    snapshot = ProcessSnapshot.capture(process)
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


@router.get("/examples")
def list_process_examples() -> list[dict]:
    return list(load_example_processes().values())


@router.post("/graph-draft/validate")
async def validate_graph_draft(request: Request) -> dict[str, bool]:
    issues = validate_process(await read_json(request))
    if issues:
        raise InvalidDocument(issues)
    return {"valid": True}


def get_snapshot(request: Request, session_id: str) -> ProcessSnapshot:
    snapshot = request.app.state.snapshots.get(session_id)
    if snapshot is None:
        raise HTTPException(status_code=404, detail=message("unknown_session"))
    return snapshot


@router.get("/{session_id}/steps.csv")
def export_steps(request: Request, session_id: str) -> Response:
    content = write_process_csv(get_snapshot(request, session_id).read())
    return Response(content, media_type="text/csv", headers={"Content-Disposition": 'attachment; filename="process-steps.csv"'})


@router.post("/{session_id}/scenario")
async def apply_process_scenario(request: Request, session_id: str) -> AppliedScenario:
    snapshot = get_snapshot(request, session_id)
    scenario = await read_json(request)
    comparison = snapshot.compare(scenario)
    return AppliedScenario(scenario=scenario, comparison=comparison)


@router.post("/{session_id}/reset")
def reset_process_scenario(request: Request, session_id: str) -> Comparison:
    return get_snapshot(request, session_id).reset()


@router.post("/{session_id}/sensitivity")
async def scenario_sensitivity(request: Request, session_id: str) -> dict:
    snapshot = get_snapshot(request, session_id)
    return labor_sensitivity(snapshot.compare(await read_json(request)))
