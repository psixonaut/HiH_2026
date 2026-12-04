# TASKS

Format: `[id] title | owner | status`  (status: todo / doing / review / done)
Owners: **A** = full-stack engineer (app, API, validation, KPI, To-Be, constraints, i18n). **B** = AI engineer (scoring pipeline, models, prompts, evidence, evaluation).
Claim a task by setting `doing` and pushing BEFORE starting work. Only claim tasks in your own area unless the human reassigns.

## Phase 0: contract and skeleton (parallel)
- [T37] Reconcile task status and hand off the current core to Agent B | A (Codex) | doing
- [T00] `src/scoring/contract.py` (StepScore, ScoringConfig, ModelStatus, public API) + draft for A to approve | B | todo
- [T01] Repo skeleton (src/, tests/, config/, coord/), requirements.txt | A | todo
- [T02] Canonical loader for case_files/ (processes, schemas, scenario) | A | todo
- [T09] Mock scorer implementing the contract (no network), shipped early so A is not blocked | B | todo

## A: validation, KPI, To-Be, constraints
- [T03] JSON Schema validation for As-Is (P06) | A | todo
- [T04] Logical validation: unique ids, next_steps resolve, linear order (P07) | A | todo
- [T05] To-Be scenario validation (P11, P13) | A | todo
- [T06] KPI calculator per CALCULATION_RULES.md (P02, P08) | A | todo
- [T07] Apply To-Be scenario, idempotent factors, immutable As-Is (P03, P12, P16) | A | todo
- [T08] comparison_context: volume / rate overrides + reset (P04, P05) | A | todo
- [T12] automation_policy enforcement in code, applied after StepScore (P10, P14) | A | todo
- [T31] Enforce 0.3 floor for human_review + keep raw and floored score | A | todo
- [T13] Report output (per-step final score, resolved_by, rationale, human_control) | A | todo
- [T15] Map all TESTS_PUBLIC.md cases P01-P16 to pytest | A | todo

## A: web app (backend + frontend)
- [T16] FastAPI skeleton, `uvicorn` run command, README run instructions | A | todo
- [T17] API: upload + validate process (errors in plain language) | A | todo
- [T18] UI: As-Is linear graph visualization from input data | A | todo
- [T36] API: `/api/score` calling `score_process`, progress/background handling, model health indicator | A | todo
- [T19] UI: per-step scores, rationale, signals, "no problems" state (P09) | A | todo
- [T28] UI: highlight verified evidence on input fields per step | A | todo
- [T20] UI: To-Be builder, technology + justification, human_control display (P10, P14, P15) | A | todo
- [T21] UI: As-Is vs To-Be comparison + KPI panel | A | todo
- [T22] UI: edit params (value or factor), volume/rate, banner, Reset (P04, P05, P11, P12, P16) | A | todo
- [T23] App behavior when models are down: show `rules_fallback` label, never crash | A | todo
- [T30] i18n: `src/app/i18n/ru.json`, all UI strings via keys | A | todo
- [T32] UI: baseline table view with date of last change | A | todo
- [T25] "About" page disclosing thresholds and algorithm (reads config) | A | todo
- [T24] API tests (TestClient) + browser smoke-test checklist | A | todo

## B: AI pipeline
- [T26] Evidence verifier: field exists, exact-substring check, evidence_quality | B | todo
- [T27] Rules baseline scorer from config table (also the fallback scorer) | B | todo
- [T10] Small-model runners (scorer_1, scorer_2) via LM Studio, reading config/models.yaml | B | todo
- [T34] Prompts (rationales in Russian, evidence quotes untranslated), JSON output, `<think>` stripping, retries | B | todo
- [T11] Evidence-weighted aggregation, disagreement logic + arbiter (two-pass) | B | todo
- [T14] Adversarial tests for scoring: garbage model output, timeouts, zero-evidence scorer | B | todo
- [T29] Adversarial tests: fabricated quotes, missing fields, quotes in wrong language | B | todo
- [T33] Verify proposed models (Gemma 4 12B as arbiter vs Qwen3.5-9B): availability, memory, speed on the M3 Air, Russian rationale quality, valid JSON rate; report in HANDOFF.md, propose changes to models.yaml | B | todo
- [T35] `eval/` script: run pipeline on P001-P003, report agreement rate, arbiter rate, JSON validity, latency | B | todo

## Integration (both)
- [T37] Swap mock for real scorer; end-to-end run on P001-P003 in the browser | A+B | todo
