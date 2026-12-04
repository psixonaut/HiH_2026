"""Apply scenario time overrides to an independent As-Is copy."""

from copy import deepcopy

from src.validate.issues import InvalidDocument
from src.validate.scenario import validate_scenario


def apply_scenario(as_is: dict, scenario: object) -> dict:
    """Apply a scenario to a validated, original As-Is process."""
    issues = validate_scenario(as_is, scenario)
    if issues:
        raise InvalidDocument(issues)

    to_be = deepcopy(as_is)
    steps = {step["step_id"]: step for step in to_be["steps"]}
    for override in scenario["step_overrides"]:
        step = steps[override["step_id"]]
        for time in ("processing", "waiting"):
            minutes = f"{time}_min"
            factor = f"{time}_factor"
            if minutes in override:
                step[minutes] = override[minutes]
            elif factor in override:
                step[minutes] *= override[factor]
    return to_be
