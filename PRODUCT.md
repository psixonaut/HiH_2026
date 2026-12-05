# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Business analysts import and inspect synthetic processes. Process owners compare potential changes and decide which assumptions are credible. AI and automation specialists review the evidence, technology choices, and human controls. Hackathon judges evaluate the same workflow with a process the team has never seen.

## Product Purpose

AI Process Architect helps a user turn a JSON business process into a readable As-Is graph, explore a To-Be scenario, and explain how their changes affect cycle time and labor cost. A successful session ends with a justified change or a justified decision to keep the process as it is.

## Operating Context

The app runs locally in the browser. The workbench is in Russian and focuses on one synthetic process at a time. The primary workflow is JSON import and validation, graph inspection, scenario editing, and KPI comparison. During the defense, users also demonstrate a validation error and recalculate after changing an assumption.

## Capabilities and Constraints

- Preserve the original As-Is snapshot and graph. To-Be uses the same steps and connections. Reset restores the source values.
- Show active time, waiting time, and gross labor savings as separate quantities. Changes to time, volume, and hourly rate recalculate through deterministic server formulas.
- Show input facts, diagnostic signals, recommendations, and effect assumptions distinctly. Respect manual-only steps and show human review where policy requires it.
- The core already supports manual scenario editing and comparison. Scoring and its explanatory fallback are tracked separately in `coord/TASKS.md`.
- Use only synthetic data. The prototype operates independently of bank systems, and use of bank branding requires approval.

## Evidence on Hand

- `AGENTS.md` records the participant requirements and the defense workflow.
- `case_files/processes/` contains the published examples, including the optimized process that warrants no significant changes.
- `case_files/scenario_P001_to_be.json` and `case_files/tests/expected_public_metrics.json` provide a worked comparison and reference figures.

## Product Principles

1. Make the process sequence and current state easy to scan.
2. Keep the basis of each finding and each calculated result visible.
3. Give users control over assumptions and let them return to the original state.
4. Support a credible no-change outcome as well as improvements.
