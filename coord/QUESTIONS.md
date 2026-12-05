# QUESTIONS FOR THE HUMAN

Do not decide these silently. Add a row, then continue with unrelated work.

| # | Date | Asked by | Question | Answer |
|---|------|----------|----------|--------|
| 1 | | | Should `human_review` steps have a score floor? | **Decided: yes, 0.3** |
| 2 | | | Combining scores: evidence-weighted mean (default, AGENTS.md 5.4). Is the rules-baseline prior table OK, and who reviews/edits it? | **Decided: table OK. Reviewed by AI and humans; any AI edit must state its reasoning in config/baseline_changelog.md** |
| 3 | | | Which concrete models for small-1, small-2, arbiter? | **Proposed (subject to change):** three different providers to reduce bias. scorer_1 Qwen3.5-4B (Alibaba, no thinking), scorer_2 LFM3-1.7B (Liquid AI), arbiter Gemma 4 12B (Google, two-pass, on demand). Alternative arbiter: Qwen3.5-9B. Harness: LM Studio. Names unverified; T33 checks they exist, run, and write usable Russian. |
| 4 | | | Web stack: FastAPI + light HTML/JS (default) vs Streamlit/NiceGUI? | **Decided: FastAPI + light HTML/JS** |
| 5 | | | UI language: English, Russian, or both? | **Decided: Russian** |
| 6 | | | Score meaning: **automation suitability** (rules, RPA or AI), with `recommended_technology` saying how (proposed, see AGENTS.md 5.7)? Or strictly "suitability for AI/LLM"? Real data shows most easy steps are rule checks, entries and notifications, where the case prefers rules or templates over LLMs. | open (proposed: automation suitability) |
| 7 | | | Problem-signal thresholds in `scoring.yaml` (`problem_detection`) are hand-calibrated on P001-P003. OK, or do you want different values? | open |
| 8 | | | Given the deadline (code freeze 11:00 on 06.12.2026), confirm delivery priorities: P0 = full MVP without LLM first, P1 = LLM pipeline after, P2 = extras (AGENTS.md 3a) | open (proposed) |
| 9 | | | AI-tool suggestion (config/ai_tools.yaml): (a) is the rule mapping OK (GLM for document workflows, DeepSeek for routine text, Qwen 3 for deeper analysis)? (b) Is it OK to name the bank's internal tools in a public repo and demo? The brief says bank branding and presenting the work as a bank product need approval. | open |
| 10 | 2026-12-05 | Agent B | How should T00 represent two sufficiently close numeric scores when the scorers recommend materially different technologies or incompatible human controls? May that trigger arbitration, with a disclosed rules fallback and a human-review flag if the arbiter is unavailable? | Open. The current consensus rule defines the number but leaves the technology and explanation unresolved. |
| 11 | 2026-12-05 | Agent A | If Gemma 4 12B is too slow or too large, should T33 choose another independent-provider arbiter, or do you approve an exception for the listed Qwen3.5-9B fallback? Qwen would share the scorer_1 provider. | Open. The three-provider rule applies pending a human decision. |
| 12 | 2026-12-05 | Agent A | Should `human_control` be omitted or explicitly represented in scoring responses where no human review is required? | Open for the scoring contract. The participant brief requires human control where needed. Current To-Be validation requires a control mechanism when a technology automates a `human_review` step. |

Earlier handoff notes refer to the arbiter fallback as question #8. It is now question #11, and #8 covers delivery priorities.
Earlier references to #9 for `human_control` now point to #12. The new #9 covers the AI-tool mapping and public naming.
