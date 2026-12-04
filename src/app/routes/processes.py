import json
from uuid import uuid4

from fastapi import APIRouter, Request
from pydantic import BaseModel

from src.to_be.comparison import ProcessSnapshot
from src.validate.issues import InvalidDocument, ValidationIssue


router = APIRouter(prefix="/api/processes")


class UploadedProcess(BaseModel):
    session_id: str
    as_is: dict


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
    session_id = uuid4().hex
    request.app.state.snapshots[session_id] = snapshot
    return UploadedProcess(session_id=session_id, as_is=snapshot.read())
