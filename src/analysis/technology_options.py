"""Adapt optional T87 proposals without changing the shared scorer contract."""

import logging
from pathlib import Path

from pydantic import AliasChoices, BaseModel, Field, ValidationError
from yaml import safe_load

from src.scoring.contract import Evidence, ModelRole, StepScore, Technology, Text
from src.scoring.evidence import verify_evidence


_PATH = Path(__file__).resolve().parents[2] / "config" / "scoring.yaml"
_CONFIG = safe_load(_PATH.read_text(encoding="utf-8"))
PRIOR = _CONFIG["rules_baseline"]["technology_prior"]
KEEP_CONTROL = _CONFIG["technology_mismatch"]["keep_human_control_if_either_requires"]
logger = logging.getLogger(__name__)


class TechnologyOption(BaseModel):
    scorer: ModelRole
    technology: Technology = Field(validation_alias=AliasChoices("technology", "recommended_technology"))
    reason: Text
    verified_evidence: list[Evidence] = Field(validation_alias=AliasChoices("verified_evidence", "evidence"))
    human_control: Text | None = None
    why_not_simpler: Text | None = None


def technology_options(process: dict, step: dict, raw: StepScore) -> list[TechnologyOption]:
    if step["automation_policy"] == "manual_only" or getattr(raw, "needs_user_decision", False) is not True:
        return []
    proposals = getattr(raw, "technology_options", None)
    if not isinstance(proposals, (list, tuple)):
        return []
    options = {}
    for candidate in proposals:
        try:
            option = TechnologyOption.model_validate(candidate, from_attributes=True)
        except ValidationError:
            logger.warning("Dropped malformed technology option")
            continue
        evidence = verify_evidence(process, step["step_id"], option.verified_evidence).verified_evidence
        if evidence:
            options.setdefault(option.scorer, option.model_copy(update={"verified_evidence": evidence}))
    return list(options.values())
