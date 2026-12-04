# HANDOFF

Newest entry on top. Write one entry at the end of every work session.

## 2026-12-04, Agent A (Codex)
- Done: The deterministic workbench is implemented in PRs #1–#16. T19-core adds configurable diagnostic thresholds, and T30-core uses one Russian catalog for UI labels and validation messages.
- Verified: 34 pytest tests pass and the browser checked P001 upload, comparison, scenario volume, factor editing and reset. P003 shows four steps and no significant problems under the configured thresholds.
- In progress / branch: `a/t30-core-russian` contains the complete core stack. Each PR targets its immediate predecessor and awaits review.
- Next: Independent review and merge of the core stack. Model scoring, automatic recommendations, evidence and model checks are tracked separately.
- Risks / things to check: Diagnostic thresholds of 10 active minutes, 15 waiting minutes and 2% error rate are preliminary choices, disclosed in the UI and configurable in `config/diagnostics.json`.

## 2026-12-04, Agent A (Codex)
- Done: T16–T18 and the core portions of T20–T22 add the local FastAPI workbench, process and scenario uploads, manual To-Be choices, KPI comparison, editable times and context, and Reset.
- Verified: 32 tests pass. Browser check used the published P001 files, showed 6 As-Is steps and 313 → 248 cycle minutes, switched comparison volume to 2,000, reset to the original values, and applied a factor of 0.5 to 18 minutes without moving the waiting time.
- In progress / branch: `a/t22-scenario-parameters` includes the implementation stack. PRs require independent review.
- Next: Add core process diagnostics and finish UI localization. Model scoring, automatic recommendations, and evidence rendering belong to the AI integration.

## 2026-12-04, Agent A (Codex)
- Done: T01–T08 are implemented in stacked branches for individual review. The case loader, As-Is and To-Be validation, KPI formulas, independent To-Be application, and comparison context/reset are covered by 25 passing tests.
- In progress / branch: `a/t08-comparison-context` carries the complete deterministic backend so far.
- Next: T16 and T17 expose the backend through FastAPI. The model/scoring integration stays with the other agent per the human's assignment.

## 2026-12-04, Agent A (Codex)
- Done: T01 adds the core Python packages and test package; existing case, configuration, and coordination files provide the rest of the layout.
- In progress / branch: T01 is ready for review on `a/t01-repo-skeleton`.
- Next: T02 loads the canonical case documents. The other agent owns model/scoring work per the human's assignment.

Template:

## YYYY-MM-DD, Agent X
- Done:
- In progress / branch:
- Next:
- Risks / things the other agent should check:
