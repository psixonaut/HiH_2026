import pytest

from src.analysis.classic_ml import assess_classic_ml
from src.case_data import load_example_processes
from src.report.scoring import build_scoring_report
from src.scoring.contract import Evidence, ScoringConfig, StepScore
from src.scoring.mock import MockScoringService
from src.to_be.comparison import ProcessSnapshot


WHY = "Типовые операции многочисленны, а правила не распознают устойчивые сочетания признаков."
DESCRIPTION = "Повторно классифицировать документы по размеченным примерам со сложными сочетаниями признаков."


def cited_workload(step):
    return [
        Evidence(field="steps[1].description", quote=step["description"], supports="AI-suitable"),
        Evidence(field="steps[1].processing_min", quote=str(step["processing_min"]), supports="AI-suitable"),
    ]


@pytest.mark.parametrize(("volume", "signals", "why", "mock_scenario", "accepted"), [
    (1000, ["heavy_active"], WHY, "consensus", True),
    (999, ["heavy_active"], WHY, "consensus", False),
    (1000, ["long_wait"], WHY, "consensus", False),
    (1000, ["heavy_active"], None, "consensus", False),
    (1000, ["heavy_active"], WHY, "unavailable", False),
])
def test_classic_ml_requires_each_gate(volume, signals, why, mock_scenario, accepted):
    process = load_example_processes()["P001"]
    process["monthly_volume"] = volume
    step = process["steps"][1]
    step["description"] = DESCRIPTION
    mock = MockScoringService(scenario=mock_scenario)
    result = mock.score_process(process, ScoringConfig(signals_by_step={"s2": ["heavy_active"]}))[1]
    result = result.model_copy(update={"recommended_technology": "classic_ml", "verified_evidence": cited_workload(step)})
    resolved, assessment = assess_classic_ml(process, step, result, signals, why)
    assert resolved.recommended_technology == ("classic_ml" if accepted else "ocr_llm_human_review")
    assert bool(assessment.technology_adjustment) is not accepted
    assert bool(assessment.classic_ml_cost_note) is accepted


def test_fixed_rule_check_prefers_rules_even_with_high_volume_and_verified_citations():
    process = load_example_processes()["P001"]
    process["monthly_volume"] = 10000
    step = process["steps"][1]
    step.update(action_type="rule_check", description=DESCRIPTION)
    signals = ["heavy_active"]
    result = MockScoringService().score_process(process, ScoringConfig(signals_by_step={"s2": signals}))[1]
    result = result.model_copy(update={"recommended_technology": "classic_ml", "verified_evidence": cited_workload(step)})
    resolved, assessment = assess_classic_ml(process, step, result, signals, WHY)
    assert resolved.recommended_technology == "rules_api"
    assert "явные правила" in assessment.technology_adjustment
    assert resolved.human_control == result.human_control


@pytest.mark.parametrize("cite_process_instead", [False, True])
def test_description_must_be_for_this_step_and_citation_must_match_the_trigger(cite_process_instead):
    process = load_example_processes()["P001"]
    step = process["steps"][1]
    step["description"] = process["description"] = DESCRIPTION
    signals = ["heavy_active"] if cite_process_instead else ["high_error_rate"]
    result = MockScoringService().score_process(process, ScoringConfig(signals_by_step={"s2": signals}))[1]
    evidence = cited_workload(step)
    if cite_process_instead:
        evidence[0] = evidence[0].model_copy(update={"field": "description"})
    result = result.model_copy(update={"recommended_technology": "classic_ml", "verified_evidence": evidence})
    resolved, assessment = assess_classic_ml(process, step, result, signals, WHY)
    assert resolved.recommended_technology == "ocr_llm_human_review"
    assert assessment.technology_adjustment


def test_extended_result_discloses_classic_ml_and_drops_unverifiable_evidence():
    class Proposal(StepScore):
        why_not_simpler: str

    class Scorer(MockScoringService):
        forge = False

        def score_process(self, process, cfg):
            scores = super().score_process(process, cfg)
            data = scores[1].model_dump()
            data["verified_evidence"] = cited_workload(process["steps"][1])
            if self.forge:
                data["verified_evidence"] = [
                    {"field": "steps[1].processing_min", "quote": "999", "supports": "AI-suitable"},
                    {"field": "steps[1].automation_policy", "quote": process["steps"][1]["automation_policy"],
                     "supports": "human-needed"},
                ]
            data.update(recommended_technology="classic_ml", why_not_simpler=WHY)
            scores[1] = Proposal.model_validate(data)
            return scores

    scorer = Scorer()
    process = load_example_processes()["P001"]
    process["steps"][1]["description"] = DESCRIPTION
    snapshot = ProcessSnapshot.capture(process)
    accepted = build_scoring_report(snapshot, scorer).steps[1]
    assert accepted.verdict == "ml_model"
    assert accepted.why_not_simpler == WHY
    assert accepted.suggested_ai_tool is None
    scorer.forge = True
    rejected = build_scoring_report(snapshot, scorer).steps[1]
    assert rejected.recommended_technology == "ocr_llm_human_review"
    assert rejected.technology_adjustment
    assert [citation.field for citation in rejected.verified_evidence] == ["steps[1].automation_policy"]
