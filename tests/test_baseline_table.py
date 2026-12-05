from datetime import date
from pathlib import Path

import pytest
from pydantic import ValidationError
from yaml import safe_dump, safe_load

from src.case_data import load_process_schema
from src.scoring.baseline_table import load_baseline_table


_CONFIG = Path(__file__).resolve().parents[1] / "config" / "scoring.yaml"


def test_governed_table_exposes_all_configured_priors_and_service_criteria():
    rules = safe_load(_CONFIG.read_text(encoding="utf-8"))["rules_baseline"]
    actions = load_process_schema()["properties"]["steps"]["items"]["properties"]["action_type"]["enum"]
    table = load_baseline_table()

    assert set(table.by_action_type) == set(actions)
    assert {k: v.score for k, v in table.by_action_type.items()} == rules["action_type_prior"]
    assert {k: v.recommended_technology for k, v in table.by_action_type.items()} == rules["technology_prior"]
    assert table.already_automated_roles == rules["already_automated"]["roles"]
    assert table.max_processing_min == rules["already_automated"]["max_processing_min"]


def test_date_comes_from_dated_changelog_entries(tmp_path):
    log = tmp_path / "changelog.md"
    log.write_text("## YYYY-MM-DD, template\n## 2026-11-29, A\n## 2026-12-01, B\n- demo on 2026-12-06\n")
    assert load_baseline_table(changelog_path=log).last_changed == date(2026, 12, 1)

    log.write_text("# Baseline changelog\n## YYYY-MM-DD, template\n")
    with pytest.raises(ValueError, match="no dated entries"):
        load_baseline_table(changelog_path=log)


@pytest.mark.parametrize("section", ["technology_prior", "action_type_prior"])
def test_incomplete_governed_table_fails_on_load(tmp_path, section):
    config = safe_load(_CONFIG.read_text(encoding="utf-8"))
    priors = config["rules_baseline"][section]
    priors["typo"] = priors.pop("rule_check")
    path = tmp_path / "scoring.yaml"
    path.write_text(safe_dump(config))
    with pytest.raises(ValueError, match=section):
        load_baseline_table(config_path=path)


def test_invalid_configured_score_is_rejected_by_the_public_contract(tmp_path):
    config = safe_load(_CONFIG.read_text(encoding="utf-8"))
    config["rules_baseline"]["action_type_prior"]["other"] = 1.1
    path = tmp_path / "scoring.yaml"
    path.write_text(safe_dump(config))
    with pytest.raises(ValidationError):
        load_baseline_table(config_path=path)
