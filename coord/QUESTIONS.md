# QUESTIONS FOR THE HUMAN

Do not decide these silently. Add a row, then continue with unrelated work.

| # | Date | Asked by | Question | Answer |
|---|------|----------|----------|--------|
| 1 | | | Should `human_review` steps have a score floor? | **Decided: yes, 0.3** |
| 2 | | | Combining scores: evidence-weighted mean (default, AGENTS.md 5.4). Is the rules-baseline prior table OK, and who reviews/edits it? | **Decided: table OK. Reviewed by AI and humans; any AI edit must state its reasoning in config/baseline_changelog.md** |
| 3 | | | Which concrete models for small-1, small-2, arbiter? | **Proposed (subject to change):** three different providers to reduce bias. scorer_1 Qwen3.5-4B (Alibaba, no thinking), scorer_2 LFM3-1.7B (Liquid AI), arbiter Gemma 4 12B (Google, two-pass, on demand). Alternative arbiter: Qwen3.5-9B. Harness: LM Studio. Names unverified; T33 checks they exist, run, and write usable Russian. |
| 4 | | | Web stack: FastAPI + light HTML/JS (default) vs Streamlit/NiceGUI? | **Decided: FastAPI + light HTML/JS** |
| 5 | | | UI language: English, Russian, or both? | **Decided: Russian** |
| 6 | 2026-12-05 | Agent A | If Gemma 4 12B is too slow or too large, should T33 choose another independent-provider arbiter, or do you approve an exception for the listed Qwen3.5-9B fallback? Qwen would share the scorer_1 provider. | Open. The three-provider rule applies pending a human decision. |
