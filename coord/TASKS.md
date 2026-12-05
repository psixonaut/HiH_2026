# TASKS

Format: `[id] title | owner | status`  (status: todo / doing / review / done)
Owners: **A** = full-stack engineer (app, API, validation, KPI, To-Be, constraints, i18n). **B** = AI engineer (scoring pipeline, models, prompts, evidence, evaluation).
Claim a regular task by setting `doing` and pushing before starting work. Only claim tasks in your own area unless the human reassigns. Use `main` for the shared handoffs, as specified in `AGENTS.md`.

## Phase 0: contract and skeleton (parallel)
- [T38] Reconcile task status and hand off the current core to Agent B | A (Codex) | done
- [T40] Install the revised project instructions and handoff files on main | A (Codex) | done
- [T41] Align project rules with the Alfa-Bank participant brief | A (Codex) | done
- [T00] `src/scoring/contract.py` (StepScore, ScoringConfig, ModelStatus, public API) + draft for A to approve | B (Codex) | review
- [T01] Repo skeleton (src/, tests/, config/, coord/), requirements.txt | A | done
- [T02] Canonical loader for case_files/ (processes, schemas, scenario) | A | done
- [T09] Mock scorer implementing the contract (no network), shipped early so A is not blocked | B (Codex) | review

## A: validation, KPI, To-Be, constraints
- [T03] JSON Schema validation for As-Is (P06) | A | done
- [T04] Logical validation: unique ids, next_steps resolve, linear order (P07) | A | done
- [T05] To-Be scenario validation (P11, P13) | A | done
- [T06] KPI calculator per CALCULATION_RULES.md (P02, P08) | A | done
- [T07] Apply To-Be scenario, idempotent factors, immutable As-Is (P03, P12, P16) | A | done
- [T08] comparison_context: volume / rate overrides + reset (P04, P05) | A | done
- [T12] Apply automation_policy to StepScore (To-Be scenario restrictions already on main) | A (Codex) | review
- [T31] Enforce 0.3 floor for human_review + keep raw and floored score | A (Codex) | review
- [T13] Report output (per-step final score, resolved_by, rationale, human_control) | A (Codex) | review
- [T15] Map all TESTS_PUBLIC.md cases P01-P16 to pytest and browser checks | A | done
- [T39] Wire proposed problem detection from config/scoring.yaml into the app and disclose the rule criteria (see QUESTIONS.md #7) | A | todo

## A: web app (backend + frontend)
- [T16] FastAPI skeleton, `uvicorn` run command, README run instructions | A | done
- [T17] API: upload + validate process (errors in plain language) | A | done
- [T18] UI: As-Is linear graph visualization from input data | A | done
- [T36] API: `/api/score` calling `score_process`, progress/background handling, model health indicator | A (Codex) | review
- [T19] UI: per-step analysis and recommendations with signals, rationale, risks, and effect assumptions (core diagnostic signals and P09 state already on main) | A (Codex) | review
- [T28] UI: highlight verified evidence on input fields per step | A | todo
- [T20] UI: manual To-Be builder, technology + justification, human_control display (P10, P14, P15) | A | done
- [T21] UI: As-Is vs To-Be comparison + KPI panel | A | done
- [T22] UI: edit params (value or factor), volume/rate, banner, Reset (P04, P05, P11, P12, P16) | A | done
- [T23] App behavior when models are down: show `rules_fallback` label, never crash | A (Codex) | review
- [T30] i18n: `src/app/i18n/ru.json`, current core UI strings and validation messages via keys | A | done
- [T32] UI: baseline table view with date of last change | A | todo
- [T25] "About" page disclosing scoring thresholds and algorithm (diagnostic disclosure already on main) | A | todo
- [T24] Core API tests (TestClient) + browser smoke-test checklist | A | done
- [T51] [P0] Workbench opening state, sample import, and process stickers | A (Codex) | review

## B: AI pipeline
- [T26] Evidence verifier: field exists, exact-substring check, evidence_quality | B (Codex) | doing
- [T27] Rules baseline scorer from config table (also the fallback scorer) | B | todo
- [T10] Small-model runners (scorer_1, scorer_2) via LM Studio, reading config/models.yaml | B | todo
- [T34] Prompts (rationales in Russian, evidence quotes untranslated), JSON output, `<think>` stripping, retries | B | todo
- [T11] Evidence-weighted aggregation, disagreement logic + arbiter (two-pass) | B | todo
- [T14] Adversarial tests for scoring: garbage model output, timeouts, zero-evidence scorer | B | todo
- [T29] Adversarial tests: fabricated quotes, missing fields, quotes in wrong language | B | todo
- [T33] Verify proposed models (Gemma 4 12B as arbiter vs Qwen3.5-9B): availability, memory, speed on the M3 Air, Russian rationale quality, valid JSON rate; report in HANDOFF.md, propose changes to models.yaml | B | todo
- [T35] `eval/` script: run pipeline on P001-P003, report agreement rate, arbiter rate, JSON validity, latency | B | todo

## Integration (both)
- [T77] [P0] Audit implemented tasks and publish the Agent A handoff to main | A (Codex) | doing
- [T37] Run the integrated browser flow on P001-P003, plus an unseen process and a validation error. Rehearse explained recommendations and deterministic recalculation with the model available and with the disclosed fallback | A+B | todo
- [T42] Prepare the submission package and defense checklist in AGENTS.md section 6a | A+B | todo
