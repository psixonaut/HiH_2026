"""Translate the optional CSV exchange format to and from process JSON."""

import csv
import io
import json

from src.i18n import message
from src.validate.issues import InvalidDocument, ValidationIssue


PROCESS_FIELDS = ("process_id", "process_name", "process_description", "monthly_volume", "hourly_cost_rub")
STEP_FIELDS = ("step_id", "step_name", "step_description", "role", "action_type", "processing_min", "waiting_min",
               "error_rate", "automation_policy", "next_step_id")
FIELDS = PROCESS_FIELDS + STEP_FIELDS


def _csv_error(code: str, **values: object) -> InvalidDocument:
    return InvalidDocument([ValidationIssue((), code, message(code, **values))])


def _text(cell: str) -> str:
    return cell.removeprefix("'")


def _number(cell: str) -> object:
    try:
        value = json.loads(cell)
    except (ValueError, RecursionError):
        return cell
    return value if type(value) in (int, float) else cell


def _write_text(value: str) -> str:
    # Keep formula-like data literal in spreadsheet programs. A bare apostrophe
    # preserves a present but empty optional description on a CSV round trip.
    if not value or value.startswith(("'", "\t", "\r", "\n")) or value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


def read_process_csv(content: bytes) -> dict:
    try:
        stream = io.StringIO(content.decode("utf-8-sig"), newline="")
        reader = csv.DictReader(stream, strict=True)
        if reader.fieldnames is None or sorted(reader.fieldnames) != sorted(FIELDS):
            raise _csv_error("csv_header")
        rows = list(reader)
    except (UnicodeError, csv.Error) as error:
        raise _csv_error("invalid_csv") from error
    if not rows:
        raise _csv_error("csv_empty")

    first = rows[0]
    steps = []
    for row in rows:
        if None in row or None in row.values():
            raise _csv_error("invalid_csv")
        if any(row[key] != first[key] for key in PROCESS_FIELDS):
            raise _csv_error("csv_context", row=len(steps) + 2)
        step = {key: _text(row[key]) for key in ("step_id", "role", "action_type", "automation_policy")}
        step.update(name=_text(row["step_name"]), processing_min=_number(row["processing_min"]),
                    waiting_min=_number(row["waiting_min"]),
                    next_steps=[_text(row["next_step_id"])] if row["next_step_id"] else [])
        if row["step_description"]:
            step["description"] = _text(row["step_description"])
        if row["error_rate"]:
            step["error_rate"] = _number(row["error_rate"])
        steps.append(step)
    process = {"process_id": _text(first["process_id"]), "name": _text(first["process_name"]),
               "monthly_volume": _number(first["monthly_volume"]), "hourly_cost_rub": _number(first["hourly_cost_rub"]),
               "steps": steps}
    if first["process_description"]:
        process["description"] = _text(first["process_description"])
    return process


def write_process_csv(process: dict) -> bytes:
    stream = io.StringIO(newline="")
    writer = csv.writer(stream)
    writer.writerow(FIELDS)
    common = [_write_text(process["process_id"]), _write_text(process["name"]),
              _write_text(process["description"]) if "description" in process else "",
              process["monthly_volume"], process["hourly_cost_rub"]]
    for step in process["steps"]:
        writer.writerow([*common, _write_text(step["step_id"]), _write_text(step["name"]),
                         _write_text(step["description"]) if "description" in step else "",
                         _write_text(step["role"]), step["action_type"], step["processing_min"],
                         step["waiting_min"], step.get("error_rate", ""), step["automation_policy"],
                         _write_text(step["next_steps"][0]) if step["next_steps"] else ""])
    return stream.getvalue().encode("utf-8-sig")
