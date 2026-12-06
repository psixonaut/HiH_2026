# TASKS

Format: `[id] [priority] title | owner | status`. Priorities: **P0** = core app, offline fallback, and premade-model scoring in parallel; **P1** = UX and quality after P0; **P2** = extras. **P2-fast** items are optional, isolated, switchable, and expected to take about an hour or less. Deadline: code freeze 11:00 on 06.12.2026.  (status: todo / doing / review / done)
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
- [T38] [P0] Apply the Q7-approved `config/scoring.yaml` diagnostic criteria in `src/analysis/`. Disclose absolute and share criteria in the workbench and About page, and test P001-P003 including no signals for P003 | A (Codex) | done

## A: web app (backend + frontend)
- [T106] [P1] Публичный сайт для экспертов: результат анализа оказался непонятен при первой попытке. [Сведения о выкладке и проверках](HANDOFF.md#t106-public-workbench) | A (Codex) | review
- [T16] [P0] FastAPI skeleton, `uvicorn` run command, README run instructions | A | done
- [T17] [P0] API: upload + validate process (errors in plain language) | A | done
- [T18] [P0] UI: As-Is linear graph visualization from input data | A | done
- [T36] [P0] API: `/api/score` calling `score_process`, progress/background handling, model health indicator (development integration; live model health is part of T37) | A (Codex) | done
- [T19] [P0] UI: per-step scores and recommendations with signals, rationale, risks, and effect assumptions. Core diagnostic signals and the P09 no-problems state are already on main | A (Codex) | done
- [T28] [P1] UI: highlight verified evidence on input fields per step | A (Codex) | done
- [T20] [P0] UI: manual To-Be builder, technology + justification, human_control display (P10, P14, P15) | A | done
- [T21] [P0] UI: As-Is vs To-Be comparison + KPI panel | A | done
- [T22] [P0] UI: edit params (value or factor), volume/rate, banner, Reset (P04, P05, P11, P12, P16) | A | done
- [T23] [P0] App behavior when models are down: show `rules_fallback` label, never crash (development integration; production rules scorer is T27) | A (Codex) | done
- [T30] [P0] i18n: `src/app/i18n/ru.json`, core UI strings and validation messages via keys | A | done
- [T32] [P1] UI: baseline table view with date of last change | A (Codex) | done
- [T25] [P0] "About" page disclosing the active diagnostic thresholds, scoring method and KPI assumptions | A (Codex) | done
- [T24] [P0] Core API tests (TestClient) + browser smoke-test checklist | A | done
- [T51] [P0] Workbench opening state, sample import, and process stickers | A (Codex) | done

## B: AI pipeline
- [T119] [P0] Resolve each live step to one evidenced plan, including technology and human control; align scorer prompts and downstream report with the revised Q10 decision | B (Codex) | done
- [T105] [P0] Allow one hosted model analysis at a time; immediately disclose rules fallback when the Mac is busy | B (Codex) | done
- [T26] [P0] Evidence verifier: field exists, exact-substring check, evidence_quality | B (Codex) | done
- [T27] [P0] Rules baseline scorer from config table (also the fallback scorer) | B (Codex) | done
- [T10] [P0] Small-model runners (scorer_1, scorer_2) via LM Studio, reading config/models.yaml | B (Codex) | done
- [T34] [P0] Prompts (rationales in Russian, evidence quotes untranslated), JSON output, `<think>` stripping, retries | B (Codex) | doing
- [T11] [P0] Process-level model scoring, evidence-weighted agreement, bounded arbitration and offline fallback; importable service and live factory available for T37 | B (Codex) | done
- [T14] [P1] Adversarial tests for scoring: garbage model output, timeouts, zero-evidence scorer | B | done
- [T29] [P1] Adversarial tests: fabricated quotes, missing fields, quotes in wrong language | B | done
- [T33] [P0] Verify proposed models (primary models and Q11 arbiter fallback candidates): availability, memory, speed on the M3 Air, Russian rationale quality, valid JSON rate; report in HANDOFF.md, propose changes to models.yaml | B | todo
- [T35] [P1] `eval/` script: run pipeline on the 15 public steps (P001-P003), report agreement rate, arbiter rate, JSON validity, latency | B | todo
- [T39] [P0] Technology recommendation in scorer output (`recommended_technology`, `limitation`, `effect_hypothesis`, `human_control`), prompts and baseline prior. Already automated service steps with no evidenced opportunity use `none`. Recommend `classic_ml` only with evidence of a large, repetitive workload (Q14) | B | review
- [T40] [P1] `eval/sanity_expectations.yaml` checks wired into `eval/`, including Q13 no-change and evidence checks (hard expectations must pass, soft ones are reported) | B | todo

## Integration (both)
- [T86] [P0] Merge the confirmed Q7 diagnostic rules | A (Codex) | done
- [T84] [P0] Merge the supplied rules, configurations and task decisions into the repository | A (Codex) | done
- [T78] [P0] Connect the app to ScoringService and prepare missing-data states, evidence and baseline views | A (Codex) | done
- [T77] [P0] Audit implemented tasks and publish the Agent A handoff to main | A (Codex) | done
- [T37] [P0] Wire Agent B's service through `create_app(scoring_service=…)` and run P001-P003 and unseen input with the real scoring and fallback paths during T45 | A+B | review
- [T98] [P0] Merge the approved Q16 and Q17 rules and reconcile their task IDs | A (Codex) | done
- [T104] [P0] Merge the approved Q18 manual-bias score-source rules | A (Codex) | done
- [T103] [P0] Prepare app-level offline recovery for a configured scorer failure | A (Codex) | done
- [T96] [P0] Validate final report citations against the As-Is snapshot at the app boundary | A (Codex) | done
- [T50] [P0] AI-tool suggestion, part A: validate proposals against the catalog, suppress ineligible suggestions, disclose the configured fallback and display the disclaimer. Live scorer proposals depend on T83 | A (Codex) | done

## Decisions Q6, Q9, Q11, Q12 and Q13

- [T89] [P0] Merge the updated rules and apply last-resort classic ML checks and verdict | A (Codex) | done
- [T85] [P0] Record the classic ML eligibility and implementation-cost label | A (Codex) | done
- [T79] [P0] `human_control_required` flag computed in code; a `human_review` step with an automating technology and `human_control: null` fails validation; To-Be export drops a null `human_control` | A (Codex) | done
- [T80] [P0] Arbiter fallback chain in `models.yaml` (Gemma 4 12B, then Ministral 3 8B or Gemma 4 E4B, then GigaChat 3.1 Lightning): T33 measures each and picks the first that fits, never sharing a provider with a scorer | B | todo
- [T93] [P0] Merge the Q13 standard and show no-change verdicts with evidence-based automation notes | A (Codex) | done
- [T81] [P0] Verdict mapping from final score and technology, with policy overrides, config labels and public and unseen fixtures. T89 and T93 extend it to eight verdicts | A (Codex) | done
- [T82] [P0] UI: Russian verdict badge next to the score. T93 adds the distinct no-change verdict and automated note | A (Codex) | done
- [T83] [P0] Scorer output and prompts: `suggested_ai_tool` {id, reason} chosen from the catalog, `human_control` always present (null when not required); arbiter resolves a tool mismatch | B | todo

## Decisions Q10 and Q14

- [T87] [P0] Technology mismatch handling: aggregation returns `technology_options` (each with scorer, reason, evidence) and `needs_user_decision`; no arbiter call for a technology mismatch alone; provisional default = arbiter if it ran, else rules baseline; control mismatch keeps the control | B | done
- [T88] [P0] Show verified technology alternatives, disclose the provisional default and record the user's choice in the session report. Live scorer integration remains T87/T37 | A (Codex) | done
- [T90] [P0] Scorer prompts: return `why_not_simpler` only when proposing `classic_ml`, and explain that it is a last resort | B | done

## Decisions Q16 and Q17

- [T99] [P1] Add structured software and human tasks to scorer output and prompts. Check score coherence, retry once, then zero the vote weight and flag persistent conflicts. Test boundaries and contradictions (Q17) | B (Codex) | done
- [T100] [P1] Implement the optional manual-bias pilot with Q18 score-source ordering and trigger-before-call behavior, one extra arbiter check, verified evidence, a structured result and Q15 handling | B | todo
- [T101] [P1] Show the coherence flag and Q18 manual-bias result from the scoring service. Display the source, supplied scores, gap, threshold, reason and a visible unverified label when needed. Depends on T99/T100 and the shared contract | A | todo
- [T102] [P1] Extend T35 to report how often the coherence and manual-bias checks trigger and their outcomes | B | todo

## Deliverables and demo readiness (from the official brief)
- [T41] [P0] README: install, run command, how to load JSON, formulas used, assumptions, how fallback works (disclosed) | A (Codex) | done
- [T107] [P0] Make the README a verified quickstart for local rules and live models | A (Codex) | done
- [T108] [P0] Preserve the live scorer's verified alternatives, human control and provisional recommendation in the workbench | A (Codex) | done
- [T109] [P1] Cross-review the shipped scorer tasks and verify adversarial responses through the workbench API | A (Codex) | done
- [T110] [P0] Require stronger evidence before the workbench recommends classic ML and preserve simple rule checks | A (Codex) | done
- [T111] [P0] Make both scorers and the arbiter prefer simpler technology and benchmark classic-ML proposal frequency | B | review
- [T112] [P1] Add a maximum-size synthetic process for full scoring and workbench regression checks | A (Codex) | done
- [T113] [P1] Show scoring provenance and explain why an applied scenario can have zero KPI changes | A (Codex) | done
- [T114] [P0] Propose an editable To-Be variant with deterministic timing assumptions after scoring | A (Codex) | done
- [T115] [P0] Match text-categorization recommendations to the input format while retaining human confirmation | A (Codex) | done
- [T116] [P1] Unify workbench controls and panels, reduce visual clutter, and add workflow guidance | A (Codex) | done
- [T117] [P1] Apply the Dell-inspired light theme consistently across the workbench and report | A (Codex) | done
- [T118] [P1] Lead the README with the current workbench and app-generated To-Be walkthrough | A (Codex) | done
- [T120] [P1] Restore the Glyphy palette and show individual model votes in a model activity panel | A (Codex) | done
- [T121] [P1] Rewrite the Russian README and publish the architecture and benchmark results alongside it | A (Codex) | done
- [T42] [P0] Architecture diagram (modules, data flow, where LLM is optional) | A (Codex) | done
- [T43] [P0] Extra unseen test processes in `tests/fixtures/` (different step counts, Сервис-heavy, all-manual, one optimized) to prove no hardcoding (control T09/T10) | A (Codex) | done
- [T44] [P0] Metrics and test-results report (public tests P01-P16, brief T01-T10, formula checks) | A (Codex) | done
- [T45] [P0] Demo script rehearsal exactly as the jury runs it (unknown JSON, As-Is, KPIs, problems, To-Be, edit coefficient, recalculation, validation example) | A+B | todo
- [T95] [P0] Rehearse the jury workflow with the production offline scorer and record the results | A (Codex) | done
- [T46] [P0] Presentation | Human | todo
- [T47] [P0] Screencast, video 1 to 2 minutes | Human | todo
- [T48] [P0] Name the presenters (max two) | Human | todo
- [T49] [P1] Licenses/notices file for components and models, no bank branding | A (Codex) | done

## UX improvements (P1, only after P0 is green end to end)
Source: the brief's "UX и визуализация" (10 pts: readable As-Is and To-Be schemes, clear KPIs) and "Документация и защита". Never break P0.
- [T76] [P1] Input UX follow-up: drag-and-drop and paste-JSON upload, and a clear "start over" action. The P001/P002/P003 example buttons are already covered by T51 and must continue using the same validation as uploads | A (Codex) | done
- [T52] [P1] Validation UX: errors point to the exact step/field with a "how to fix" hint; a built-in "broken JSON" example so the demo can show validation (the brief asks to show a validation example) | A (Codex) | done
- [T94] [P1] Horizontal As-Is and To-Be stage navigation with shared model and issue markers | A (Codex) | done
- [T53] [P1] As-Is graph readability: node colors by `automation_policy`, active vs waiting bar per step, bottleneck badges from the problem signals, hover tooltips with the step's fields, long Russian names wrapped | A (Codex) | done
- [T54] [P1] KPI dashboard: cards for active / waiting / cycle / monthly hours / monthly cost, As-Is vs To-Be deltas with arrows and units, a "how it is calculated" popover per KPI showing the published formula with the current numbers, rounding as in CALCULATION_RULES.md | A (Codex) | done
- [T55] [P0] Facts / proposals / assumptions: visible badges distinguish source values, scorer recommendations and editable scenario inputs | A (Codex) | done
- [T56] [P1] Recommendation cards with problem, input signals, technology, rationale, limitation and effect hypothesis, including filters and rationale for manual or rule-based choices | A (Codex) | done
- [T57] [P1] Side-by-side As-Is vs To-Be on the same graph layout, changed steps highlighted, delta chips on active and waiting, toggle between side-by-side and overlay | A (Codex) | done
- [T58] [P1] Parameter editing UX: numeric input plus slider; a value-or-factor switch that makes entering both impossible; live recalculation; a required assumption text field when a time changes; per-step and global Reset; visible banner while scenario volume/rate is active | A (Codex) | done
- [T97] [P1] Recheck live editor drafts after mode changes and reveal collapsed fields that block Apply | A (Codex) | done
- [T59] [P1] "Data and assumptions" panel per recommendation: input fields, threshold comparisons, effect hypothesis and methodology link | A (Codex) | done
- [T60] [P1] Scoring progress, separate unconfigured and failed states, model-health disclosure and fallback label (live verification under T37) | A (Codex) | done
- [T61] [P1] To-Be scenario in the UI: upload a scenario JSON with per-step validation errors and export the applied scenario for a schema-valid round trip | A (Codex) | done

## Extras (P2, only if time remains; optional list from the brief, scored for usefulness)
Rules: each extra is separate from the base To-Be (the base graph stays unchanged), is labeled as an extra in the UI, and never breaks P0.
- [T62] [P2-fast] What-if and variants: save named To-Be variants in the session and compare them side by side; sensitivity chart of gross saving versus volume and hourly rate | A (Codex) | done
- [T63] [P2-fast] CSV import and export of the steps table, going through the same validation | A (Codex) | done
- [T64] [P2-fast] Risk assessment per recommendation: deterministic flags from the data (high `error_rate`, `human_review`, long waiting) with short text; optional model-written wording by B, always labeled as a proposal | A+B (Codex) | done
- [T65] [P2-fast] Report export as HTML/PDF: As-Is, problems, recommendations, To-Be, KPIs, with facts/proposals/assumptions labeled and the "effect is a hypothesis, gross labor saving, not ROI" note | A (Codex) | done
- [T66] [P2-fast] Advanced graph editing mode (add, remove, merge steps, change links) kept strictly separate from the base To-Be, with its own validation | A (Codex) | done
- [T67] [P2] Free-text to process JSON: draft a process from a description, always shown as a draft, validated against the schema, user confirms before use; disabled when no model is available | B | todo
- [T68] [P2] Dialog with the process: questions answered only from the loaded JSON, with cited fields checked by the evidence verifier; says "not in the data" when it is not | B | todo
- [T69] [P2-fast] Score disagreement view: a 0 to 1 line per step showing scorer 1, scorer 2, arbiter and rules baseline, with evidence highlights (builds on T28) | A+B (Codex) | done
- [T91] [P2-fast] Model activity panel with a distinct view of each role and its step scores (UI portion of T69) | A (Codex) | done
- [T92] [P1] Apply the Glyphy design reference to the Russian workbench | A (Codex) | done
- [T70] [P2] Executive summary: a short grounded narrative of findings and recommendations, with a deterministic template version when no model runs; labeled as a proposal | B | todo
- [T71] [P2-fast] Guided demo mode: an optional checklist overlay that follows the jury script (upload, As-Is, KPIs, problems, To-Be, edit a coefficient, recalculation) | A (Codex) | done
- [T72] [P2-fast] Glossary and onboarding tooltips (active time, waiting time, cycle, `human_review`, `manual_only`, gross saving) | A (Codex) | done
- [T73] [P2-fast] English UI toggle using a second translations file next to `ru.json` | A (Codex) | done
- [T74] [P2-fast] Playwright script that produces screenshots of key screens for P001-P003, for the README and the presentation | A (Codex) | done
- [T75] [P2-fast] Responsive and print-friendly layout, keyboard navigation and contrast pass | A (Codex) | done

## Implementation audit (2026-12-05)

- T00 and T09 are on main and accepted for app integration. T12, T13, T31, T19, T23, T36 and T51 are on main through PRs #22-#24. T23 and T36 cover the development scoring integration. T27 and T37 track the production backend.
- T52 adds a built-in syntax-error demo through the normal upload API, numbered step or override locations, exact JSON field paths and targeted recovery hints.
- T53 has policy and bottleneck stickers and wraps long names. T94 adds horizontal stage navigation and shared model-role and issue markers. Timing bars, node colors and field tooltips remain open.
- T54 has server-calculated KPIs and scenario savings. The dashboard cards and calculation popovers remain open.
- T55 labels source facts, recommendations and scenario assumptions. T56 adds recommendation filters and shows the scorer's rationale for manual and rule-based choices.
- T57 and T58 have shared-graph comparison, mutually exclusive time inputs, global reset and a comparison-context banner. View toggles, delta chips, sliders, live recalculation and per-step reset remain open.
- T28, T32, T59 and T60 are wired to the scoring contract. T37 still needs the actual scorer, baseline and live-backend checks.
- T61 supports schema-valid import and export of applied scenarios, verified with a browser round trip. T76 has the T51 sample picker as its starting point. Drag-and-drop, JSON paste and a start-over action remain open.
- T25 and T41–T44 are on main through PRs #26–#30. The acceptance report records the reference metrics, automated tests and development-browser rehearsal.
- T45 was rehearsed successfully in Edge with the development backend. T95 covered the production offline factory in a browser with fresh input and P001–P003. T37/T45 still need the live-model rehearsal. T74 adds a reusable offline screenshot runner. T75 has local responsive checks and still needs a print pass.

- T11 now has a measured six-step P001 live CLI run on the M3 Air (see HANDOFF). The importable process service and the T37 live web check remain open.

## References in earlier handoff notes

- Former T38 reconciled task status and handed off the core in `ff7830b`. Former T40 installed the revised project instructions in `ab289ab`. Former T41 aligned project rules with the Alfa-Bank brief in `4dc5171`. All three are complete.
- Former T39 was the diagnostic configuration change and is now T38. Former T42 was the overall submission package and defense checklist, now tracked by T41–T48.

- The supplied UX backlog also used T51. The existing T51 remains the completed sample-import and process-sticker work. Its new input controls are tracked in T76. The new verdict tasks and scorer changes from the attached list use T81–T83 to preserve the original T76–T78.
- The Q13 attachment extends the existing verdict and badge tasks under T93. T76–T78 and T81–T84 retain their repo meanings and current statuses.
- The Q16/Q17 attachment reused T85–T88. Its new work maps to T99–T102 in the same order. The existing T85–T88 keep their meanings and statuses.
