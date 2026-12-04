"""Public scoring interface shared by the workbench, mock and model-backed scorer."""

from datetime import date
from typing import Annotated, Any, Literal, Protocol, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator


Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
UnitScore = Annotated[float, Field(strict=True, ge=0, le=1, allow_inf_nan=False)]
Technology = Literal[
    "manual", "rules_api", "rpa", "classic_ml", "ocr_llm_human_review",
    "llm_assistant", "template_automation", "none",
]
ModelRole = Literal["scorer_1", "scorer_2", "arbiter"]


class ContractModel(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class ScoringConfig(ContractModel):
    """Request options plus the diagnostic signals already displayed by the app."""

    mode: Literal["auto", "rules_only"] = "auto"
    signals_by_step: dict[str, list[Text]]


class RoleStatus(ContractModel):
    state: Literal["available", "unavailable", "unchecked"]
    model_name: Text | None = None
    detail: Text | None = None


class ModelStatus(ContractModel):
    scorer_1: RoleStatus
    scorer_2: RoleStatus
    arbiter: RoleStatus


class BaselineEntry(ContractModel):
    score: UnitScore
    recommended_technology: Technology


class BaselineTable(ContractModel):
    """Configured action priors and service-step criteria for the UI."""

    last_changed: date
    by_action_type: Annotated[dict[Text, BaselineEntry], Field(min_length=1)]
    already_automated_roles: list[Text]
    max_processing_min: Annotated[float, Field(strict=True, ge=0)]


# The app already validates this JSON against the organizer's schema before scoring.
Process = dict[str, Any]
EvidenceField = Annotated[str, Field(pattern=(
    r"^(description|steps\[(0|[1-9][0-9]*)\]\."
    r"(action_type|automation_policy|processing_min|waiting_min|error_rate|role|description))$"
))]
ModelIssue = Literal["unavailable", "timeout", "invalid_output", "unverified_evidence"]


class Evidence(ContractModel):
    """Verified input citation. T26 checks the field and the quote against the snapshot."""

    field: EvidenceField
    quote: Annotated[str, Field(min_length=1)]  # Preserve original whitespace and language.
    supports: Literal["AI-suitable", "human-needed", "keep-current"]


class RawScore(ContractModel):
    """One parsed model response; evidence_quality comes from the verifier."""

    score: UnitScore
    confidence: UnitScore
    evidence_quality: UnitScore
    recommended_technology: Technology


class StepScore(ContractModel):
    """B's resolved recommendation, before A applies automation_policy or computes KPIs."""

    step_id: Annotated[str, Field(min_length=1)]
    automation_policy: Literal["allow", "human_review", "manual_only"]
    score: UnitScore
    source: Literal["models", "rules_fallback"]
    resolved_by: Literal["consensus", "arbiter", "rules_fallback"]
    rules_baseline: UnitScore  # The rules' result for this step, before A applies policy.
    raw_scores: dict[ModelRole, RawScore] = Field(default_factory=dict)
    model_issues: dict[ModelRole, ModelIssue] = Field(default_factory=dict)

    finding: Text  # A problem, an opportunity, or a reason to keep the current step.
    signals: list[Text]
    verified_evidence: Annotated[list[Evidence], Field(min_length=1)]
    recommended_technology: Technology
    rationale: Text
    limitation: Text
    effect_hypothesis: Text
    human_control: Text | None = None

    needs_human_review: bool = Field(default=False, strict=True)
    review_reason: Text | None = None
    fallback_reason: Text | None = None

    @model_validator(mode="after")
    def check_provenance(self) -> Self:
        fallback = self.source == "rules_fallback"
        if fallback != (self.resolved_by == "rules_fallback"):
            raise ValueError("source and resolved_by must describe the same scoring path")
        if fallback != (self.fallback_reason is not None):
            raise ValueError("provide a fallback_reason exactly when rules resolve the step")
        if fallback and self.score != self.rules_baseline:
            raise ValueError("a rules fallback must use the rules' result for this step")
        if self.needs_human_review != (self.review_reason is not None):
            raise ValueError("a flagged review needs a review_reason")

        if self.resolved_by == "consensus":
            if set(self.raw_scores) != {"scorer_1", "scorer_2"}:
                raise ValueError("consensus requires both independent scorer results")
            if any(raw.evidence_quality == 0 or raw.confidence == 0 for raw in self.raw_scores.values()):
                raise ValueError("consensus requires some verified evidence and weight from each scorer")
        arbiter = self.raw_scores.get("arbiter")
        if self.resolved_by == "arbiter" and (
            arbiter is None or arbiter.evidence_quality == 0 or self.score != arbiter.score
        ):
            raise ValueError("an arbiter decision must use the arbiter's evidence-backed score")
        unverified_arbiter = self.model_issues.get("arbiter") == "unverified_evidence" or (
            arbiter is not None and arbiter.evidence_quality == 0
        )
        if unverified_arbiter and not self.needs_human_review:
            raise ValueError("an arbiter with no verified evidence requires human review")
        return self


class ScoringService(Protocol):
    """The same synchronous interface for the T09 mock and the production backend."""

    def score_process(self, process: Process, cfg: ScoringConfig) -> list[StepScore]:
        """Return one result per input step in original order, preserving its exact ID."""
        ...

    def models_available(self) -> ModelStatus:
        """Report health for each role, including roles that have not been checked."""
        ...

    def get_baseline_table(self) -> BaselineTable:
        """Return the configured baseline and its last change date for disclosure."""
        ...
