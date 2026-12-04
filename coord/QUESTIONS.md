# QUESTIONS FOR THE HUMAN

Do not decide these silently. Add a row, then continue with unrelated work.

| # | Date | Asked by | Question | Answer |
|---|------|----------|----------|--------|
| 1 | | | Should `human_review` steps have a score floor? | **Decided: yes, 0.3** |
| 2 | | | Combining scores: evidence-weighted mean (default, AGENTS.md 5.4). Is the rules-baseline prior table OK, and who reviews/edits it? | **Decided: table OK. Reviewed by AI and humans; any AI edit must state its reasoning in config/baseline_changelog.md** |
| 3 | | | Which concrete models for small-1, small-2, arbiter? | **Proposed (subject to change):** scorer_1 Qwen3.5-4B (no thinking), scorer_2 LFM3-1.7B (alt: Gemma 4 E4B if its Russian is weak), arbiter Qwen3.5-9B (two-pass, on demand). See config/models.yaml. Names unverified; first task is to check they exist, run, and write usable Russian. |
| 4 | | | Web stack: FastAPI + light HTML/JS (default) vs Streamlit/NiceGUI? | **Decided: FastAPI + light HTML/JS** |
| 5 | | | UI language: English, Russian, or both? | **Decided: Russian** |
