"""Verify a scorer's citations against the original, validated As-Is process."""

import logging
import re
from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path

from pydantic import ValidationError
from yaml import safe_load

from .contract import Evidence, Process


_LOG = logging.getLogger(__name__)
_CONFIG = Path(__file__).resolve().parents[2] / "config" / "scoring.yaml"
_ALLOWED_FIELDS = frozenset(safe_load(_CONFIG.read_text(encoding="utf-8"))["evidence"]["allowed_fields"])
_DECIMAL = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?")


@dataclass
class EvidenceCheck:
    verified_evidence: list[Evidence]
    total: int

    @property
    def evidence_quality(self) -> float:
        return len(self.verified_evidence) / self.total if self.total else 0.0


def _rejection_reason(citation: Evidence, process: Process, index: int) -> str | None:
    if citation.field == "description":
        owner = process
        field = "description"
    else:
        step_path, _, field = citation.field.partition(".")
        if step_path != f"steps[{index}]":
            return "wrong_step"
        owner = process["steps"][index]
    if field not in _ALLOWED_FIELDS:
        return "field_not_allowed"
    if field not in owner:
        return "missing_field"

    quote = citation.quote
    value = owner[field]
    if not quote.strip():
        return "blank_quote"
    if field in {"processing_min", "waiting_min", "error_rate"}:
        number = quote.strip()
        if _DECIMAL.fullmatch(number):
            try:
                if Decimal(number) == Decimal(str(value)):
                    return None
            except InvalidOperation:
                pass
        return "number_mismatch"
    if field in {"action_type", "automation_policy"}:
        return None if quote == value else "value_mismatch"
    return None if quote in value else "text_mismatch"


def verify_evidence(process: Process, step_id: str, citations: Sequence[object]) -> EvidenceCheck:
    """Keep matching citations in input order. Malformed entries count toward the total.

    The caller supplies the target step ID from the process being scored. A missing
    target or a malformed outer array is a caller/response error, not an empty vote.
    """
    index = next((i for i, step in enumerate(process["steps"]) if step["step_id"] == step_id), None)
    if index is None:
        raise ValueError(f"Unknown evidence target step: {step_id!r}")
    if not isinstance(citations, Sequence) or isinstance(citations, (str, bytes, bytearray)):
        raise TypeError("citations must be an array")

    verified = []
    for position, item in enumerate(citations):
        data = item.model_dump() if isinstance(item, Evidence) else item
        try:
            citation = Evidence.model_validate(data, strict=True)
        except ValidationError:
            reason = "invalid_citation"
        else:
            reason = _rejection_reason(citation, process, index)
            if reason is None:
                verified.append(citation)
                continue
        _LOG.warning("Dropped citation %d for step %r: %s", position, step_id, reason)
    return EvidenceCheck(verified, len(citations))
