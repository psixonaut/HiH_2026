import pytest

from src.analysis.classic_ml import assess_classic_ml
from src.case_data import load_example_processes
from src.report.scoring import build_scoring_report
from src.scoring.contract import ScoringConfig, StepScore
from src.scoring.mock import MockScoringService
from src.to_be.comparison import ProcessSnapshot


WHY = "Типовые операции многочисленны, а правила не распознают устойчивые сочетания признаков."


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
    mock = MockScoringService(scenario=mock_scenario)
    result = mock.score_process(process, ScoringConfig(signals_by_step={"s2": ["heavy_active"]}))[1]
    result = result.model_copy(update={"recommended_technology": "classic_ml"})
    resolved, assessment = assess_classic_ml(process, step, result, signals, why)
    assert resolved.recommended_technology == ("classic_ml" if accepted else "ocr_llm_human_review")
    assert bool(assessment.technology_adjustment) is not accepted
    assert bool(assessment.classic_ml_cost_note) is accepted


def test_extended_result_discloses_classic_ml_and_drops_unverifiable_evidence():
    class Proposal(StepScore):
        why_not_simpler: str

    class Scorer(MockScoringService):
        forge = False

        def score_process(self, process, cfg):
            scores = super().score_process(process, cfg)
            data = scores[1].model_dump()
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
    snapshot = ProcessSnapshot.capture(load_example_processes()["P001"])
    accepted = build_scoring_report(snapshot, scorer).steps[1]
    assert accepted.verdict == "ml_model"
    assert accepted.why_not_simpler == WHY
    assert accepted.suggested_ai_tool is None
    scorer.forge = True
    rejected = build_scoring_report(snapshot, scorer).steps[1]
    assert rejected.recommended_technology == "ocr_llm_human_review"
    assert rejected.technology_adjustment
    assert [citation.field for citation in rejected.verified_evidence] == ["steps[1].automation_policy"]
