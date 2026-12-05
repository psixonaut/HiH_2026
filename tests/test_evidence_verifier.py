import logging
from copy import deepcopy

import pytest

from src.case_data import load_example_processes
from src.scoring.contract import Evidence
from src.scoring.evidence import verify_evidence


@pytest.fixture
def process():
    return load_example_processes()["P001"]


def citation(field, quote):
    return {"field": field, "quote": quote, "supports": "human-needed"}


def test_mixed_model_citations_keep_only_exact_evidence_in_input_order(process, caplog):
    step = process["steps"][1]
    step["step_id"] = " Журнал/шаг-2 "
    process["steps"][0]["next_steps"] = [step["step_id"]]
    original = deepcopy(process)
    root_quote = citation("description", "не отражает фактические регламенты")
    step_quote = Evidence(**citation("steps[1].description", " и содержания документов; "))
    minutes = citation("steps[1].processing_min", "18.00")
    invented_quote = "придуманный текст модели"
    batch = [root_quote, citation("steps[1].description", invented_quote), step_quote, {}, minutes]

    with caplog.at_level(logging.WARNING, logger="src.scoring.evidence"):
        report = verify_evidence(process, step["step_id"], batch)

    assert report.verified_evidence == [Evidence(**root_quote), step_quote, Evidence(**minutes)]
    assert report.total == 5
    assert report.evidence_quality == 3 / 5
    warnings = [r for r in caplog.records if r.name == "src.scoring.evidence" and r.levelno >= logging.WARNING]
    assert len(warnings) == 2
    assert invented_quote not in caplog.text
    assert process == original


@pytest.mark.parametrize(("field", "quote"), [
    ("steps[1].processing_min", "18"),
    ("steps[1].waiting_min", "4e1"),
    ("steps[1].error_rate", "0.0800"),
    ("steps[1].role", "Специалист"),
    ("steps[1].description", "полноты и содержания"),
    ("steps[1].action_type", "document_analysis"),
    ("steps[1].automation_policy", "human_review"),
])
def test_exact_field_and_equivalent_numeric_values_are_accepted(process, field, quote):
    item = citation(field, quote)
    report = verify_evidence(process, "s2", [item])
    assert report.verified_evidence == [Evidence(**item)]
    assert report.evidence_quality == 1


@pytest.mark.parametrize("item", [
    citation("steps[0].role", "Оператор"),  # True about a different step.
    citation("steps[9].description", "Проверка"),
    citation("steps[-1].description", "Проверка"),
    citation("steps[1].name", "Проверка комплекта документов"),
    citation("monthly_volume", "1000"),
    citation("steps[1].automation_policy", "review"),
    citation("steps[1].action_type", "document"),
    citation("steps[1].description", "проверка полноты"),
    citation("steps[1].description", "Document completeness check"),
    citation("steps[1].error_rate", "0.08000000000000000001"),
    citation("steps[1].processing_min", "8"),
    citation("steps[1].processing_min", "18 минут"),
    citation("steps[1].waiting_min", "Infinity"),
    citation("steps[1].error_rate", "NaN"),
    citation("steps[1].role", ""),
    citation("steps[1].description", " "),
    citation("steps[1].processing_min", 18),
    citation("steps[1].role", "Специалист") | {"supports": "other"},
    {"field": "steps[1].role"},
    None,
])
def test_invalid_or_unrelated_citation_stays_in_denominator(process, item):
    report = verify_evidence(process, "s2", [item])
    assert report.total == 1
    assert report.evidence_quality == 0
    assert report.verified_evidence == []


def test_optional_fields_must_exist_in_the_exact_location(process):
    del process["description"], process["steps"][1]["description"], process["steps"][1]["error_rate"]
    missing = [citation("description", "Учебный"),
               citation("steps[1].description", "Проверка"),
               citation("steps[1].error_rate", "0")]
    report = verify_evidence(process, "s2", missing)
    assert report.total == 3
    assert report.verified_evidence == []
    assert report.evidence_quality == 0


def test_identical_values_do_not_authorize_another_steps_path(process):
    process["steps"][0]["role"] = process["steps"][1]["role"]
    report = verify_evidence(process, "s2", [citation("steps[0].role", "Специалист")])
    assert report.verified_evidence == []


def test_observed_zero_error_rate_is_distinct_from_a_missing_rate(process):
    process["steps"][1]["error_rate"] = 0
    item = citation("steps[1].error_rate", "0.00")
    report = verify_evidence(process, "s2", [item])
    assert report.verified_evidence == [Evidence(**item)]


def test_empty_batch_has_zero_quality(process):
    report = verify_evidence(process, "s2", [])
    assert report.total == 0
    assert report.verified_evidence == []
    assert report.evidence_quality == 0


def test_role_is_free_text_and_preserves_exact_unicode(process):
    process["steps"][1]["role"] = "Ведущий специалист  отдела"
    quote = citation("steps[1].role", "специалист  отдела")
    changed = citation("steps[1].role", "Специалист отдела")
    result = verify_evidence(process, "s2", [quote, changed])
    assert result.verified_evidence == [Evidence(**quote)]
    assert result.evidence_quality == 0.5


@pytest.mark.parametrize("bad_batch", [None, "цитата", {"field": "description"}])
def test_malformed_outer_response_cannot_be_treated_as_an_empty_vote(process, bad_batch):
    with pytest.raises(TypeError):
        verify_evidence(process, "s2", bad_batch)


def test_unknown_target_step_cannot_even_use_a_process_citation(process):
    with pytest.raises(ValueError):
        verify_evidence(process, " s2 ", [citation("description", "Учебный")])
