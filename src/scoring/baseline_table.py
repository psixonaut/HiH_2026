"""Load the production scoring priors and their documented change date."""

import re
from datetime import date
from pathlib import Path

from yaml import safe_load

from src.case_data import load_process_schema
from .contract import BaselineEntry, BaselineTable


_CONFIG_DIR = Path(__file__).resolve().parents[2] / "config"


def load_baseline_table(
    *,
    config_path: Path = _CONFIG_DIR / "scoring.yaml",
    changelog_path: Path = _CONFIG_DIR / "baseline_changelog.md",
) -> BaselineTable:
    """Validate both prior maps against every supported action before serving scores."""
    rules = safe_load(config_path.read_text(encoding="utf-8"))["rules_baseline"]
    steps = load_process_schema()["properties"]["steps"]["items"]
    actions = steps["properties"]["action_type"]["enum"]
    for key in ("action_type_prior", "technology_prior"):
        values = rules.get(key)
        if not isinstance(values, dict) or set(values) != set(actions):
            raise ValueError(f"{key} must cover exactly the action types in process.schema.json")

    changelog = changelog_path.read_text(encoding="utf-8")
    dates = re.findall(r"^## (\d{4}-\d{2}-\d{2})(?=,|$)", changelog, flags=re.MULTILINE)
    if not dates:
        raise ValueError("The baseline changelog has no dated entries")

    automated = rules["already_automated"]
    return BaselineTable(
        last_changed=max(date.fromisoformat(value) for value in dates),
        by_action_type={
            action: BaselineEntry(
                score=rules["action_type_prior"][action],
                recommended_technology=rules["technology_prior"][action],
            )
            for action in actions
        },
        already_automated_roles=automated["roles"],
        max_processing_min=automated["max_processing_min"],
    )
