# TASKS

Format: `[id] title | owner | status`  (status: todo / doing / review / done)
Claim a task by setting `doing` + your name and pushing BEFORE starting work.

## Setup
- [T01] Repo skeleton (src/, tests/, config/, coord/) | Agent A (Codex) | review
- [T02] Canonical loader for case_files/ (processes, schemas, scenario) | Agent A (Codex) | review

## Validation
- [T03] JSON Schema validation for As-Is (P06) | Agent A (Codex) | review
- [T04] Logical validation: unique ids, next_steps resolve, linear order (P07) | Agent A (Codex) | review
- [T05] To-Be scenario validation (P11, P13) | Agent A (Codex) | review

## KPI / To-Be
- [T06] KPI calculator per CALCULATION_RULES.md (P02, P08) | Agent A (Codex) | review
- [T07] Apply To-Be scenario, idempotent factors, immutable As-Is (P03, P12, P16) | Agent A (Codex) | review
- [T08] comparison_context: volume / rate overrides + reset (P04, P05) | Agent A (Codex) | review

## Scoring
- [T09] Scorer interface + mock scorers (no network) | A | todo
- [T10] Small-model runners (model 1, model 2) reading config/models.yaml | A | todo
- [T11] Evidence-weighted aggregation, disagreement logic + arbiter call | A | todo
- [T12] automation_policy enforcement in code (P10, P14) | A | todo
- [T13] Report output (per-step final score, resolved_by, rationale, human_control) | A | todo
- [T26] Evidence verifier: field exists, exact-substring check, evidence_quality | A | todo
- [T27] Rules baseline scorer from config table | A | todo

## Review / hardening (Challenger)
- [T14] Adversarial test suite (garbage model output, 30 steps, all manual_only, P003) | B | todo
- [T15] Map all TESTS_PUBLIC.md cases P01-P16 to pytest | B | todo
- [T29] Adversarial tests: fabricated quotes, missing fields, zero-evidence scorer | B | todo

## Web app
- [T16] FastAPI skeleton, `uvicorn` run command, requirements.txt, README run instructions | Agent A (Codex) | review
- [T17] API: upload + validate process (errors in plain language) | Agent A (Codex) | review
- [T18] UI: As-Is linear graph visualization from input data | Agent A (Codex) | review
- [T19-core] UI: per-step signals and "no problems" state (P09) | Agent A (Codex) | review
- [T19] UI: per-step AI scores and rationale | A | todo
- [T20] UI: To-Be builder, technology + justification, human_control display (P10, P14, P15) | Agent A (Codex) | review
- [T28] UI: highlight verified evidence on input fields per step | A | todo
- [T21] UI: As-Is vs To-Be comparison + KPI panel | Agent A (Codex) | review
- [T22] UI: edit params (value or factor), volume/rate, banner, Reset (P04, P05, P11, P12, P16) | Agent A (Codex) | review
- [T19] UI: per-step scores, rationale, signals, "no problems" state (P09) | A | todo
- [T20] UI: To-Be builder, technology + justification, human_control display (P10, P14, P15) | Agent A (Codex) | review
- [T28] UI: highlight verified evidence on input fields per step | A | todo
- [T21] UI: As-Is vs To-Be comparison + KPI panel | Agent A (Codex) | review
- [T22] UI: edit params (value or factor), volume/rate, banner, Reset (P04, P05, P11, P12, P16) | A | todo
- [T23] Rules-based fallback scorer + model-server health check (app works with models off) | A | todo
- [T24] API tests (TestClient) + browser smoke-test checklist | B | todo
- [T25] "About" page disclosing thresholds and algorithm | B | todo
- [T30-core] i18n: src/app/i18n/ru.json and shared Russian UI messages | A | todo
- [T30] Russian model rationale prompts and untranslated evidence quotes | A | todo
- [T31] Enforce 0.3 floor for human_review + show raw vs floored score in UI | A | todo
- [T32] Baseline table view in UI + changelog check (CI or review checklist) | B | todo
- [T33] Verify proposed models (availability, memory, speed, Russian rationale quality, valid JSON rate) on P001-P003; report in HANDOFF.md, propose changes to models.yaml | B | todo
