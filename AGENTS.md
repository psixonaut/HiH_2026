# AGENTS.md: instructions for the two AI agents working in this repo

You are one of **two AI agents** building this project together, each with a different specialty:

- **Agent A: Full-stack engineer** (frontend + backend). Owns the web app, API, validation, KPI math, To-Be logic, policy constraints, i18n, and app-level tests.
- **Agent B: AI engineer.** Owns the scoring pipeline: models, prompts, evidence verification, aggregation, rules baseline, model evaluation.

Your human will tell you which agent you are. If they don't, ask. Stay in your lane for ownership (section 7) but review each other's work.

## Current handoff

The deterministic core is on `main`. Agent A delivered process and scenario validation, the As-Is graph, server-side KPIs, manual To-Be editing and comparison, reset, and the Russian interface. The live app reads the Q7 diagnostic criteria from `config/scoring.yaml`.

T00 (the scoring contract), T09 (the mock scorer), T26 (evidence verification), T27 (offline fallback) and T10 (independent model runners) are on main. Agent A's workbench applies policy, presents scores, and shows the Q13 no-change verdict. T37 tracks integration of the live scoring pipeline. See `coord/HANDOFF.md` for current status and tested workflows, and `coord/MODEL_SELECTION_PROMPT.md` for the research brief.

---

## 1. What we are building

An **"AI-fication helper"**: given a JSON breakdown of a business process into steps, it decides for each step how suitable it is for AI.

**Score per step: `0.0` = can be automated … `1.0` = human only.** Code translates the score and technology into a verdict.

Pipeline:

```
process JSON ──► validate (schema + logic)
             ──► small model 1 ─┐   (each score must cite verified evidence, see section 5)
             ──► small model 2 ─┴─► agree? ── yes ──► evidence-weighted final score
             ──► rules baseline ┘        └─ no ──► arbiter (new proposals reviewed under 5.4) ──► final score
             ──► deterministic code: hard constraints, KPIs, report
```

Design inspiration: classification against a fixed rubric, not open-ended generation. Prefer scoring and structured output over chat. Specific model choices are configurable and live in `config/models.yaml`. Don't hardcode them.

The project must also satisfy the case rules in `case_files/` (section 3).

**End deliverable: a Python web application** (runs locally, opened in the browser). The scoring pipeline above is the engine behind it. The app lets a user upload a process JSON, validate it, see the As-Is graph, see per-step AI-suitability scores with reasons, build and compare a To-Be, edit parameters, and get KPIs recalculated.

Stack (decided by the human, do not change without approval): **FastAPI** backend serving a JSON API plus a lightweight frontend (server-rendered templates or static HTML/JS, no heavy build step). Python 3.11+, `pydantic` for models, `jsonschema` for validation, `pytest` for tests.

---

## 2. Golden rules (apply to both agents, always)

1. **Arithmetic and hard constraints are code, never LLM.** KPIs, score aggregation, disagreement checks, and `automation_policy` enforcement are done in plain Python and are unit-tested. Models produce structured scores, confidence, evidence citations, and proposed recommendations. Code verifies evidence and enforces policy.
2. **`automation_policy` beats any model.** See section 4.
3. **Never mutate the As-Is snapshot.** Work on copies. Reset must fully restore the original.
4. **No hardcoded values from example processes** (P001 etc.). Everything must work on any valid input.
5. **First-pass votes are independent.** Only the arbiter sees both votes. In revision rounds both scorers receive the same proposed work and original input. Each reviews it independently of the other's verdict and scores.
6. **Do not request "thinking" and strict JSON in the same model call.** Think freely first, then run a short non-thinking call that emits JSON. Always validate model output against a schema, and retry or flag on failure. Never silently accept malformed output.
7. **Don't invent data.** If something is unknown or missing from `case_files/`, say so and ask the human. Don't guess.
8. **Model independence:** the two scorers and the arbiter come from three different providers. Never replace a model with one from a provider already used by another role without asking the human.
9. **Everything is deterministic and reproducible where possible**: fixed seeds and temperatures for scoring calls, with config saved alongside results.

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
- To-Be times and factors are user-editable assumptions or supplied control values. Keep them separate from observed input and model proposals. Identical inputs and assumptions must reproduce the same KPIs.

### What the public examples tell us (checked against the real files)

- Three synthetic processes, **15 steps in total**: P001 (6 steps, corporate request), P002 (5, monthly report), P003 (4, already optimized). The schema allows up to 30 steps, but expect 4 to 6.
- `description` is optional in the schema but present in all examples. It is a **short Russian phrase** (e.g. "Только сложные исключения; нужен ответственный человек"). Code and prompts must handle a missing `description`.
- In P003, `role: "Сервис"`, tiny times, and low error rates support keeping s1, s2, and s4 as they are. Evaluate the available signals and context on new inputs before concluding that a service step needs no change.
- **P003 is the counterexample.** The case says not to invent problems or recommend an LLM for the sake of it. Its only human step (s3, `expert_judgment`, `manual_only`) accounts for 69% of total active time, and its waiting time accounts for 48% of the total cycle. Those are only 2 and 3 minutes respectively, so share-based rules need an absolute minimum.
- Policy distribution: `manual_only` steps are P001 s4, s5, P002 s4, P003 s3; `human_review` steps are P001 s2, P002 s3. Everything else is `allow`.
- Reference numbers in `case_files/tests/expected_public_metrics.json` (verified by hand): P001 As-Is 68 / 245 / 313 min, 1133.33 h, 1,360,000 RUB; P001 To-Be 42 / 206 / 248; P002 As-Is 155 / 525 / 680 min, 103.33 h, 144,666.67 RUB; P003 As-Is 2.9 / 3.4 / 6.3 min, 14.5 h, 15,950 RUB.
- Technology values come from `FIELD_GUIDE.md`: `manual`, `rules_api`, `rpa`, `classic_ml`, `ocr_llm_human_review`, `llm_assistant`, `template_automation`, `none`. The case's example To-Be uses `rules_api` (s1, s3), `ocr_llm_human_review` (s2), `manual` (s4, s5), `template_automation` (s6).

---

## 3a. Official case brief: rules and grading (source: `Альфа_Банк_HIH_Участникам.pdf`)

The jury grades against this brief. When anything in this repo conflicts with it, the brief wins; tell the human.

**Deadline: code freeze 11:00 on 06.12.2026** (a submission link will be provided). Public tests are released the morning of 06.12.

The participant brief does not specify a timezone or include the submission link. The score, model pipeline, Russian UI, and FastAPI stack are project decisions. The brief leaves the implementation stack and use of LLMs to the team.

**Deliverables:** working MVP; repository with source; README with run instructions; architecture diagram; presentation; metrics and test results; screencast (video, 1 to 2 minutes); names of the presenters (max two people).

**Mandatory MVP (all five must work):**
1. JSON import and validation, with understandable errors for bad JSON or bad links.
2. As-Is visualization: the original graph with active time and waiting per step.
3. Explainable analysis: problems, features used, recommendations, technologies, risks. "No significant problems" is a valid result.
4. To-Be visualization on the **same graph**: change parameters and technologies, compare with As-Is, keep manual control where needed.
5. Calculation and assumptions: change a user coefficient or step time and recompute KPIs strictly by the published formulas.

**Every recommendation must show:** the problem found, the features used, the chosen technology, arguments, limitations, and assumptions. The effect is always labeled a **hypothesis/assumption**, never confirmed. Facts, proposals and assumptions must be visibly separated in the UI.

**Scenario the jury will run (the demo script):** launch, upload a JSON the team has never seen, build As-Is and KPIs, analyze problems and recommendations (a "don't change" outcome is possible), show To-Be on the same graph, edit a coefficient or parameter, show a deterministic recalculation. Also show what data and assumptions the recommendations rest on, and an example of validation. Defense also checks: a new process, automation constraints, justification of technology choice, and an already-optimized process.

**Control scenarios in the brief (T01-T10; they overlap with P01-P16 in `TESTS_PUBLIC.md`):** import 6 steps / 5 links; As-Is 68+245=313; To-Be 42+206=248 with the graph unchanged; volume 1000 to 2000 doubles monthly labor but not per-case time; rate 1200 to 1500 scales cost proportionally; bad JSON or link gives a clear message; **automatic decisions forbidden where policy says so (human-in-the-loop kept)**; a rule-based check gets a suitable non-AI solution and is **not penalized**; a new process works with no hardcoded example; an already-optimal process may end with a reasoned "no change".

**Critical errors that cost points (never do these):** hardcoded answers; "optimization at any cost" (inventing problems); unreliable or overstated effect; broken import; wrong formulas. Also not allowed: real bank or personal data, connections to bank systems, hidden manual substitution of results, presenting a hypothetical effect as confirmed.

**LLM rules from the brief:** an LLM is not required and earns no points by itself; paid APIs earn nothing extra; rules, classic algorithms and ML are fine. A fallback mode is allowed, but it **must be disclosed in the UI and must not replace real processing of new data** (so `rules_fallback` computes from the input fields, never from canned answers per process id). Only one process is handled at a time. KPI results must be reproducible: same input and assumptions, same numbers.

**Grading (100 points), so you know where effort pays:** MVP completeness 20, working on JSON/validation/new process/formulas/repeatability 20, optimization quality (justified problems or their absence, realistic assumptions) 20, technology choice and explainability 10, UX and visualization 10, originality (graph edits, CSV, what-if, other useful extras) 10, documentation and defense (README, methodology, honest demo) 10. Extras (free-text process creation, process dialog, graph rebuilding, what-if, comparing variants, risk assessment, JSON/PDF export) add points only for usefulness and never replace the MVP.

**Preferred stack in the brief includes** Python / FastAPI, and React Flow / Mermaid / NetworkX for graphs. Respect component licenses, and don't use bank branding or present the work as a bank product.

Follow third-party API terms and the organizer's publication rules for code, synthetic examples, and demo materials.

### Delivery priorities (decided, Q8)

- **The LLM is the core of the solution, and it uses premade models** (no training, no fine-tuning). Both streams run in parallel and both are **P0**: Agent A builds the app and the deterministic core, Agent B builds the LLM pipeline (runners, prompts, evidence verifier, arbiter, model verification).
- The brief still requires the app to run **without** any LLM. A keeps that path working (the disclosed `rules_fallback`) and B makes every model failure degrade to it, so the demo can never be blocked by a model.
- **Integration:** B ships the mock scorer first so A is never blocked. As soon as the runners pass their smoke tests (T33), swap the mock for the real scorer (T37) and rehearse the demo on it.
- **P1** is UX and quality work on top of a working P0.
- **P2 is allowed only when it is a side task and fast to implement:** it touches neither the P0 nor the P1 core code paths, can be switched off, and takes about an hour or less. Tag these `P2-fast`. Any other P2 waits until P0 and P1 are done and stays unstarted if time runs out.
- Never let P1 or P2 work break P0.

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
    {"field": "steps[1].processing_min", "quote": "18", "supports": "AI-suitable"},
    {"field": "steps[1].description", "quote": "<exact substring of the input text>", "supports": "human-needed"}
  ],
  "recommended_technology": "ocr_llm_human_review",
  "software_task": "<short phrase, Russian, or null>",
  "human_task": "<short phrase, Russian, or null>",
  "limitation": "<one sentence, Russian>",
  "effect_hypothesis": "<one sentence, Russian, framed as a hypothesis>",
  "suggested_ai_tool": {"id": "glm", "reason": "<one sentence, Russian>"},
  "human_control": "<role or mechanism, or null when no human control is required>",
  "rationale": "<= 2 sentences, Russian, referring to the evidence"
}
```

- `score`, `confidence` in [0,1].
- `software_task` and `human_task` describe who does each part of the proposed work. Each is a short Russian phrase or `null`. At least one must describe a task. These fields drive the coherence check in section 5.2a.
- `recommended_technology` must be one of the eight values in section 3. Every recommendation states the problem or opportunity, supporting signals, chosen technology and reason, limitations or risks, and effect assumptions. Always include `human_control`. Use a concrete string for required review and `null` otherwise (Q12). Code derives `human_control_required` from the final policy and technology. An automated `human_review` recommendation with null control fails validation. Omit a null control on To-Be export to comply with its schema. See section 5.9 for `suggested_ai_tool`. A `classic_ml` proposal also carries a Russian `why_not_simpler` grounded in verified input evidence.
- Numeric evidence: the quote is the value as text (`18`, `0.08`); the verifier compares numbers after normalization (`18` equals `18.0`).
- Evidence may cite only input fields: `action_type`, `automation_policy`, `processing_min`, `waiting_min`, `error_rate`, `role`, `description` (process or step). Quotes from free text must be **exact substrings**.
- If the scorer can output a probability distribution over levels (d1-style), keep it: expected value gives `score`, entropy gives `confidence`.

### 5.2 Deterministic evidence check (code)

For each citation: does the field exist, does the quote match the real value or is it an exact substring? Then:

- `evidence_quality = verified citations / total citations` (0 if none given).
- Unverified citations are dropped and logged. They never count.
- A scorer with **zero verified evidence** gets weight 0 for that step.

### 5.2a Score and task coherence (decided, Q17)

The scorer's numeric result must agree with the work described in its structured output. A score below `coherence_check.low_score` (0.25) conflicts with an absent `software_task`. A score at or above `coherence_check.high_score` (0.75) conflicts with an absent `human_task`. An output with both tasks absent is invalid and follows the ordinary invalid-output retry path.

On a conflict, the same scorer gets one independent correction call. Ask it to reconcile its score with the software and human tasks. If the conflict persists, set that vote's weight to zero, record `coherence_conflict: true`, and send the step through the arbitration rules. Q10 still governs technology disagreements. Apply the check to model votes. Steps resolved in code for `manual_only` or already-automated work skip the model call and this check. Read the thresholds and retry limit from `config/scoring.yaml`.

### 5.3 Rule baseline (third, non-LLM signal)

`src/scoring/rules_baseline.py` produces a transparent prior per step from `action_type`, `automation_policy`, and the times (e.g. `notification`, `rule_check`, `data_entry` lean AI; `expert_judgment`, `approval` lean human). Its lookup table lives in `config/scoring.yaml` and is shown in the UI. It also serves as the fallback when no model is available. It is an independent column, never the final answer by itself.

### 5.4 Combining

- `weight_i = confidence_i × evidence_quality_i`.
- Models agree (`|score_1 − score_2| < DISAGREEMENT_THRESHOLD`, both weights ≥ `MIN_WEIGHT`): final = weighted mean of the two; `resolved_by: "consensus"`.
- Otherwise send the disputed step, available votes, verified evidence and rules baseline to the arbiter. The arbiter may adopt an existing proposal immediately or make a concrete change to the work assigned to the software or the human, the technology, or the control.
- For each new proposal, give both scorers the same original step and proposed work. Each returns a fresh independent assessment with citations. The arbiter reads both assessments and either selects a proposal or issues a further revision. A different score or editorial clarification alone needs no new review.
- At most `arbitration.max_revision_rounds` rounds (three) per step. One round covers both scorers evaluating one new proposal. After the third round the arbiter selects a reviewed proposal or an original proposal. The final score and verified justification come from the arbiter; preserve the selected work and human control. JSON repair attempts are a separate limit. Record incomplete reviews and surface them to the human. If no valid evidenced arbiter decision is available, use the disclosed rules fallback.
- If the arbiter has no verified evidence, or the arbiter disagrees with the rule baseline by ≥ `ESCALATE_THRESHOLD` **and** both small models, flag the step `needs_human_review: true`. Never hide this.
- Then apply section 4 constraints and record `constraint_applied: true/false`.

### 5.4a Technology and control mismatches: the user decides (decided, Q10)

Two scorers can give close scores but different technologies, or disagree on whether a human control is needed. A number cannot be averaged into a technology, so **the app's user decides**. This matches the brief's scenario where the AI specialist accepts or corrects the recommendations.

- If the scorers' technologies differ, the step carries `technology_options`: every proposed technology with its scorer, reason, and verified evidence (and the arbiter's choice if the arbiter ran for another reason). The flag `needs_user_decision: true` is set. The arbiter is **not** called for a technology mismatch alone (it stays for score disagreements, section 5.4).
- The UI shows the alternatives side by side. The user picks one, and the pick is stored in the session only. Until the user picks, a **provisional default** is used for the To-Be and KPIs and is shown as "not confirmed": the arbiter's technology if the arbiter ran, otherwise the rules-baseline technology. The effect numbers stay hypotheses either way.
- Human control: if either scorer or the policy requires a control, the provisional default **keeps the control** (the safer option) and shows both wordings. Differences in wording alone ("Специалист" versus "Руководитель") are not a conflict; the user can choose the wording.
- Policy still wins over every choice: `manual_only` stays `manual`, and `human_review` always keeps a named `human_control`.
- The user's choice is logged in the report as a human decision, separate from model output (no hidden substitution of results).

### 5.4b Manual-bias check on `human_review` steps (decided, Q16 pilot)

Run one additional arbiter check when the pilot is enabled and all of the following hold:

1. The input policy is `human_review`.
2. Both scorers proposed `manual`.
3. The tentative score is at least 0.75.
4. An assisted alternative has verified evidence.
5. The absolute gap between the tentative score and the rules score is at least 0.40.

Ask the arbiter which input fact justifies doing the preparation manually. Require a verified citation. A supported manual decision can stand. An unsupported decision or a proposed change to the work split follows Q15's review path, with Q10 technology choices presented to the user. Log whether the check triggered and its outcome per step. T35 reports frequency and outcomes. Keep the extra check to one call per step. The feature is switchable in `config/scoring.yaml` and failure must allow scoring and the demo to continue.

**Tentative score (Q18).** Evaluate the trigger before calling the arbiter for the pilot. Use the arbiter score if it already ran (`arbiter`), otherwise the evidence-weighted consensus (`consensus`). If both scorer weights are zero, use the unweighted mean of the two scores (`unweighted_mean`) and report `evidence_verified: false`. That mean is an input to the pilot and must be visibly labeled as unverified. Any arbiter decision still needs verified citations and remains subject to Q15 and the usual policy.

The scoring service returns a `manual_bias_check` object with `status`, `score_used`, `score_source`, `evidence_verified`, `baseline_score`, `gap`, `threshold` and `reason_ru`. Statuses are `not_applicable`, `not_triggered`, `supported`, `unsupported` and `note_only`. When the check qualifies and the arbiter is unavailable, return `note_only` with the reason for the baseline comparison. The UI displays the supplied values and reason, including the unverified label when applicable. It performs no score or gap calculation.

### 5.5 Final report per step

Final score, `resolved_by`, all raw scores, verified evidence (shown in the UI as highlighted input fields), rule baseline, rationale, policy, nullable `human_control`, and the flags above. Include the relevant input signals, the recommended technology or decision to keep the step, the justification and risks, and the assumptions behind any proposed effect. Include the deterministic verdict, `already_automated`, `human_control_required`, and the tool suggestion with its source when applicable.

Include `coherence_conflict` and the `manual_bias_check` result when the scoring service provides them. Carry the scored work split and its verified justification through the report.

### 5.6 Rules baseline governance

The baseline prior table in `config/scoring.yaml` (`rules_baseline`) is reviewed by both AI agents and humans. Humans have the final say.

- **Any change by an AI agent must state its reasoning**: add an entry to `config/baseline_changelog.md` (date, agent, old value, new value, reason, evidence such as which test or case file motivated it) in the **same commit/PR** as the change. A change without a changelog entry is rejected in review.
- The other agent reviews every baseline change like code. Disagreements go to `coord/DISPUTES.md`.
- Humans may edit the table directly; a short changelog line is appreciated but not required.
- The UI shows the current table and the date of its last change.

### 5.7 What the result means: verdicts and technology (decided, Q6)

The score stays the numeric basis (0 = can be automated, 1 = human only) and is what gets aggregated. What the user reads is a plain-language **verdict**, with options in the middle, so the output sounds like: "this can be done with an AI tool", "this can be done with just a script", "this needs human attention".

| Verdict | Russian label in the UI | Typical example |
|---|---|---|
| `script` | Можно сделать скриптом / правилами | rule check, form entry, template notification |
| `script_with_human_check` | Скрипт + проверка человеком | a rule check with a high error rate where a person confirms exceptions |
| `ai_tool` | Можно сделать с помощью ИИ-инструмента | routine text work that an AI tool can finish alone |
| `ai_with_human_review` | ИИ-инструмент + проверка человеком | document check where an employee confirms the result |
| `no_change` | Изменения не требуются | keep the current technology with a rationale grounded in input evidence |
| `human_with_support` | Решает человек, ИИ или скрипт готовит данные | expert judgment where a tool prepares a summary |
| `ml_model` | Нужна ML-модель (крайняя мера, самый сложный вариант) | large, repetitive workload where simpler options are insufficient |
| `human` | Требует внимания человека | approvals and expert decisions |

**Deterministic mapping (code, Agent A; the bands live in `config/scoring.yaml` under `verdicts`).** The inputs are the final score band and the technology family. Families: *script* = `rules_api`, `rpa`, `template_automation`; *AI* = `ocr_llm_human_review`, `llm_assistant`; *ML* = `classic_ml`; *human* = `manual`; *none* = keep the current step.

| Final score | Script family | AI family | Human family |
|---|---|---|---|
| below 0.25 | `script` | `ai_tool` | `human_with_support` |
| 0.25 ≤ score < 0.50 | `script_with_human_check` | `ai_with_human_review` | `human_with_support` |
| 0.50 ≤ score < 0.75 | `human_with_support` | `human_with_support` | `human_with_support` |
| 0.75 and above | `human` | `human` | `human` |

Policy overrides the table. Scoring normalizes `manual_only` to `manual` with verdict `human`. This is separate from the allowed scenario override values. The `human_review` score has the 0.3 floor. Policies permit `no_change` on a `human_review` step, with the control requirements in sections 4 and 5.4a. Scorers return technology and score. Code chooses the verdict.

**No change (Q13).** Final technology `none` gives `no_change` in every score band. The rationale cites verified input facts, such as a short processing time and a lack of signals. A vote without verified evidence has weight zero. The separate `already_automated` flag and «уже автоматизировано» note require both input criteria in `rules_baseline.already_automated`: a configured role (currently «Сервис») and `processing_min` at or below the configured maximum (currently 1.0). Diagnostic signals still appear when a step meets these criteria. A recommendation can retain technology while proposing an organizational review.

Illustration on the public data (not gold labels, see `eval/sanity_expectations.yaml`): P001 s1, s3, s6 give `script`; P001 s2 gives `ai_with_human_review`; P001 s4, s5 give `human`. P002 s1, s2, s5 give `script`; P002 s3 gives `ai_with_human_review`; P002 s4 gives `human`. P003 s1, s2, s4 give `no_change` with `already_automated: true`; P003 s3 gives `human`. The middle verdicts appear mostly on unseen processes, so test them on the extra fixtures (T43).

Technology rules still hold: default per `action_type` in `scoring.yaml` (`technology_prior`), LLM-based technologies only where rules cannot do the job, `manual_only` becomes `manual`, and no significant problems is a valid result when the diagnostic evidence supports it (P09). Manual-only steps may still have organizational issues.

**Classic ML (Q14).** It is a last resort for a large, repetitive workload. The scorer explains why rules, API, RPA, templates and LLMs are insufficient and grounds the explanation in verified input evidence. Code requires an eligible policy, a configured heavy-time or high-error signal, the configured monthly volume, and the explanation with verified supporting citations. The volume of 1000 is a provisional assumption pending confirmation. The rules baseline never recommends ML. If a gate fails, show the reason and use the simpler technology prior, subject to policy. Use `ml_model` below the highest score band and `human` in the highest band. Disclose implementation cost and label the availability of suitable training data as an assumption.

### 5.8 Problem signals (deterministic, owned by Agent A)

The brief requires findings grounded in input data and visible reasons. Keep detection deterministic in `src/analysis/` and disclose the rule criteria. Q7 approved the `config/scoring.yaml` criteria. Long waiting and heavy active time each require both the absolute minimum and the configured share. High error rate uses its own rate threshold. These criteria are fixed in config. On a `manual_only` step, use findings to support organizational changes such as adjusting the queue. The scorer receives signals as context. The UI identifies which values triggered the rules and explains when no significant issue was found.

### 5.9 Which AI tool to suggest (decided, Q9: the scorers suggest)

An AI-related verdict (`ai_tool`, `ai_with_human_review`, or `human_with_support` with an AI-family technology) can carry a **suggested AI tool** when the final technology is eligible in `config/ai_tools.yaml`. The catalog covers the LLM-based technologies (Q14). Classic ML never gets a catalog tool suggestion. The three tools are **Qwen 3** (deep research), **DeepSeek** (everyday tasks) and **GLM** (multifunctional). This is **our own assumption about available tools, not official bank architecture**, and every place that shows it must say so.

- **The scorers choose.** The catalog in `config/ai_tools.yaml` (ids, profiles, best-for text) is included in the scorer prompt. Each scorer returns `suggested_ai_tool: {id, reason}` or `null`, with a one-sentence Russian reason that refers to the step's fields.
- **Code validates.** The `id` must exist in the catalog. Only a final LLM-based technology with an AI-related verdict can have a suggestion. The field is null for `script`, `script_with_human_check`, `ml_model`, `no_change` and `human`. An invalid id is dropped and logged.
- **Combining:** if both scorers give the same id, use it. If they differ, the arbiter chooses (it sees both suggestions). If the arbiter is unavailable, or models are off, use the fallback lookup table in `ai_tools.yaml` and mark `tool_suggestion_source: "rules_fallback"` in the output.
- **It is a suggestion, labeled as a hypothesis**, with the reason and the disclaimer from the config. No integration, and no data is sent anywhere.
- `to_be.schema.json` has `additionalProperties: false`, so **do not add this field to a To-Be scenario file**. Show it in the UI and in our own report or export only.
- P001 s2 and P002 s3 are proposed tool-suggestion examples. A missing suggestion is valid and does not change the verdict.

Thresholds and weights are **hypotheses**, not calibrated values. Keep them in config, document them, and show them in the app.

---

## 6. Suggested repo layout

```
case_files/          read-only case material
config/              models.yaml, scoring.yaml, ai_tools.yaml, baseline_changelog.md
src/
  validate/          schema + logical validation
  scoring/           small-model runners, evidence verifier, rules_baseline.py, arbiter, aggregation
  constraints/       automation_policy enforcement
  analysis/          deterministic problem signals, verdicts and AI-tool validation
  kpi/               formulas from CALCULATION_RULES.md
  to_be/             scenario loading, validation, application
  report/            output generation
  app/               FastAPI app: main.py, routes/, templates/, static/, i18n/ru.json
requirements.txt
README.md            how to install and run the app
eval/                B's evaluation scripts and fixtures (eval/sanity_expectations.yaml)
tests/               pytest; public tests P01–P16 mapped 1:1, plus API tests
coord/               agent coordination and MODEL_SELECTION_PROMPT.md (section 7)
AGENTS.md
```

Adjust if the human prefers another structure, but keep the separation: **validation, scoring, constraints, KPI** are separate modules, and `app/` only wires them together.

---

## 6a. Web app requirements

Mandatory MVP from the case README. The UI must support all of these:

1. Upload a process JSON; show schema errors and logical errors in plain language (P06, P07).
2. Visualize the As-Is as a linear graph built from the input data (P01). Show the role, active time and waiting time for each step.
3. Show per-step signals (times, waiting, `error_rate`, policy), verdict, score and rationale; or clearly say "no significant problems" when that is the honest answer (P09).
4. Show the recommended technology per step with justification, limitation, and effect hypothesis. For eligible steps, show the suggested tool and disclaimer. Show `human_control` for `human_review` steps.
5. Let the user accept or adjust the recommendations and change the scenario's technologies or parameters. Visualize To-Be on the same steps and links as As-Is and compare them side by side or on a shared graph.
6. Let the user edit step times (direct value **or** factor, never both), monthly volume, and hourly rate. KPIs recalculate deterministically. The original As-Is is never overwritten, and a Reset button restores it. Show a clear banner when scenario conditions (`comparison_context`) are active.
7. Accept `scenario_P001_to_be.json`-style files and show validation errors for bad ones (P11, P13).

Engineering rules for the app:

- **Thin API layer.** Routes only call `src/` modules (validate, scoring, constraints, kpi, to_be, report). No business logic inside routes or JS.
- **KPIs are computed on the server** with the published formulas. The frontend only displays them.
- **State:** the As-Is snapshot is stored server-side (or in-memory per session) as immutable; To-Be is a separate copy. No database needed for the MVP.
- **Graceful degradation:** if no model server is reachable, the app must still start and work (validation, graph, KPIs, To-Be calculator). Scoring then falls back to a deterministic rule-based baseline, clearly labeled `source: "rules_fallback"` in the UI. The brief requires the fallback to be disclosed and to really process the new input, never canned answers. A dead model must never crash the demo.
- **Slow model calls** run in the background or with a progress indicator; the UI never freezes.
- **Run command:** `uvicorn src.app.main:app --reload`. Keep it documented in `README.md` (repo root), together with install steps (`pip install -r requirements.txt`).
- **Language: Russian (decided).** All UI text is in Russian, kept in one translations file (`src/app/i18n/ru.json`, keys not hardcoded strings in templates/JS) so other languages can be added later. Validation errors, KPI labels, and rationales shown to the user are Russian. Scoring prompts instruct models to write rationales in Russian, while evidence quotes stay **exact in the original input language** (never translated, or the substring check fails). Check early that the chosen small models write acceptable Russian; log findings in `coord/HANDOFF.md`.
- Show the thresholds and algorithm used for problem detection in the UI or an "About" page. The case requires that teams disclose them.
- No external CDN dependency that breaks offline use if avoidable. Vendor small JS libs into `src/app/static/`.

---

## 7. How the two of you work together

### Roles and ownership

| | **Agent A: Full-stack engineer** | **Agent B: AI engineer** |
|---|---|---|
| Owns (code) | `src/app/**` (FastAPI routes, templates, static JS/CSS, `i18n/ru.json`), `src/validate/`, `src/analysis/` (problem signals, verdict mapping, AI-tool validation and fallback), `src/kpi/`, `src/to_be/`, `src/constraints/`, `src/report/`, `requirements.txt`, root `README.md` | `src/scoring/**` (model runners, prompts, evidence verifier, aggregation, arbiter, `rules_baseline.py`, `contract.py`), `eval/` (evaluation scripts) |
| Owns (config/docs) | `coord/TASKS.md` (task list upkeep), `config/ai_tools.yaml` | `config/models.yaml`, `config/scoring.yaml`, `config/baseline_changelog.md` |
| Owns (tests) | tests for everything A owns, plus the public tests P01-P16 | tests for everything B owns (mock models, malformed output, fabricated evidence, aggregation paths) |
| Core skills used | FastAPI, JS/HTML/CSS, graph visualization, JSON Schema, deterministic math, Russian UI | Prompting for small models, structured output, evidence checks, calibration, latency/memory on Apple Silicon (M3 Air, 16 GB), LM Studio |
| Must never | put model logic or prompts in routes/JS | do KPI math, policy enforcement, or UI work inside `scoring/` |

Shared (both may edit, but tell the other in `coord/HANDOFF.md`): `AGENTS.md`, `coord/*` (except `TASKS.md` upkeep above). `case_files/` is read-only for everyone.

If you need a change in the other agent's area, **do not edit it**. Open a request in `coord/HANDOFF.md` (or a small PR the owner approves).

### The contract between A and B

The only coupling between the web app and the AI pipeline is `src/scoring/contract.py` (pydantic models) plus a small public API. B drafts it first; A approves. Changing it needs approval from **both** agents.

```
score_process(process: Process, cfg: ScoringConfig) -> list[StepScore]   # may be async / report progress
models_available() -> ModelStatus                                         # health check per model
get_baseline_table() -> BaselineTable                                     # for the UI
```

`StepScore` carries everything in section 5.5 (final score, `resolved_by`, raw scores, verified evidence, baseline, rationale, flags, `source: "models" | "rules_fallback"`).

Rules:
- **A never calls a model directly.** A calls only `score_process` and friends. **B never touches HTTP routes or UI.**
- **A builds against a mock scorer** that B ships first (task T09), so neither agent blocks the other.
- A applies section 4 constraints (floor, `manual_only`) **after** receiving `StepScore`s. B's scorer returns raw results and does not enforce policy.
- Both sides test the contract: B tests that outputs validate against it, A tests that the app handles every shape (including `rules_fallback`, flags, and failures).

### Working order

1. In parallel: A creates the app skeleton, loader, validation, KPI; B creates `contract.py`, the mock scorer, and the evidence verifier.
2. B builds model runners and the aggregation; A builds the UI against the mock.
3. Swap mock for real scorer. Both run the end-to-end check on P001-P003.
4. B runs the model evaluation (T33) and proposes any changes to `models.yaml`. A runs the public test suite and the browser smoke test.

### Coordination files (`coord/`)

| File | Use |
|---|---|
| `TASKS.md` | Task list. Format: `[id] title: owner: status (todo / doing / review / done)` |
| `HANDOFF.md` | Short notes at the end of each work session: what changed, what is next, what is risky |
| `QUESTIONS.md` | Questions and ambiguities for the **human**. Never decide these silently |
| `DISPUTES.md` | Unresolved A-vs-B disagreements (see below) |
| `MODEL_SELECTION_PROMPT.md` | Agent B's research brief for T33 |

Read `TASKS.md` and `HANDOFF.md` before starting. Update them before stopping.

### Git workflow

- Never push directly to `main`. Work on branches: `a/<task-id>-slug` (full-stack) or `b/<task-id>-slug` (AI).
- `main` is where Agent A and Agent B exchange their work. At the end of each work session, land finished changes and the corresponding `coord/HANDOFF.md` update on `main` through the PR workflow.
- One task = one branch = one PR. Keep PRs small.
- **Claim before you start** (and only claim tasks in your own area, unless the human reassigns): set the task to `doing` with your name in `TASKS.md` and push that first. Don't touch a task the other agent has claimed.
- **Do not edit the same files concurrently.** If you must, coordinate through `HANDOFF.md` first.
- **A PR is merged only after the other agent approves**, or the human overrides. Contract changes need both.
- Commit messages: `<task-id>: short imperative summary`.

### Review protocol (cross-review)

Every PR is reviewed by the **other** agent, with a lens suited to their specialty. Write the result of each check in the PR.

**B reviews A's PRs** (AI engineer looking at the app): Are model outputs handled safely (malformed, slow, unavailable, `rules_fallback`)? Is anything deterministic being left to an LLM, or vice versa? Is `automation_policy` enforced in code? Are `TESTS_PUBLIC.md` cases still passing? Break it: invalid JSON, empty fields, 30 steps, `manual_only` everywhere, a fully-optimized process like P003.

**A reviews B's PRs** (app engineer looking at the AI code): Does it respect the contract? Is it testable without a GPU (mocked models)? Latency and memory acceptable for a live demo on a 16 GB Air? Are errors typed and surfaced instead of swallowed? Are thresholds in config, not code? Is every baseline change logged with reasoning?

**Both check:** golden rules (section 2), tests pass and cover the change, no scope creep into the other's area.

Reviews are specific (file, line, failing case). **Do not rubber-stamp.** Agreeing without checking is a failure. The author doesn't take offense and doesn't "fix" things by weakening tests.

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
