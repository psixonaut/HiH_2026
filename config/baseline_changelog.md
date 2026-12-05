# Rules baseline changelog

Every AI change to `rules_baseline` in `scoring.yaml` needs an entry here, in the same commit.
Newest on top.

Template:

## YYYY-MM-DD, <agent or human>
- Changed: `<field>`: <old> -> <new>
- Reason:
- Evidence (test, case file, observed model behavior):

## 2026-12-05, Agent A (Codex)
- Changed: added `rules_baseline.already_automated.note_ru` ("уже автоматизировано"). Role, time limit and prior values stay the same.
- Reason: Q13 separates the no-change verdict from the note about evidenced automation.
- Evidence: P003 s1, s2 and s4 have the configured service role and at most one minute of active time. The Q13 verdict and API checks cover cases with and without that evidence.

## 2026-12-05, Agent A (Codex)
- Changed: copied the supplied `rules_baseline.technology_prior`, `rules_baseline.already_automated`, and `problem_detection` into the repository. The existing `rules_baseline.action_type_prior` values were retained.
- Reason: make the proposed technology defaults and diagnostic rules available for the scoring contract and subsequent integration.
- Evidence: `eval/sanity_expectations.yaml` records expected signals separately from the scoring expectations. A check against the canonical P001–P003 JSON reproduced the proposed signal lists.
- Status: configuration handoff. The deterministic core is running on its existing diagnostic configuration. T39 tracks the runtime switch, and T27 tracks the baseline scorer.

## 2026-12-05, Claude (assistant)
- Changed: added `rules_baseline.technology_prior` and `already_automated`, plus a new `problem_detection` block (new keys, no existing value changed).
- Reason: the real public examples show the case needs a technology choice per step and data-based problem detection with a valid "no problems" outcome (P003).
- Evidence: P003 s3 has 69% of active time but only 2.0 min (needs an absolute minimum); P003 s1, s2, s4 have role "Сервис" with tiny times; technology values and the example mapping come from FIELD_GUIDE.md and scenario_P001_to_be.json. Thresholds checked by hand against P001-P003: they fire on P001 s4/s5 (wait), s2 (error, heavy), P002 s4 (wait), s1/s3 (heavy), s3 (error) and not on P003.
- Status: proposed, needs human review.

## Initial version
- Author: Claude (initial draft), approved by human.
- Reason: priors follow action_type semantics (notification/rule_check/data_entry lean AI; approval/expert_judgment lean human). Hypotheses, not calibrated.
