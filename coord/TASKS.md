# TASKS

Format: `[id] [priority] title | owner | status`. Priorities: **P0** = MVP without LLM, must be demo-ready first; **P1** = LLM pipeline, only after P0 works end to end; **P2** = extras. Deadline: code freeze 11:00 on 06.12.2026.  (status: todo / doing / review / done)
Owners: **A** = full-stack engineer (app, API, validation, KPI, To-Be, constraints, i18n). **B** = AI engineer (scoring pipeline, models, prompts, evidence, evaluation).
Claim a task by setting `doing` and pushing BEFORE starting work. Only claim tasks in your own area unless the human reassigns.

## Phase 0: contract and skeleton (parallel)
- [T00] [P0] `src/scoring/contract.py` (StepScore, ScoringConfig, ModelStatus, public API) + draft for A to approve | B (Codex) | done
- [T01] [P0] Repo skeleton (src/, tests/, config/, coord/), requirements.txt | A | done
- [T02] [P0] Canonical loader for case_files/ (processes, schemas, scenario) | A | done
- [T09] [P0] Mock scorer implementing the contract (no network), shipped early so A is not blocked | B (Codex) | done

## A: validation, KPI, To-Be, constraints
- [T03] [P0] JSON Schema validation for As-Is (P06) | A | done
- [T04] [P0] Logical validation: unique ids, next_steps resolve, linear order (P07) | A | done
- [T05] [P0] To-Be scenario validation (P11, P13) | A | done
- [T06] [P0] KPI calculator per CALCULATION_RULES.md; tests use expected_public_metrics.json for P001 As-Is/To-Be/delta, P002, P003 (P02, P08) | A | done
- [T07] [P0] Apply To-Be scenario, idempotent factors, immutable As-Is (P03, P12, P16) | A | done
- [T08] [P0] comparison_context: volume / rate overrides + reset (P04, P05) | A | done
- [T12] [P0] automation_policy enforcement in code, applied after StepScore (P10, P14), including direct and factor-based active-time reductions on manual-only steps | A (Codex) | done
- [T31] [P0] Enforce 0.3 floor for human_review + keep raw and floored score | A (Codex) | done
- [T13] [P0] Report output (per-step final score, resolved_by, rationale, human_control) | A (Codex) | done
- [T15] [P0] Map all TESTS_PUBLIC.md cases P01-P16 to pytest and browser checks | A | done
- [T38] [P0] `src/analysis/` problem signals from config thresholds, with unit tests on P001-P003 (P003 must give no signals). Wire the proposed `config/scoring.yaml` thresholds into the app and disclose the rule criteria (see QUESTIONS.md #7) | A | todo

## A: web app (backend + frontend)
- [T16] [P0] FastAPI skeleton, `uvicorn` run command, README run instructions | A | done
- [T17] [P0] API: upload + validate process (errors in plain language) | A | done
- [T18] [P0] UI: As-Is linear graph visualization from input data | A | done
- [T36] [P0] API: `/api/score` calling `score_process`, progress/background handling, model health indicator (development integration; live model health is part of T37) | A (Codex) | done
- [T19] [P0] UI: per-step scores and recommendations with signals, rationale, risks, and effect assumptions. Core diagnostic signals and the P09 no-problems state are already on main | A (Codex) | done
- [T28] [P1] UI: highlight verified evidence on input fields per step | A | todo
- [T20] [P0] UI: manual To-Be builder, technology + justification, human_control display (P10, P14, P15) | A | done
- [T21] [P0] UI: As-Is vs To-Be comparison + KPI panel | A | done
- [T22] [P0] UI: edit params (value or factor), volume/rate, banner, Reset (P04, P05, P11, P12, P16) | A | done
- [T23] [P0] App behavior when models are down: show `rules_fallback` label, never crash (development integration; production rules scorer is T27) | A (Codex) | done
- [T30] [P0] i18n: `src/app/i18n/ru.json`, core UI strings and validation messages via keys | A | done
- [T32] [P1] UI: baseline table view with date of last change | A | todo
- [T25] [P0] "About" page disclosing the active diagnostic thresholds, scoring method and KPI assumptions | A (Codex) | done
- [T24] [P0] Core API tests (TestClient) + browser smoke-test checklist | A | done
- [T51] [P0] Workbench opening state, sample import, and process stickers | A (Codex) | done

## B: AI pipeline
- [T26] [P1] Evidence verifier: field exists, exact-substring check, evidence_quality | B (Codex) | doing
- [T27] [P0] Rules baseline scorer from config table (also the fallback scorer) | B | todo
- [T10] [P1] Small-model runners (scorer_1, scorer_2) via LM Studio, reading config/models.yaml | B | todo
- [T34] [P1] Prompts (rationales in Russian, evidence quotes untranslated), JSON output, `<think>` stripping, retries | B | todo
- [T11] [P1] Evidence-weighted aggregation, disagreement logic + arbiter (two-pass) | B | todo
- [T14] [P1] Adversarial tests for scoring: garbage model output, timeouts, zero-evidence scorer | B | todo
- [T29] [P1] Adversarial tests: fabricated quotes, missing fields, quotes in wrong language | B | todo
- [T33] [P1] Verify proposed models (Gemma 4 12B as arbiter vs Qwen3.5-9B): availability, memory, speed on the M3 Air, Russian rationale quality, valid JSON rate; report in HANDOFF.md, propose changes to models.yaml | B | todo
- [T35] [P1] `eval/` script: run pipeline on the 15 public steps (P001-P003), report agreement rate, arbiter rate, JSON validity, latency | B | todo
- [T39] [P0] Technology recommendation in scorer output (`recommended_technology`, `limitation`, `effect_hypothesis`, `human_control`), prompts and baseline prior. Already automated service steps with no evidenced opportunity use `none` | B | todo
- [T40] [P1] `eval/sanity_expectations.yaml` checks wired into `eval/` (hard expectations must pass, soft ones are reported) | B | todo

## Integration (both)
- [T78] [P0] Connect the app to ScoringService and prepare missing-data states, evidence and baseline views | A (Codex) | doing
- [T77] [P0] Audit implemented tasks and publish the Agent A handoff to main | A (Codex) | done
- [T37] [P1] Swap mock for real scorer and run P001-P003 end to end in the browser. Confirm that the disclosed fallback analyzes an unseen process and recalculates deterministically during the T45 rehearsal | A+B | todo
- [T50] [P1] AI-tool suggestion: `src/analysis/ai_tool.py` reading config/ai_tools.yaml, unit tests (no tool for manual/none/rules; GLM for P001 s2, DeepSeek for P002 s3), UI line with disclaimer | A | todo

## Deliverables and demo readiness (from the official brief)
- [T41] [P0] README: install, run command, how to load JSON, formulas used, assumptions, how fallback works (disclosed) | A (Codex) | done
- [T42] [P0] Architecture diagram (modules, data flow, where LLM is optional) | A (Codex) | done
- [T43] [P0] Extra unseen test processes in `tests/fixtures/` (different step counts, Сервис-heavy, all-manual, one optimized) to prove no hardcoding (control T09/T10) | A (Codex) | done
- [T44] [P0] Metrics and test-results report (public tests P01-P16, brief T01-T10, formula checks) | A (Codex) | done
- [T45] [P0] Demo script rehearsal exactly as the jury runs it (unknown JSON, As-Is, KPIs, problems, To-Be, edit coefficient, recalculation, validation example) | A+B | todo
- [T46] [P0] Presentation | Human | todo
- [T47] [P0] Screencast, video 1 to 2 minutes | Human | todo
- [T48] [P0] Name the presenters (max two) | Human | todo
- [T49] [P1] Licenses/notices file for components and models, no bank branding | A | todo

## UX improvements (P1, only after P0 is green end to end)
Source: the brief's "UX и визуализация" (10 pts: readable As-Is and To-Be schemes, clear KPIs) and "Документация и защита". Never break P0.
- [T76] [P1] Input UX follow-up: drag-and-drop and paste-JSON upload, and a clear "start over" action. The P001/P002/P003 example buttons are already covered by T51 and must continue using the same validation as uploads | A | todo
- [T52] [P1] Validation UX: errors point to the exact step/field with a "how to fix" hint; a built-in "broken JSON" example so the demo can show validation (the brief asks to show a validation example) | A | todo
- [T53] [P1] As-Is graph readability: node colors by `automation_policy`, active vs waiting bar per step, bottleneck badges from the problem signals, hover tooltips with the step's fields, long Russian names wrapped | A | todo
- [T54] [P1] KPI dashboard: cards for active / waiting / cycle / monthly hours / monthly cost, As-Is vs To-Be deltas with arrows and units, a "how it is calculated" popover per KPI showing the published formula with the current numbers, rounding as in CALCULATION_RULES.md | A | todo
- [T55] [P1] Facts / proposals / assumptions: three visible badge types across the UI (fact = from input, proposal = from rules or models, assumption = editable and not proven). This is a non-functional requirement of the brief; promote to P0 if time allows | A | todo
- [T56] [P1] Recommendation cards in the brief's exact structure (problem, features used, technology, arguments, limitations, assumptions, effect status as hypothesis), expandable, filter by policy or by problem; for steps kept manual or rule-based show a short "why not AI" so that a non-AI choice reads as a deliberate decision | A | todo
- [T57] [P1] Side-by-side As-Is vs To-Be on the same graph layout, changed steps highlighted, delta chips on active and waiting, toggle between side-by-side and overlay | A | todo
- [T58] [P1] Parameter editing UX: numeric input plus slider; a value-or-factor switch that makes entering both impossible; live recalculation; a required assumption text field when a time changes; per-step and global Reset; visible banner while scenario volume/rate is active | A | todo
- [T59] [P1] "Data and assumptions" panel per recommendation: which input fields, thresholds and rules produced it, plus the algorithm and thresholds (jury asks on what data and assumptions the recommendations rest) | A | todo
- [T60] [P1] Loading, progress, error and empty states: spinner or progress for model calls, visible fallback badge, friendly "model unavailable" message, empty-state hints, Russian copy review | A | todo
- [T61] [P1] To-Be scenario in the UI: upload a scenario JSON (like `scenario_P001_to_be.json`) with per-step validation errors; export the current To-Be as a scenario JSON that validates against `to_be.schema.json` and re-imports to the same numbers (round-trip test) | A | todo

## Extras (P2, only if time remains; optional list from the brief, scored for usefulness)
Rules: each extra is separate from the base To-Be (the base graph stays unchanged), is labeled as an extra in the UI, and never breaks P0.
- [T62] [P2] What-if and variants: save named To-Be variants in the session and compare them side by side; sensitivity chart of gross saving versus volume and hourly rate | A | todo
- [T63] [P2] CSV import and export of the steps table, going through the same validation | A | todo
- [T64] [P2] Risk assessment per recommendation: deterministic flags from the data (high `error_rate`, `human_review`, long waiting) with short text; optional model-written wording by B, always labeled as a proposal | A+B | todo
- [T65] [P2] Report export as HTML/PDF: As-Is, problems, recommendations, To-Be, KPIs, with facts/proposals/assumptions labeled and the "effect is a hypothesis, gross labor saving, not ROI" note | A | todo
- [T66] [P2] Advanced graph editing mode (add, remove, merge steps, change links) kept strictly separate from the base To-Be, with its own validation | A | todo
- [T67] [P2] Free-text to process JSON: draft a process from a description, always shown as a draft, validated against the schema, user confirms before use; disabled when no model is available | B | todo
- [T68] [P2] Dialog with the process: questions answered only from the loaded JSON, with cited fields checked by the evidence verifier; says "not in the data" when it is not | B | todo
- [T69] [P2] Score disagreement view: a 0 to 1 line per step showing scorer 1, scorer 2, arbiter and rules baseline, with evidence highlights (builds on T28) | A+B | todo
- [T70] [P2] Executive summary: a short grounded narrative of findings and recommendations, with a deterministic template version when no model runs; labeled as a proposal | B | todo
- [T71] [P2] Guided demo mode: an optional checklist overlay that follows the jury script (upload, As-Is, KPIs, problems, To-Be, edit a coefficient, recalculation) | A | todo
- [T72] [P2] Glossary and onboarding tooltips (active time, waiting time, cycle, `human_review`, `manual_only`, gross saving) | A | todo
- [T73] [P2] English UI toggle using a second translations file next to `ru.json` | A | todo
- [T74] [P2] Playwright script that produces screenshots of key screens for P001-P003, for the README and the presentation | A | todo
- [T75] [P2] Responsive and print-friendly layout, keyboard navigation and contrast pass | A | todo

## Implementation audit (2026-12-05)

- T00 and T09 are on main and accepted for app integration. T12, T13, T31, T19, T23, T36 and T51 are on main through PRs #22-#24. T23 and T36 cover the development scoring integration. T27 and T37 track the production backend.
- T52 has field paths and localized validation messages. The built-in invalid example and targeted recovery UX remain open.
- T53 has policy and bottleneck stickers and wraps long names. Timing bars, node colors and field tooltips remain open.
- T54 has server-calculated KPIs and scenario savings. The dashboard cards and calculation popovers remain open.
- T55 and T56 have separated observations, proposals and effect hypotheses, plus expandable recommendations. The three badge types, filters and explicit rationale for non-AI choices remain open.
- T57 and T58 have shared-graph comparison, mutually exclusive time inputs, global reset and a comparison-context banner. View toggles, delta chips, sliders, live recalculation and per-step reset remain open.
- T59 and T60 have input citations, diagnostic thresholds, scoring progress, model-state disclosure and a development fallback. A unified methodology view and live-backend checks remain open.
- T61 has scenario import and validation. Export and round-trip tests remain open. T76 has the T51 sample picker as its starting point. Drag-and-drop, JSON paste and a start-over action remain open.
- T25 and T41–T44 are on main through PRs #26–#30. The acceptance report records the reference metrics, automated tests and development-browser rehearsal.
- T45 was rehearsed successfully in Edge with the development backend. The production rehearsal is tracked with T37. T74 and T75 have local screenshot and responsive checks. The reusable screenshot script and print pass remain open.

## References in earlier handoff notes

- Former T38 reconciled task status and handed off the core in `ff7830b`. Former T40 installed the revised project instructions in `ab289ab`. Former T41 aligned project rules with the Alfa-Bank brief in `4dc5171`. All three are complete.
- Former T39 was the diagnostic configuration change and is now T38. Former T42 was the overall submission package and defense checklist, now tracked by T41–T48.

- The supplied UX backlog also used T51. The existing T51 remains the sample-import and process-sticker work in review. Its new input controls are tracked in T76.
