"""Refine the rules recommendation when the input is already text."""

import re

from src.i18n import label
from src.scoring.contract import StepScore


_TEXT = re.compile(r"\b(?:текст\w*|texts?)\b", re.IGNORECASE)
_CATEGORIZATION = re.compile(r"\b(?:категориз\w*|классифиц\w*|классификац\w*|categori[sz]\w*|classif\w*)\b", re.IGNORECASE)
_VISUAL_INPUT = re.compile(r"\b(?:скан\w*|фото\w*|изображени\w*|рукопис\w*|scan\w*|image\w*|photo\w*|handwrit\w*|ocr|pdf)\b", re.IGNORECASE)


def refine_text_categorization(step: dict, result: StepScore) -> StepScore:
    if (result.source != "rules_fallback" or result.recommended_technology != "ocr_llm_human_review"
            or step["action_type"] != "document_analysis" or step["automation_policy"] == "manual_only"):
        return result

    description = step.get("description", "")
    context = f"{step['name']} {description}"
    has_text_evidence = any(
        citation.field.startswith("steps[") and citation.field.endswith(".description")
        and _TEXT.search(citation.quote) for citation in result.verified_evidence
    )
    if not (has_text_evidence and _CATEGORIZATION.search(context)) or _VISUAL_INPUT.search(context):
        return result

    control = result.human_control
    if step["automation_policy"] == "human_review":
        control = label("textCategorizationControl").format(role=step["role"])
    return result.model_copy(update={
        "recommended_technology": "llm_assistant",
        "rationale": label("textCategorizationRationale"),
        "limitation": label("textCategorizationLimitation"),
        "effect_hypothesis": label("textCategorizationEffect"),
        "human_control": control,
    })
