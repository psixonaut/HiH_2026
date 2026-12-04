# AGENTS.md: instructions for the two AI agents working in this repo

You are one of **two AI agents** building this project together: **Agent A (Driver)** and **Agent B (Challenger)**. Read this whole file before touching anything. Your human will tell you which role you have. If they don't, ask.

---

## 1. What we are building

An **"AI-fication helper"**: given a JSON breakdown of a business process into steps, it decides for each step how suitable it is for AI.

**Score per step: `0.0` = do it with AI … `1.0` = human only, no AI.**

Pipeline:

```
process JSON ──► validate (schema + logic)
             ──► small model 1 ─┐   (each score must cite verified evidence, see section 5)
             ──► small model 2 ─┴─► agree? ── yes ──► evidence-weighted final score
             ──► rules baseline ┘        └─ no ──► big model arbiter ──► final score
             ──► deterministic code: hard constraints, KPIs, report
```

Design inspiration: classification against a fixed rubric, not open-ended generation. Prefer scoring and structured output over chat. Specific model choices are configurable and live in `config/models.yaml`. Don't hardcode them.

The project must also satisfy the case rules in `case_files/` (section 3).

**End deliverable: a Python web application** (runs locally, opened in the browser). The scoring pipeline above is the engine behind it. The app lets a user upload a process JSON, validate it, see the As-Is graph, see per-step AI-suitability scores with reasons, build and compare a To-Be, edit parameters, and get KPIs recalculated.

Stack (decided by the human, do not change without approval): **FastAPI** backend serving a JSON API plus a lightweight frontend (server-rendered templates or static HTML/JS, no heavy build step). Python 3.11+, `pydantic` for models, `jsonschema` for validation, `pytest` for tests.

---

## 2. Golden rules (apply to both agents, always)

1. **Arithmetic and hard constraints are code, never LLM.** KPIs, score aggregation, disagreement checks, and `automation_policy` enforcement are done in plain Python and are unit-tested. LLMs only produce scores, confidence, and short rationales.
2. **`automation_policy` beats any model.** See section 4.
3. **Never mutate the As-Is snapshot.** Work on copies. Reset must fully restore the original.
4. **No hardcoded values from example processes** (P001 etc.). Everything must work on any valid input.
5. **Models never see each other's output** in the first pass (no anchoring). Only the arbiter sees both.
6. **Do not request "thinking" and strict JSON in the same model call.** Think freely first, then run a short non-thinking call that emits JSON. Always validate model output against a schema, and retry or flag on failure. Never silently accept malformed output.
7. **Don't invent data.** If something is unknown or missing from `case_files/`, say so and ask the human. Don't guess.
8. **Everything is deterministic and reproducible where possible**: fixed seeds and temperatures for scoring calls, with config saved alongside results.

---

## 3. `case_files/`: source of truth (READ-ONLY)

Do not edit these files. If you think one is wrong or ambiguous, write it down in `coord/QUESTIONS.md` for the human.

| File | Purpose |
|---|---|
| `README.md` | Case overview, mandatory MVP requirements, comparability rules |
| `process.schema.json` | JSON Schema (2020-12) for As-Is input |
| `to_be.schema.json` | JSON Schema for To-Be scenario |
| `FIELD_GUIDE.md` | Field dictionary and logical validation rules |
| `CALCULATION_RULES.md` | Mandatory KPI formulas (with worked P001 example) |
| `TO_BE_RULES.md` | Rules for building and validating To-Be |
| `TESTS_PUBLIC.md` | Acceptance tests P01–P16 |
| `scenario_P001_to_be.json` | Example To-Be scenario (for calculator checks only) |
| `processes/` | Example processes P001–P003 (P003 is already optimized: "no improvements" is a valid answer) |
| `tests/expected_public_metrics.json` | Reference numbers for self-check |

> Layout: schemas, rule docs, and `scenario_P001_to_be.json` sit directly in `case_files/`. Example processes are in `case_files/processes/` (`P001.json`, `P002.json`, `P003.json`) and reference numbers are in `case_files/tests/`. Schema filenames use dots (`process.schema.json`, `to_be.schema.json`). Always use these exact names.

Key facts from the case that your code must respect:

- Processes are **linear**. `steps` array order = execution order. Each step runs once. `next_steps` has one id, or `[]` for the last step.
- Times are **minutes per process instance**. `waiting_min` is idle time and counts toward cycle time, **not** labor cost.
- `error_rate` is a diagnostic signal only. **Never** multiply time by `(1 + error_rate)`.
- Logical validation beyond the schema: unique `step_id`, all `next_steps` resolve, linear chain matches array order.
- Formulas come **only** from `CALCULATION_RULES.md`. Use no intermediate rounding. Tolerance in tests is 0.01.
- To-Be keeps steps, ids, order, and graph unchanged. Per time field, use a direct value **or** a factor, never both (validation error). Factors apply to the **original** As-Is value (idempotent).
- Reducing `waiting_min` needs its own explicit assumption. It never follows automatically from reducing `processing_min`.
- Money output is **gross labor saving**, not ROI.

---

## 4. How `automation_policy` maps to scoring

| Policy | Rule enforced in code (after models run) |
|---|---|
| `manual_only` | Final score is forced to **1.0**. Technology can only be `manual`/`none`. Active time must not be reduced by automation. Waiting changes only with an explicit organizational assumption. |
| `human_review` | AI support is allowed **only** with a concrete `human_control` (role or mechanism). Output must include it. No autonomous final decision. Final score = `max(model score, 0.3)` (floor from `config/scoring.yaml`). The UI shows both the raw and the floored score. |
| `allow` | The model score stands. |

Choosing a technology never changes `automation_policy`.

> **Decided:** `human_review` steps have a score floor of **0.3** (`policy_rules.human_review.score_floor`). Also set `requires_human_control: true`.

---

## 5. Scoring contract (evidence-driven)

A score without evidence is just an opinion. Every score must point at **evidence in the input**, and code (not an LLM) checks that evidence before the score is trusted.

### 5.1 What each scorer returns, per step

```json
{
  "step_id": "s2",
  "score": 0.35,
  "confidence": 0.8,
  "evidence": [
    {"field": "steps[1].action_type", "quote": "document_analysis", "supports": "AI-suitable"},
    {"field": "steps[1].description", "quote": "<exact substring of the input text>", "supports": "human-needed"}
  ],
  "rationale": "<= 2 sentences that refer to the evidence"
}
```

- `score`, `confidence` in [0,1].
- Evidence may cite only input fields: `action_type`, `automation_policy`, `processing_min`, `waiting_min`, `error_rate`, `role`, `description` (process or step). Quotes from free text must be **exact substrings**.
- If the scorer can output a probability distribution over levels (d1-style), keep it: expected value gives `score`, entropy gives `confidence`.

### 5.2 Deterministic evidence check (code)

For each citation: does the field exist, does the quote match the real value or is it an exact substring? Then:

- `evidence_quality = verified citations / total citations` (0 if none given).
- Unverified citations are dropped and logged. They never count.
- A scorer with **zero verified evidence** gets weight 0 for that step.

### 5.3 Rule baseline (third, non-LLM signal)

`src/scoring/rules_baseline.py` produces a transparent prior per step from `action_type`, `automation_policy`, and the times (e.g. `notification`, `rule_check`, `data_entry` lean AI; `expert_judgment`, `approval` lean human). Its lookup table lives in `config/scoring.yaml` and is shown in the UI. It also serves as the fallback when no model is available. It is an independent column, never the final answer by itself.

### 5.4 Combining

- `weight_i = confidence_i × evidence_quality_i`.
- Models agree (`|score_1 − score_2| < DISAGREEMENT_THRESHOLD`, both weights ≥ `MIN_WEIGHT`): final = weighted mean of the two; `resolved_by: "consensus"`.
- Otherwise (disagree, a low weight, or invalid output): send the step to the big model with both small-model outputs, their evidence, and the rule baseline. The arbiter must itself return verified evidence. Final = arbiter score; `resolved_by: "arbiter"`.
- If the arbiter has no verified evidence, or the arbiter disagrees with the rule baseline by ≥ `ESCALATE_THRESHOLD` **and** both small models, flag the step `needs_human_review: true`. Never hide this.
- Then apply section 4 constraints and record `constraint_applied: true/false`.

### 5.5 Final report per step

Final score, `resolved_by`, all raw scores, verified evidence (shown in the UI as highlighted input fields), rule baseline, rationale, policy, `human_control` (if needed), and the flags above.

### 5.6 Rules baseline governance

The baseline prior table in `config/scoring.yaml` (`rules_baseline`) is reviewed by both AI agents and humans. Humans have the final say.

- **Any change by an AI agent must state its reasoning**: add an entry to `config/baseline_changelog.md` (date, agent, old value, new value, reason, evidence such as which test or case file motivated it) in the **same commit/PR** as the change. A change without a changelog entry is rejected in review.
- The other agent reviews every baseline change like code. Disagreements go to `coord/DISPUTES.md`.
- Humans may edit the table directly; a short changelog line is appreciated but not required.
- The UI shows the current table and the date of its last change.

Thresholds and weights are **hypotheses**, not calibrated values. Keep them in config, document them, and show them in the app.

---

## 6. Suggested repo layout

```
case_files/          read-only case material
config/              models.yaml, scoring.yaml, baseline_changelog.md
src/
  validate/          schema + logical validation
  scoring/           small-model runners, evidence verifier, rules_baseline.py, arbiter, aggregation
  constraints/       automation_policy enforcement
  kpi/               formulas from CALCULATION_RULES.md
  to_be/             scenario loading, validation, application
  report/            output generation
  app/               FastAPI app: main.py, routes/, templates/, static/, i18n/ru.json
requirements.txt
README.md            how to install and run the app
tests/               pytest; public tests P01–P16 mapped 1:1, plus API tests
coord/               agent coordination (section 7)
AGENTS.md
```

Adjust if the human prefers another structure, but keep the separation: **validation, scoring, constraints, KPI** are separate modules, and `app/` only wires them together.

---

## 6a. Web app requirements

Mandatory MVP from the case README. The UI must support all of these:

1. Upload a process JSON; show schema errors and logical errors in plain language (P06, P07).
2. Visualize the As-Is as a linear graph built from the input data (P01). No hardcoded P001 layout.
3. Show per-step signals (times, waiting, `error_rate`, policy) and the AI-suitability score with its rationale; or clearly say "no significant problems" when that is the honest answer (P09).
4. Show the recommended technology per step with justification, limitation, and effect hypothesis; show `human_control` for `human_review` steps.
5. Build the To-Be without changing the graph; show a visual As-Is vs To-Be comparison.
6. Let the user edit step times (direct value **or** factor, never both), monthly volume, and hourly rate. KPIs recalculate deterministically. The original As-Is is never overwritten, and a Reset button restores it. Show a clear banner when scenario conditions (`comparison_context`) are active.
7. Accept `scenario_P001_to_be.json`-style files and show validation errors for bad ones (P11, P13).

Engineering rules for the app:

- **Thin API layer.** Routes only call `src/` modules (validate, scoring, constraints, kpi, to_be, report). No business logic inside routes or JS.
- **KPIs are computed on the server** with the published formulas. The frontend only displays them.
- **State:** the As-Is snapshot is stored server-side (or in-memory per session) as immutable; To-Be is a separate copy. No database needed for the MVP.
- **Graceful degradation:** if no model server is reachable, the app must still start and work (validation, graph, KPIs, To-Be calculator). Scoring then falls back to a deterministic rule-based baseline, clearly labeled `source: "rules_fallback"` in the UI. A dead model must never crash the demo.
- **Slow model calls** run in the background or with a progress indicator; the UI never freezes.
- **Run command:** `uvicorn src.app.main:app --reload`. Keep it documented in `README.md` (repo root), together with install steps (`pip install -r requirements.txt`).
- **Language: Russian (decided).** All UI text is in Russian, kept in one translations file (`src/app/i18n/ru.json`, keys not hardcoded strings in templates/JS) so other languages can be added later. Validation errors, KPI labels, and rationales shown to the user are Russian. Scoring prompts instruct models to write rationales in Russian, while evidence quotes stay **exact in the original input language** (never translated, or the substring check fails). Check early that the chosen small models write acceptable Russian; log findings in `coord/HANDOFF.md`.
- Show the thresholds and algorithm used for problem detection in the UI or an "About" page. The case requires that teams disclose them.
- No external CDN dependency that breaks offline use if avoidable. Vendor small JS libs into `src/app/static/`.

---

## 7. How the two of you work together

### Roles

- **Agent A, Driver:** plans and implements features, writes the code and its tests, opens PRs.
- **Agent B, Challenger:** independently reviews every PR, writes adversarial tests, and hunts for violations of sections 2–5. B also implements work when A is blocked or when the human assigns it.

Roles apply per task. The human may swap them.

### Coordination files (`coord/`)

| File | Use |
|---|---|
| `TASKS.md` | Task list. Format: `[id] title: owner: status (todo / doing / review / done)` |
| `HANDOFF.md` | Short notes at the end of each work session: what changed, what is next, what is risky |
| `QUESTIONS.md` | Questions and ambiguities for the **human**. Never decide these silently |
| `DISPUTES.md` | Unresolved A-vs-B disagreements (see below) |

Read `TASKS.md` and `HANDOFF.md` before starting. Update them before stopping.

### Git workflow

- Never push to `main`. Work on branches: `a/<task-id>-slug` or `b/<task-id>-slug`.
- One task = one branch = one PR. Keep PRs small.
- **Claim before you start:** set the task to `doing` with your name in `TASKS.md` and push that first. Don't touch a task the other agent has claimed.
- **Do not edit the same files concurrently.** If you must, coordinate through `HANDOFF.md` first.
- **A PR is merged only after the other agent approves**, or the human overrides.
- Commit messages: `<task-id>: short imperative summary`.

### Review protocol (Challenger)

For every PR, B checks and states the result of each:

1. Do the tests pass, and do new tests cover the change?
2. Are any golden rules (section 2) violated? In particular: LLM doing arithmetic, mutated As-Is, hardcoded example values, `error_rate` used in time, thinking plus strict JSON in one call.
3. Is `automation_policy` enforced in code?
4. Do the relevant `TESTS_PUBLIC.md` cases still pass?
5. Try to break it: invalid input, empty fields, 30 steps, `manual_only` everywhere, a fully-optimized process like P003, model returning garbage.

Reviews are written in the PR. Be specific (file, line, failing case). **Do not rubber-stamp.** Agreeing without checking is a failure. Agent A, in turn, doesn't take offense and doesn't "fix" things by weakening tests.

### Disagreements

1. State your position and evidence in the PR thread (max a few sentences).
2. One round of discussion each. Check the case files first, since they usually settle it.
3. Still stuck → log it in `coord/DISPUTES.md` with both positions and **stop**. The human decides. Don't merge around it.

### Communication style

Be concise, factual, and concrete. Say what you verified versus what you assumed. Flag uncertainty. If you didn't run the tests, say so.

---

## 8. Testing and Definition of Done

A task is done when:

- Code is merged via an approved PR.
- Unit tests exist and pass. Public tests P01–P16 are mapped in `tests/`. The technical ones (P01–P08, P11–P13, P16 plus formulas) must pass automatically. Use `expected_public_metrics.json` as the reference.
- Model-calling code is tested with **mocked model responses** (no network or GPU needed in CI), including malformed-output and disagreement paths.
- For web-facing changes: API routes have tests (FastAPI `TestClient`), and the feature was manually checked in the browser (or say you couldn't).
- `TASKS.md` and `HANDOFF.md` are updated.

Check numbers against the case's worked example: P001 As-Is = 68 active / 245 waiting / 313 cycle minutes.

---

## 9. Don'ts

- Don't edit `case_files/`.
- Don't hardcode model names, thresholds, or P001-specific numbers.
- Don't let any LLM compute KPIs, aggregate scores, or enforce policy.
- Don't treat "uses an LLM" as a goal. Rules and simple ML are fine if they work better. The case explicitly doesn't reward LLM use for its own sake.
- Don't recommend automation for a step just to show an improvement. "No change" and `manual` are first-class answers.
- Don't commit secrets, API keys, or model weights.
- Don't make silent assumptions about unclear requirements. Ask via `coord/QUESTIONS.md`.
