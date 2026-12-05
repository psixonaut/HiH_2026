# Prompt: help us choose 3 local open-weight models

> Paste everything below the line into an AI assistant that has **web search**. Ask it to use search; the answer must be current as of **December 2026**.

**Repository handoff (Agent A, 2026-12-05).** This is the research brief for T33. Candidate verification, hardware measurements, and model evaluation are pending. Use `case_files/processes/` for runs and `eval/sanity_expectations.yaml` for the proposed checks. Q6 settles the automation score and deterministic verdicts. Q11 and `config/models.yaml` set the independent-provider fallback order.

---

You are a research assistant helping a small team choose **three open-weight language models** to run **locally on a MacBook Air**. Please read the whole brief, search the web, and give an evidence-based recommendation. Do not rely on memory for model names, versions, sizes or benchmark numbers: models change fast and some names below may be wrong.

## 1. The project

We are building a Python web app (FastAPI) that helps decide **how each step of a business process can be carried out**. Input is a JSON process broken into steps. Each result includes a score from **0.0 (can be automated) to 1.0 (human only)**, evidence and a short rationale. The app derives a verdict from the score, technology and policy. The UI language is Russian.

Pipeline per step:

1. **Scorer 1** and **Scorer 2** (two small models, run independently, never seeing each other's output) each return a score, a confidence, evidence citations, and a rationale.
2. Code (not an LLM) verifies the evidence: each citation must point at a real input field, and quoted text must be an exact substring of the input.
3. If the two scorers agree (score difference below a threshold, and both have enough verified evidence), the final score is an evidence-weighted mean.
4. If they disagree, or one has no verified evidence, the step goes to an **Arbiter** (a larger model). The arbiter sees both scorers' outputs plus a rules-based baseline, reasons, and must also return verified evidence.
5. Deterministic code then applies hard business rules (e.g. steps marked `manual_only` are forced to 1.0; `human_review` steps get a floor of 0.3). LLMs never do arithmetic or enforce policy.

This is for a hackathon (Hack iN Home 2026 x Alfa-Bank). The jury does **not** reward using an LLM for its own sake, so every model choice must be justified by fit, not hype. The app must keep working with a deterministic rules fallback if no model is available.

## 2. What the models actually have to do

This is mostly **classification against a rubric with structured output**, not open-ended generation.

Input per call: one process (the schema allows up to 30 steps; our public examples have 4 to 6) as JSON, or one step plus process context. Step `description` is an optional short Russian phrase. Each step has these fields:

```json
{
  "step_id": "s2",
  "name": "...",                       // Russian text
  "role": "...",                       // e.g. a specialist role, or "Сервис"
  "action_type": "document_analysis",  // enum: data_entry, document_analysis, rule_check, data_lookup, expert_judgment, approval, notification, reporting, other
  "processing_min": 18,                // active minutes per instance
  "waiting_min": 40,                   // idle minutes per instance
  "error_rate": 0.08,                  // optional, diagnostic only
  "automation_policy": "human_review", // enum: allow, human_review, manual_only
  "description": "..."                 // optional Russian free text with constraints/context
}
```

Required output per step (strict JSON):

```json
{
  "step_id": "s2",
  "score": 0.35,
  "confidence": 0.8,
  "evidence": [
    {"field": "steps[1].action_type", "quote": "document_analysis", "supports": "AI-suitable"},
    {"field": "steps[1].description", "quote": "<exact substring of the input>", "supports": "human-needed"}
  ],
  "recommended_technology": "ocr_llm_human_review",  // one of: manual, rules_api, rpa, classic_ml, ocr_llm_human_review, llm_assistant, template_automation, none
  "limitation": "<one sentence, Russian>",
  "effect_hypothesis": "<one sentence, Russian>",
  "human_control": "<role or mechanism when required, or null>",
  "suggested_ai_tool": {"id": "glm", "reason": "<one Russian sentence grounded in the step>"},
  "rationale": "<= 2 sentences, in Russian, referring to the evidence"
}
```

Numeric evidence quotes are the value as text (e.g. `"18"`). The score covers automation by rules, RPA or AI. The technology field says how. Use input evidence when retaining an already-automated step. `human_control` is always present. `suggested_ai_tool` uses an allowed catalog ID from `config/ai_tools.yaml` or is null. The catalog describes a team hypothesis about available tools.

Classic ML is a last resort for a large, repetitive workload with a configured heavy-time or high-error signal. Return `why_not_simpler` as a Russian sentence grounded in verified input evidence. Use `suggested_ai_tool: null` for this option. The app applies the configured volume and policy checks.

Different technology recommendations with sufficiently close scores are forwarded as evidenced alternatives for the user to choose. A technology mismatch alone does not call the arbiter. The app keeps the safer human control while the choice is provisional (Q10).

Key behavioral requirements for the models:

- Reliable **valid JSON** that follows a schema (we validate and retry; a high first-try valid rate matters).
- **Exact-substring quoting** of Russian text without paraphrasing or translating (fabricated quotes are dropped by our verifier and waste the call).
- **Decent Russian** for the rationale.
- Sensible judgment on whether a task needs a human (expert judgment, approvals, ambiguity, irreversible consequences vs. rule checks, data entry, notifications).
- Calibrated confidence (or at least a usable disagreement signal between models).
- **Deterministic runs:** temperature 0 or near 0, fixed seed.
- **Known gotcha:** in llama.cpp-based servers, JSON-schema grammar enforcement has been reported to be ignored when thinking mode is on. Our rule: never request thinking and strict JSON in the same call. The arbiter therefore uses two passes (free reasoning, then a short non-thinking call that emits the JSON). Please check whether each candidate handles this well in LM Studio.

## 3. Hard constraints

**Hardware:** MacBook Air with **M3, 16 GB unified memory** (base M3, about 100 GB/s memory bandwidth). macOS lets the GPU use roughly 10.7 GB by default (the limit can be raised with `sudo sysctl iogpu.wired_limit_mb=...`, which I want you to treat as a last resort). The Air is **fanless**, so sustained load throttles after some minutes. The web app and browser also need memory.

**Harness:** currently **LM Studio** as an OpenAI-compatible local server (`localhost:1234`), with MLX 4-bit builds preferred and GGUF as an alternative. Fallback option: `mlx_lm.server`. Tell us if you think a different harness is clearly better for structured output on Apple Silicon (for example Ollama, llama.cpp server, mlx-lm, vLLM-metal, or something newer), and why.

**Licensing and access:** open weights, usable in a hackathon project and a public demo. No paid APIs, no internet required during the demo. Please state each model's license and any restriction.

**Diversity requirement:** the two scorers and the arbiter must come from **three different providers/model families**, to reduce correlated errors and bias.

**Language:** Russian rationales must be usable. Evidence quotes must stay in the original Russian.

**Speed target:** a 4 to 6 step process (up to 30 steps in the worst case) should finish scoring in well under a minute for typical cases, and in a few minutes at 30 steps, on the Air, including the occasional arbiter call. The scorers run on every step; the arbiter only on disputed ones (we expect a minority, but more with diverse models).

**Memory plan:** scorers run one at a time; the arbiter replaces the scorers in memory when needed (loaded on demand). Weights of whatever is loaded plus KV cache (context about 8k to 16k tokens) must fit comfortably in the GPU budget.

## 4. What we currently plan (unverified, please challenge it)

| Role | Proposed model | Provider | What we think we know |
|---|---|---|---|
| Scorer 1 | Qwen3.5-4B, MLX 4-bit, thinking off | Alibaba | ~2.9 GB on disk; strong reasoning for size; Liquid's own table shows GPQA-D about 75.8 |
| Scorer 2 | LFM3-1.7B, MLX 4-bit | Liquid AI | ~1 GB at 4-bit; lists Russian among supported languages; built for structured output; reasoning on by default and disabling it can be inconsistent; GPQA-D about 63.4 (vendor-reported) |
| Arbiter | Gemma 4 12B, 4-bit | Google | ~6.7 GB; no benchmark numbers found yet; Russian quality unverified |
| Arbiter fallback, first tier | Ministral 3 8B Instruct or Gemma 4 E4B | Mistral or Google | Verify builds, Russian quality and memory on the target machine |
| Arbiter fallback, second tier | GigaChat 3.1 Lightning | Sber | Verify build, license, Russian quality and memory on the target machine |

Q11 excludes the Qwen3.5-9B arbiter because it shares a provider with scorer 1.

Already considered and rejected: gpt-oss-20b (needs roughly 15 GB), any 24B to 35B model (does not fit or is single-digit tokens/s), Gemma 4 E4B as a scorer (weaker than Qwen3.5-4B in Liquid's comparison table). An optional later add-on is a probability-based scoring model such as `d1-2B` (returns calibrated probabilities in one forward pass, no rationale); it is not part of the MVP.

Caveat on our own numbers: most benchmarks we have seen are vendor-reported, and speed figures are bandwidth estimates, not measurements on this Air.

## 5. Your tasks

1. **Verify** that each proposed model exists under that name, has an Apple-Silicon-friendly build (MLX and/or GGUF), and fits our memory budget. Report real file sizes and any known loading problems in LM Studio or `mlx-lm` (for example minimum library versions).
2. **Search for newer or better candidates** as of December 2026 in the roughly 1B to 14B range, from providers beyond the ones above (for example Mistral, Microsoft Phi, IBM Granite, HuggingFace SmolLM, Meta, NVIDIA, Cohere, any strong Russian-focused open models such as Sber/Yandex releases, and anything else you find). Keep the three-provider rule.
3. **Compare candidates for each role** (scorer vs arbiter) on: structured-output reliability, instruction following, Russian quality, judgment/reasoning at that size, memory and speed on an M3 16 GB, license, and maturity of the MLX/GGUF builds. Prefer **independent benchmarks and community measurements on M3-class hardware**. Clearly separate vendor-reported numbers from independent ones.
4. **Check the harness question**: LM Studio versus alternatives for reliable JSON-schema output, on-demand model loading/unloading, MLX support, and determinism (seed, temperature 0).
5. **Recommend** a primary set of three models (two scorers, one arbiter) and one backup set, each from three different providers. Say what would make you change the recommendation.
6. **Propose a small test protocol** we can run ourselves in about an hour: using the **15 public steps listed in section 7** (plus any extra Russian steps you write yourself) with the sanity expectations given there, measuring first-try valid-JSON rate, exact-quote rate, Russian rationale quality (simple rubric), tokens/s and latency on the Air, scorer-to-scorer disagreement rate, and arbiter agreement with a human label. Include the exact settings to use (temperature, seed, thinking on/off, context length).

## 6. Rules for your answer

- **Search first, then answer.** Cite a source (URL) for every model size, license, benchmark number and speed figure you give.
- **Do not invent numbers.** If you cannot find something, write "not found" and say how we could measure it.
- Mark each claim as **vendor-reported**, **independent**, or **your estimate**.
- Be honest about uncertainty. Do not overstate small differences. Say clearly when evidence is thin, especially for Russian and for Gemma 4 12B.
- Keep the answer practical: a short recommendation up front, then the evidence, then risks.

**Output format**

1. Recommended set (three models, roles, quantization, approximate memory) and backup set.
2. A comparison table: model, provider, license, size on disk (MLX/GGUF), est. speed on M3 16 GB, Russian quality evidence, structured-output evidence, main risk.
3. Harness recommendation with reasons.
4. Open questions and what to measure first.
5. The test protocol from task 6.
6. Sources list.

## 7. Test set: the 15 public steps (synthetic, from the case package)

Fields: id, name, role, action_type, policy, active min, waiting min, error rate, description (all text in Russian as in the source).

**P001, corporate request (1000/month, 1200 RUB/h)**

| id | name | role | action_type | policy | proc | wait | err | description |
|---|---|---|---|---|---|---|---|---|
| s1 | Регистрация заявки | Оператор | data_entry | allow | 8 | 12 | 0.03 | Ввод структурированных данных из стандартной формы |
| s2 | Проверка комплекта документов | Специалист | document_analysis | human_review | 18 | 40 | 0.08 | Проверка полноты и содержания документов; итог подтверждает сотрудник |
| s3 | Сверка реквизитов | Специалист | rule_check | allow | 12 | 8 | 0.02 | Сопоставление полей с заранее заданными правилами |
| s4 | Экспертная оценка рисков | Риск-менеджер | expert_judgment | manual_only | 15 | 60 | 0.01 | Ответственное решение специалиста |
| s5 | Согласование решения | Руководитель | approval | manual_only | 10 | 120 | 0.01 | Финальное утверждение ответственного лица |
| s6 | Уведомление заявителя | Оператор | notification | allow | 5 | 5 | 0.01 | Отправка стандартизированного уведомления |

**P002, monthly management report (40/month, 1400 RUB/h)**

| id | name | role | action_type | policy | proc | wait | err | description |
|---|---|---|---|---|---|---|---|---|
| s1 | Сбор данных из трёх систем | Аналитик | data_lookup | allow | 45 | 30 | 0.03 | Регулярная выгрузка данных |
| s2 | Сверка показателей | Аналитик | rule_check | allow | 35 | 15 | 0.04 | Проверка по фиксированным формулам |
| s3 | Подготовка текста комментариев | Аналитик | reporting | human_review | 55 | 0 | 0.08 | Текстовое объяснение отклонений с проверкой исходных цифр |
| s4 | Согласование руководителем | Руководитель | approval | manual_only | 12 | 480 | 0.01 | Ответственный утверждает отчёт |
| s5 | Рассылка отчёта | Аналитик | notification | allow | 8 | 0 | 0.01 | Шаблонная рассылка |

**P003, already optimized internal request (300/month, 1100 RUB/h). The counterexample: do not invent problems, do not recommend an LLM for its own sake.**

| id | name | role | action_type | policy | proc | wait | err | description |
|---|---|---|---|---|---|---|---|---|
| s1 | Автоматическая регистрация | Сервис | data_entry | allow | 0.4 | 0.2 | 0.002 | Стабильный API; ручной работы почти нет |
| s2 | Проверка полей по правилам | Сервис | rule_check | allow | 0.3 | 0.1 | 0.001 | Детерминированные правила и автотесты |
| s3 | Ответственный контроль исключений | Специалист | expert_judgment | manual_only | 2.0 | 3.0 | 0.005 | Только сложные исключения; нужен ответственный человек |
| s4 | Автоматическое уведомление | Сервис | notification | allow | 0.2 | 0.1 | 0.001 | Автоматизировано |

**Sanity expectations (not gold labels):**
- Hard (follow from the case rules): P001 s4, s5, P002 s4 and P003 s3 must end at score 1.0 with technology `manual`. `human_review` steps (P001 s2, P002 s3) must have a final score of at least 0.3 and a named human control. P003 s1, s2, s4 (role "Сервис") must get technology `none`; P003 as a whole must report no significant problems and recommend no LLM technology.
- Soft (proposals to check against your own judgment): P001 s1, s3 lean automatable with `rules_api` and s6 with `template_automation`, s2 `ocr_llm_human_review`, as in the case's own example scenario. For P002 our guess is s1, s2 `rules_api`, s3 `llm_assistant`, s5 `template_automation`.
- A model that rates the P003 steps as strong AI candidates, or recommends an LLM for rule checks or notifications, is making the exact mistake the case warns about. Please count such errors in the test protocol.
