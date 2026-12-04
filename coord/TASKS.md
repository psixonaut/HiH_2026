# TASKS

Format: `[id] title | owner | status`  (status: todo / doing / review / done)
Claim a task by setting `doing` + your name and pushing BEFORE starting work.

## Setup
- [T01] Repo skeleton (src/, tests/, config/, coord/) | A | todo
- [T02] Canonical loader for case_files/ (processes, schemas, scenario) | A | todo

## Validation
- [T03] JSON Schema validation for As-Is (P06) | A | todo
- [T04] Logical validation: unique ids, next_steps resolve, linear order (P07) | A | todo
- [T05] To-Be scenario validation (P11, P13) | A | todo

## KPI / To-Be
- [T06] KPI calculator per CALCULATION_RULES.md (P02, P08) | A | todo
- [T07] Apply To-Be scenario, idempotent factors, immutable As-Is (P03, P12, P16) | A | todo
- [T08] comparison_context: volume / rate overrides + reset (P04, P05) | A | todo

## Scoring
- [T09] Scorer interface + mock scorers (no network) | A | todo
- [T10] Small-model runners (model 1, model 2) reading config/models.yaml | A | todo
- [T11] Disagreement logic + arbiter call | A | todo
- [T12] automation_policy enforcement in code (P10, P14) | A | todo
- [T13] Report output (per-step final score, resolved_by, rationale, human_control) | A | todo

## Review / hardening (Challenger)
- [T14] Adversarial test suite (garbage model output, 30 steps, all manual_only, P003) | B | todo
- [T15] Map all TESTS_PUBLIC.md cases P01-P16 to pytest | B | todo
