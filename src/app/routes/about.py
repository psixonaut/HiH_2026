from html import escape
from pathlib import Path
from string import Template

from fastapi import APIRouter
from fastapi.responses import HTMLResponse

from src.i18n import current_language, label
from src.analysis.diagnostics import diagnostic_criteria


router = APIRouter()
_TEMPLATE = Template((Path(__file__).resolve().parents[1] / "templates" / "about.html").read_text(encoding="utf-8"))


@router.get("/about", response_class=HTMLResponse, include_in_schema=False)
def about() -> str:
    language = current_language()

    def decimal(value: float) -> str:
        result = f"{value:g}"
        return result.replace(".", ",") if language == "ru" else result

    diagnostics = label("signalLabels")
    share_labels = label("signalShareLabels")
    values = {
        "appName": label("appName"),
        "workbench": label("workbench"),
        "language": language,
        "workbenchUrl": "/?lang=en" if language == "en" else "/",
        **label("about"),
    }
    for signal, rule in diagnostic_criteria().items():
        number = rule.minimum * 100 if rule.field == "error_rate" else rule.minimum
        unit = "%" if rule.field == "error_rate" else label("minutes")
        criterion = f"{diagnostics[signal]} ≥ {decimal(number)} {unit}"
        if rule.share_minimum is not None:
            share = decimal(rule.share_minimum * 100)
            criterion += f" · ≥ {share} % {share_labels[rule.share_basis]}"
        values[signal] = criterion
    return _TEMPLATE.substitute({key: escape(value) for key, value in values.items()})
