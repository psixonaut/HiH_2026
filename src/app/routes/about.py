from html import escape
from pathlib import Path
from string import Template

from fastapi import APIRouter
from fastapi.responses import HTMLResponse

from src.i18n import label
from src.report.diagnostics import diagnostic_thresholds


router = APIRouter()
_TEMPLATE = Template((Path(__file__).resolve().parents[1] / "templates" / "about.html").read_text(encoding="utf-8"))


@router.get("/about", response_class=HTMLResponse, include_in_schema=False)
def about() -> str:
    thresholds = diagnostic_thresholds()
    diagnostics = label("diagnosticLabels")
    values = {
        "appName": label("appName"),
        "workbench": label("workbench"),
        **label("about"),
    }
    for field, threshold in thresholds.items():
        number = threshold * 100 if field == "error_rate" else threshold
        unit = "%" if field == "error_rate" else label("minutes")
        values[field] = f"{diagnostics[field]} ≥ {number:g} {unit}".replace(".", ",")
    return _TEMPLATE.substitute({key: escape(value) for key, value in values.items()})
