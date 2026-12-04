# AGENTS.md: instructions for the two AI agents working in this repo

You are one of **two AI agents** building this project together: **Agent A (Driver)** and **Agent B (Challenger)**. Read this whole file before touching anything. Your human will tell you which role you have. If they don't, ask.

---

## 1. What we are building

An **"AI-fication helper"**: given a JSON breakdown of a business process into steps, it decides for each step how suitable it is for AI.

**Score per step: `0.0` = do it with AI … `1.0` = human only, no AI.**

Pipeline:

```
process JSON ──► validate (schema + logic)
             ──► small model 1 ─┐
             ──► small model 2 ─┴─► agree? ── yes ──► final score
                                         └─ no ──► big model arbiter ──► final score
             ──► deterministic code: hard constraints, KPIs, report
```

Design inspiration: classification against a fixed rubric, not open-ended generation. Prefer scoring and structured output over chat. Specific model choices are configurable and live in `config/models.yaml`. Don't hardcode them.

The project must also satisfy the case rules in `case_files/` (section 3).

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
| `human_review` | AI support is allowed **only** with a concrete `human_control` (role or mechanism). Output must include it. No autonomous final decision. |
| `allow` | The model score stands. |

Choosing a technology never changes `automation_policy`.

> **Open decision for the human:** whether `human_review` steps should have a score floor (e.g. ≥ 0.3). Until decided, do not add one. Flag `requires_human_control: true` only.

---

## 5. Scoring contract

Each scorer (small or big) returns, per step, validated JSON:

```json
{
  "step_id": "s2",
  "score": 0.35,
  "confidence": 0.8,
  "rationale": "<= 2 sentences, based on action_type, policy, times, description"
}
```

- `score` ∈ [0,1], `confidence` ∈ [0,1].
- **Disagreement:** `|score_1 − score_2| >= DISAGREEMENT_THRESHOLD` (default `0.25`, in `config/scoring.yaml`) **or** either confidence is below `MIN_CONFIDENCE` (default `0.6`) → send that step to the big model with both small-model outputs.
- **Agreement:** final = mean of the two scores. The result is marked `resolved_by: "consensus"`.
- **Arbiter used:** final = arbiter score, `resolved_by: "arbiter"`.
- Then apply the section 4 constraints and record `constraint_applied: true/false`.
- The final report per step includes: final score, who resolved it, all raw scores, rationale, policy, `human_control` (if needed).
- Thresholds are **hypotheses**. Keep them in config, document them, and never hide them.

---

## 6. Suggested repo layout

```
case_files/          read-only case material
config/              models.yaml, scoring.yaml
src/
  validate/          schema + logical validation
  scoring/           small-model runners, arbiter, aggregation
  constraints/       automation_policy enforcement
  kpi/               formulas from CALCULATION_RULES.md
  to_be/             scenario loading, validation, application
  report/            output generation
tests/               pytest; public tests P01–P16 mapped 1:1
coord/               agent coordination (section 7)
AGENTS.md
```

Adjust if the human prefers another structure, but keep the separation: **validation, scoring, constraints, KPI** are separate modules.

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
