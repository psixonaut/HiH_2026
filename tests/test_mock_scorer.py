import re
import socket
from copy import deepcopy
from decimal import Decimal

import pytest

from src.case_data import load_example_processes
from src.report.diagnostics import diagnose_process
from src.scoring.contract import BaselineTable, ModelStatus, ScoringConfig, StepScore
from src.scoring.mock import MockScoringService
from src.to_be.comparison import ProcessSnapshot


@pytest.fixture(autouse=True)
def forbid_network(monkeypatch):
    def fail(*args, **kwargs):
        pytest.fail("The mock attempted to use the network")

    monkeypatch.setattr(socket.socket, "connect", fail)
    monkeypatch.setattr(socket.socket, "connect_ex", fail)
    monkeypatch.setattr(socket, "getaddrinfo", fail)


def new_process(size):
    ids = [f" Шаг №{i}/журнал " for i in range(size)]
    return {
        "process_id": f"вход-{size}", "name": "Журнал", "monthly_volume": 1, "hourly_cost_rub": 0,
        "steps": [
            {
                "step_id": step_id, "name": f"Сверка записи {i}", "role": "Оператор",
                "action_type": "rule_check", "automation_policy": "allow",
                "processing_min": i, "waiting_min": 0, "next_steps": ids[i + 1:i + 2],
            }
            for i, step_id in enumerate(ids)
        ],
    }


def assert_evidence_matches(process, step_index, evidence):
    if evidence.field == "description":
        value = process["description"]
    else:
        match = re.fullmatch(r"steps\[(\d+)\]\.(\w+)", evidence.field)
        assert match and int(match.group(1)) == step_index
        value = process["steps"][step_index][match.group(2)]
    if isinstance(value, str):
        assert evidence.quote in value
    else:
        assert Decimal(evidence.quote) == Decimal(str(value))


@pytest.mark.parametrize("size", [1, 30])
def test_new_process_has_ordered_repeatable_results_and_real_quotes(size):
    process = ProcessSnapshot.capture(new_process(size)).read()
    before = deepcopy(process)
    cfg = ScoringConfig(signals_by_step=diagnose_process(process).signals_by_step)
    service = MockScoringService()
    results = service.score_process(process, cfg)
    assert results == service.score_process(process, cfg)
    assert process == before
    assert [r.step_id for r in results] == [s["step_id"] for s in process["steps"]]
    for i, result in enumerate(results):
        assert StepScore.model_validate_json(result.model_dump_json()) == result
        assert result.signals == cfg.signals_by_step.get(result.step_id, [])
        assert "тестов" in result.rationale.lower()
        for citation in result.verified_evidence:
            assert_evidence_matches(process, i, citation)


@pytest.mark.parametrize(("scenario", "resolution", "review"), [
    ("consensus", "consensus", False), ("arbiter", "arbiter", False),
    ("review", "arbiter", True), ("unavailable", "rules_fallback", False),
])
def test_each_scenario_exposes_the_expected_model_provenance(scenario, resolution, review):
    process = new_process(1)
    cfg = ScoringConfig(signals_by_step={})
    service = MockScoringService(scenario=scenario)
    result, = service.score_process(process, cfg)
    assert result.resolved_by == resolution
    assert result.needs_human_review == review
    assert bool(result.review_reason) == review
    assert "тестов" in result.rationale.lower()
    if scenario == "unavailable":
        assert result.source == "rules_fallback"
        assert result.raw_scores == {} and result.fallback_reason
        assert result.model_issues == dict.fromkeys(("scorer_1", "scorer_2", "arbiter"), "unavailable")
    else:
        assert result.source == "models"
        assert {"scorer_1", "scorer_2"} <= result.raw_scores.keys()
        if resolution == "arbiter":
            assert result.score == result.raw_scores["arbiter"].score

    health = service.models_available()
    assert isinstance(health, ModelStatus)
    for role in (health.scorer_1, health.scorer_2, health.arbiter):
        assert role.state == ("unavailable" if scenario == "unavailable" else "available")
        assert role.detail and "тестов" in role.detail.lower()


@pytest.mark.parametrize("scenario", ["consensus", "arbiter", "review", "unavailable"])
def test_rules_only_request_skips_all_simulated_model_votes(scenario):
    cfg = ScoringConfig(mode="rules_only", signals_by_step={})
    result, = MockScoringService(scenario=scenario).score_process(new_process(1), cfg)
    assert result.source == result.resolved_by == "rules_fallback"
    assert result.raw_scores == {} and result.score == result.rules_baseline
    assert result.model_issues == {}


def test_mock_report_uses_verified_quotes_and_measured_quality(monkeypatch):
    proposed = [
        {"field": "steps[0].processing_min", "quote": "0.0", "supports": "keep-current"},
        {"field": "steps[0].waiting_min", "quote": "450", "supports": "AI-suitable"},
    ]
    monkeypatch.setattr("src.scoring.mock._step_evidence", lambda *args: proposed)
    result, = MockScoringService("arbiter").score_process(new_process(1), ScoringConfig(signals_by_step={}))
    assert [citation.quote for citation in result.verified_evidence] == ["0.0"]
    assert {vote.evidence_quality for vote in result.raw_scores.values()} == {0.5}


def test_public_cases_show_unchanged_service_steps_and_human_control():
    cases = load_example_processes()
    service = MockScoringService()
    optimized = cases["P003"]
    cfg = ScoringConfig(signals_by_step=diagnose_process(optimized).signals_by_step)
    for step, result in zip(optimized["steps"], service.score_process(optimized, cfg), strict=True):
        assert not result.signals
        assert result.recommended_technology in {"manual", "none"}
        if step["role"] == "Сервис":
            assert result.recommended_technology == "none"

    process = cases["P001"]
    cfg = ScoringConfig(signals_by_step=diagnose_process(process).signals_by_step)
    document_step = next(r for r in service.score_process(process, cfg) if r.step_id == "s2")
    assert document_step.recommended_technology not in {"manual", "none"}
    assert document_step.human_control
    assert any(e.quote == "human_review" and e.supports == "human-needed" for e in document_step.verified_evidence)


def test_custom_baseline_returns_independent_copies_and_drives_the_rule_score():
    table = BaselineTable.model_validate({
        "last_changed": "2026-12-05", "already_automated_roles": [], "max_processing_min": 0,
        "by_action_type": {
            "rule_check": {"score": 0.83, "recommended_technology": "rules_api"},
            "other": {"score": 0.6, "recommended_technology": "none"},
        },
    })
    service = MockScoringService(baseline_table=table)
    exposed = service.get_baseline_table()
    assert exposed == table
    exposed.by_action_type["rule_check"].score = 0.2
    assert service.get_baseline_table() == table
    process = new_process(1)
    step_id = process["steps"][0]["step_id"]
    cfg = ScoringConfig(mode="rules_only", signals_by_step={step_id: ["processing_min"]})
    result, = service.score_process(process, cfg)
    assert result.rules_baseline == result.score == 0.83
