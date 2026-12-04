import pytest
from pydantic import ValidationError

from src.case_data import load_example_processes
from src.report.diagnostics import diagnose_process
from src.scoring.contract import BaselineTable, ModelStatus, ScoringConfig
from src.to_be.comparison import ProcessSnapshot


def test_request_carries_the_apps_sparse_signals():
    signals = {"вход-42": ["waiting_min"]}
    assert ScoringConfig(signals_by_step=signals).model_dump() == {
        "mode": "auto",
        "signals_by_step": signals,
    }
    assert ScoringConfig(mode="rules_only", signals_by_step={}).signals_by_step == {}


def test_workbench_can_pass_its_existing_signals_for_every_public_process():
    for process in load_example_processes().values():
        snapshot = ProcessSnapshot.capture(process)
        signals = diagnose_process(snapshot.read()).signals_by_step
        assert ScoringConfig(signals_by_step=signals).signals_by_step == signals


@pytest.mark.parametrize("options", [
    {},
    {"signals_by_step": {"шаг": [" "]}},
    {"signals_by_step": {}, "mode": "models_required"},
    {"signals_by_step": {}, "temperature": 0.1},
])
def test_request_rejects_missing_signals_or_unsupported_options(options):
    with pytest.raises(ValidationError):
        ScoringConfig.model_validate(options)


def test_health_distinguishes_unchecked_from_unavailable_for_each_role():
    roles = {
        "scorer_1": {"state": "available", "model_name": "local-model"},
        "scorer_2": {"state": "unavailable", "detail": "Сервер недоступен"},
        "arbiter": {"state": "unchecked"},
    }
    health = ModelStatus.model_validate(roles)
    assert health.model_dump(exclude_none=True) == roles
    with pytest.raises(ValidationError):
        ModelStatus.model_validate({"scorer_1": roles["scorer_1"]})


@pytest.fixture
def baseline():
    return {
        "last_changed": "2026-12-05",
        "by_action_type": {"notification": {"score": 0.1, "recommended_technology": "none"}},
        "already_automated_roles": ["Сервис"],
        "max_processing_min": 1.0,
    }


def test_baseline_table_exposes_date_prior_and_service_criteria(baseline):
    table = BaselineTable.model_validate(baseline)
    assert table.model_dump(mode="json") == baseline


@pytest.mark.parametrize("overrides", [
    {"by_action_type": {}},
    {"by_action_type": {"other": {"score": 1.1, "recommended_technology": "manual"}}},
    {"by_action_type": {"other": {"score": "0.5", "recommended_technology": "manual"}}},
    {"by_action_type": {"other": {"score": 1, "recommended_technology": "unknown"}}},
    {"max_processing_min": -1},
    {"max_processing_min": float("inf")},
])
def test_baseline_table_rejects_invalid_entries_and_limits(baseline, overrides):
    with pytest.raises(ValidationError):
        BaselineTable.model_validate(baseline | overrides)
