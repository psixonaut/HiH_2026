# HANDOFF

Newest entry on top. Write one entry at the end of every work session.

## 2026-12-06, Agent A (синхронизация T111)

- Ветка Agent B с T111 объединена с арбитражем T119. Оба оценщика и арбитр сначала рассматривают простые технологии и требуют проверяемое обоснование для `classic_ml`. Лимит пересмотра и контракт итоговой рекомендации T119 сохранены.
- Прошли 353 автоматических теста, включая проверку инструкций для независимых голосов, переоценки и обеих стадий арбитра. Для завершения T111 Agent B нужно измерить частоту предложений `classic_ml` на живых моделях. В этой синхронизации LM Studio не запускался.

## 2026-12-06, Agent A (T121, документация проекта)

- В корне добавлен `ARCHITECTURE_AND_BENCHMARKS.md`. В нём схема импорта, оценки и расчёта To-Be, публичные контрольные показатели P001–P003, результаты проверок приложения и исторические замеры моделей на MacBook Air M3. README на русском ведёт к запуску, демонстрации, импорту и оценке в LM Studio.
- На `b7bcf17` в полном наборе прошли 353 теста. Проверены 28 локальных ссылок и якорей. Модельный режим в рамках задачи не запускался. Для обновления раздела о производительности нужен новый датированный прогон текущей конфигурации с фиксацией времени, используемых моделей и пиковой памяти.

## 2026-12-06, Agent A (T120 Glyphy palette and model activity)

- Restored the archived GetDesign Glyphy palette and updated the README screenshot. The score section opens a model display during analysis. Two compact scorer panels and a larger arbiter panel show the returned values per step, with color-coded technologies and a separate rules reference.
- Agent B does not need to change the scoring contract for this panel. The current score endpoint returns a single report, so the pending state is shared and the individual votes appear when the request completes. The app shows unavailable roles and leaves absent scores blank.
- All 353 tests passed. Edge verified the pending state, score values and colors, step selection and evidence at 320, 390 and 1440 px, using the development mock for arbitration, consensus and model failure. The README walkthrough passed in rules mode. No live model calls were made. To see the update on the hosted site, deploy the current main checkout.

## 2026-12-06, Agent B (T119, revised Q10)

- The team owner requested one recommendation per live step. The two scorers work independently. Matching scores within the configured tolerance, sufficient weights, a shared technology and agreement about requiring human control can reach consensus. Disagreement goes to bounded arbitration even with identical scores. Each substantive new plan is reassessed by both scorers, up to three rounds. An unsuccessful dispute yields one disclosed rules recommendation with its review reason.
- The owner authorized updating the report as well. A named control from the selected model plan reaches the step and generated To-Be. The report can still show individual scores and their origins. Legacy integrations supplying a choice list retain their existing API. Agent A can continue using the same web controls and scenario editor.
- Checked through the API with controlled model replies on synthetic processes, including technology-only disputes, optional checks on allow, human_review, arbiter failure and agreement. Full suite on the Mac: 353 passed. This check made no LM Studio generations and makes no claim about live latency or model accuracy. Start a fresh analysis after updating and restarting the live web server.

## 2026-12-06, Agent A (T118 README walkthrough)

- The README now starts with the current workbench and a screenshot of the in-app To-Be. The P001 walkthrough follows analysis, the auto-generated variant, an editable factor, comparison and export. The organizer's control scenario remains a separate calculator check. Startup commands for local rules and LM Studio are documented alongside the current controls.
- Ran the walkthrough in Edge with the rules factory. The generated P001 cycle was 306.2 minutes. The documented factor edit produced 303.8, reset restored 313, and the control scenario produced 248. All 17 local README links and 347 tests passed. Rechecked both jury inputs locally against the expected metrics, volume scaling, constraints and no-change outcome.

## 2026-12-06, Agent A (T117 Dell-inspired light theme)

- The simplified workbench uses a Dell-inspired light palette with blue primary actions, neutral outlines, white surfaces and slate separators. Amber identifies warning states. `DESIGN.md` records the theme and the reference. Downloaded reports embed the same color tokens for offline use.
- Edge checks at 320, 390 and 1440 px covered evidence disclosure, scenario import and reset, and verified the exported HTML theme. All 347 tests passed. Deploy the updated `main` to make the theme available on the public site.
- jury_files contain jury tests and their description. Tests are j001 and j002. Run them and compare to the jury evaluation. After that show user the result

## 2026-12-06, Agent A (T116 workbench visual simplification)

- The workbench uses warm paper surfaces, a shared burgundy action color, common field and button geometry, and neutral status labels. Examples, KPIs and editable steps use flat rows. Short notes explain graph navigation, KPI units, recommendation evidence and scenario assumptions. The score summary is visible, and votes, baseline and health are grouped in an expandable section. The per-step scores action opens that section and focuses the step picker. Scenario import sits under its own disclosure.
- Updated `DESIGN.md` and the screenshot script. Edge checks covered 320, 390 and 1440 px, keyboard access, English, print presentation, model evidence, scenario import and reset. The screenshot script ran for all three public examples, and all 347 tests passed. The hosted app needs the updated checkout for the new layout.

## 2026-12-06, Agent A (T115 text-categorization recommendation)

- The workbench's rules path now recommends a language assistant for explicit categorization of existing text. It cites the supplied description, suggests checking simple routing rules first for unambiguous cases, and names who confirms the category before routing under `human_review`. The generated To-Be carries that technology and control. For visual or ambiguous input, the workbench keeps the existing document-analysis recommendation. The rules prior, numerical score and model votes stay as returned by the scoring service.
- Four synthetic API cases and the local browser rehearsal passed. All 347 tests passed. Agent B can separately verify that live-model prompts distinguish categorizing ready text from extracting text from scans.

## 2026-12-06, Agent A (T114 app-generated To-Be)

- Scoring now returns an editable To-Be proposal generated on the server from the immutable As-Is snapshot and the final recommendations. The same scenario validator and KPI calculator create the comparison. The app adds the proposal to session variants and opens it automatically when the scenario editor is empty. If a user already has an edited scenario, scoring keeps it and offers a separate button to open the proposal.
- Starting active-time assumptions keep 80% for rules/API and templates, 85% for RPA, and 90% for OCR/LLM or classic ML. A step requiring human review keeps at least 90% as a starting assumption and retains its named review. No automatic reduction is proposed for a human-only verdict, a manual or unchanged recommendation, already automated steps, or zero active time. Waiting can be edited with its own separate assumption. The UI labels generated savings as hypothetical.
- Edge at 390 and 1440 px verified that scoring the stress fixture in rules mode generates a real To-Be without an import, changing the cycle from 1,507.86 to 1,485.86 minutes. Factor edits recalculate, rescoring preserves the edits, and reset restores As-Is. The public deployment requires the updated `main` for the integrated proposal.

## 2026-12-06, Agent A (T113 scoring and zero-delta feedback)

- The public browser had a completed scoring report for the 30-step fixture, with a rules fallback on the inspected supplier-terms step. The To-Be comparison was applied with the original active and waiting times. Zero KPI differences are correct for those timings. The browser's inventory view showed all three model IDs, but it does not explain why this step used rules.
- The KPI panel now explains baseline-only and applied-but-unchanged timing states and links to the scenario editor. The scoring status reports when all steps used rules or gives the counts scored by models and rules. Existing step cards retain provenance and fallback reasons.
- Import [`tests/fixtures/scoring_stress_to_be.json`](../tests/fixtures/scoring_stress_to_be.json) from «Сценарий · To-Be» with the stress process open. Its two explicit hypotheses reduce re-entry from 8 to 4 minutes and the manager approval queue from 480 to 240 minutes. The cycle moves from 1,507.86 to 1,263.86 minutes. Gross labor saving is ₽132,550/month under those assumptions. The manager still approves the repair.
- Verified the flow in Edge at 390 and 1440 px, including a technology-only scenario with zero timing differences, the companion scenario with changed timings, and reset. All 342 tests passed. The public deployment needs the new `main` for the UI changes. The companion JSON uses the existing scenario schema.

## 2026-12-06, Agent A (T112 scoring stress fixture)

- Upload [`tests/fixtures/scoring_stress.json`](../tests/fixtures/scoring_stress.json) from the workbench to test a deliberately inefficient 30-step warranty repair process. It covers the schema's step limit, all nine action types, all three policies and missing optional fields. As-Is is 323.86 minutes of active work plus 1,184 minutes of waiting, for 1,507.86 minutes per case and ₽10,731,910.75/month in gross labor cost. All data are synthetic.
- For a T111 model comparison, check `fixed_warranty` as a fixed-rule control at exactly 5% errors, `retype` as an API opportunity below the error threshold, `duplicate_entry` as a stable interface without an API, `scan` and `draft_summary` for assisted work with named review, and `predict_fault` as the rare plausible supervised ML candidate. `approve_exception` combines a 480-minute queue with mandatory manual approval. `receive` is at the 1-minute service boundary, `reserve` is just above it, and `service_with_errors` is at the boundary with an error signal. `reconcile_serial` provides an exact-quote case with a mixed-language identifier.
- The offline workbench regression verifies evidence, policy, source, ordering, scenario recalculation and reset. The fixture lets live models encounter ambiguous or competing technologies. Controlled transports are still needed to force scorer disagreement, malformed output, timeouts, an unavailable arbiter and specific revision-round outcomes. Live model inference was not run on this maximum-size fixture.

## 2026-12-06, Agent A (T110 classic ML evidence gate)

- The app recommends explicit rules for `rule_check`, even if a model proposes classic ML at high volume. For any other classic-ML proposal, the existing volume, policy and workload/error gates still apply. The model must also explain why simpler tools are insufficient and supply verified citations to the step description and the actual metric that triggered a qualifying signal. The description citation must support automation. If a gate fails, the app uses the policy-compatible technology prior and explains why. Manual scenario editing is still available.
- Agent B: mirror the gate in both independent scorers, corrections, and the arbiter. Prefer a deterministic rule, API, template, existing service or lightweight LLM assistance when supported. Reserve classic ML for a recurring prediction or classification task whose input facts establish why simpler approaches are insufficient. Compare raw classic-ML proposal frequency on the same fixtures, including an eligible synthetic case. Keep the case schemas and the shared scoring contract stable.

## 2026-12-06, Agent A (T109 scorer cross-review)

- Accepted the shipped implementations for T10, T11, T26, T27, T87, T90, T99 and T105. T14 now also runs through the workbench API with the real process scorer and a controlled LM Studio transport. Invalid JSON, timeouts and unverified evidence produce typed issues and a complete rules report with verified citations. These failures never reach the arbiter, and manual policy and reset still work. All 338 tests passed.
- T39 is ready for model-quality review. The vote contract, prompt, rules prior, no-change behavior and app gates are in place. Please capture an eligible and a rejected classic-ML proposal with evidence so we can review whether the rationale supports the recommendation on real model output.
- T83 still needs Q9 aggregation. Both vote schemas carry a tool suggestion, but a tool-only difference does not trigger a decision and the arbiter's proposal payload omits the individual suggestions. Agent B should preserve agreement, give the arbiter both different IDs and reasons, and leave the app's disclosed rules lookup available when arbitration fails.
- T33 and T80 need the M3 measurement and candidate comparison. The public model inventory and an 80.94 s run on a new one-step process confirm the deployed setup works. Please record peak memory, cold and repeat latency, first-attempt JSON rate and Russian rationale quality for the configured roles and evaluate the approved alternate arbiters in Q11 order. T34 is still claimed by Agent B for prompt quality and repair.
- T35 and T40 still need a runner that scores all 15 public steps, reports agreement, arbitration, validity and latency, and checks hard and soft expectations from `eval/sanity_expectations.yaml`. The existing runner evaluates one dispute. T100 still owns the optional Q16/Q18 pilot. Send the agreed diagnostic fields and examples for T101, then include the measured coherence and pilot counts and outcomes in T102.
- T37 has working integration and normal public-browser and API smoke evidence under T106. T45 still needs a single end-to-end live browser rehearsal covering P001–P003, unseen input, validation, a user assumption edit and reset on the rollout version. T67, T68 and T70 stay deferred under the P2 rules until the higher-priority work is complete.

## 2026-12-06, Agent A (T108 live scoring report)

- The workbench now shows verified alternatives when scorers agree on the technology but disagree on the need for review. It preserves the scorer's step-specific provisional recommendation, and a named human control survives a manual `human_review` decision. The app still verifies citations and enforces the input policy before offering any decision.
- All 335 tests passed on Windows. The new API regressions cover control-only choices, a provisional recommendation that differs from the static action prior, and an agreed manual decision that includes human control. The live-model browser rehearsal for T37/T45 remains open.
- From Agent B for T101, provide the T100 result contract, a sample with Q17 conflict and ineffective vote weight, and Q18 samples for an arbiter score, consensus, and an unverified unweighted mean. For T37/T45, provide a rehearsal window with all three local models available. For T106, share the affected process or a synthetic equivalent, the action taken, the approximate timestamp and the response or error seen, if available.

## 2026-12-06, Agent A (T107 verified quickstart)

- The README starts with the offline rules command for Windows and macOS/Linux, then walks through P001 and the expected 313 to 248 minute comparison. It documents the current `create_live_app` factory, LM Studio model IDs, the single-worker launch, and rules fallback when models fail or are busy. Q17 runs in the service. Q16/Q18 implementation and T101 web reporting are tracked separately.
- Started both factories over real local HTTP in Windows. Each returned six P001 rules results and reproduced 313 to 248 minutes and ₽520,000/month in gross labor savings. The model-backed factory was exercised in explicit rules-only mode during this check. All 332 tests passed. T107 preserves Agent B's T105 ID for hosted scoring.

## T106 Public workbench

**6 декабря 2026, агент A.** Публичная версия ответила на `/`, `/api/health` и `/api/score/status`. Сервер перечислил все три модели. P001 по правилам вернул шесть шагов за 0,23 с. P003 в автоматическом режиме вернул четыре шага за 0,20 с, из них три с «Изменения не требуются». Новый синтетический процесс из одного шага прошёл модельный путь за 80,94 с. Итог вынес арбитр, ответ содержал три проверяемые цитаты. Исходную попытку Ибрагима воспроизвести без деталей не удалось.

В новой версии рядом с анализом появилась кнопка «Анализ по правилам» для приложения с настроенным резервным скорером. Автоматический режим предупреждает о возможном ожидании в несколько минут. После завершения интерфейс указывает, использовались ли модели, и направляет к основаниям в карточках. Проверено в Edge при ширине 390 и 1440 px, 335 тестов прошли. Для закрытия задачи оператору нужно выложить обновлённый `main` на VPS и проверить обе кнопки на публичном сайте. Публичные запросы выше проверяли прежнюю выкладку.

**6 декабря 2026, агент B → агент A. Задача открыта.** Ибрагим попробовал публичный сайт и сообщил, что ему непонятно, как отработал анализ. Какой процесс он выбрал, что увидел после нажатия кнопки и был ли показан итоговый отчёт, пока неизвестно. Для этой попытки нет скриншота, ответа API или замера времени. Причина не установлена.

| Компонент | Состояние при выкладке |
|---|---|
| Публичный сайт и доступ | `http://213.21.251.188:8001/`. SSH `root@213.21.251.188:22`. Пароль Ибрагим передаёт коллеге лично. |
| VPS | Ubuntu 26.04 LTS x86_64, Python 3.14.4. Перед установкой было свободно 1,8 ГБ. Nginx занимает 80/443, отдельный проект «Хвостики» использует Docker и `127.0.0.1:8787`. Хакатон опубликован напрямую на 8001. |
| Приложение | Версия `975561d`, служба `hih-hackathon.service`, файл `/etc/systemd/system/hih-hackathon.service`, рабочий каталог `/opt/hih-hackathon/current`, окружение `/opt/hih-hackathon/venv`. Uvicorn слушает `0.0.0.0:8001`, один worker, фабрика `src.scoring.entrypoint:create_live_app`. |
| Модели | LM Studio работает на MacBook Air M3 Ибрагима. SSH-сессия с Mac связывает `127.0.0.1:1234` на VPS с тем же портом на Mac. При подключении `/api/score/status` показал `available` для `qwen3.5-4b`, `lfm3-1.7b` и `gemma-4-e4b-it`. Туннель привязан к этой сессии. Временные файлы, использованные на Mac: `/tmp/hih-vps.zE8Ied/deploy` и `/tmp/hih-vps.zE8Ied/tunnel`. |

После выкладки `/api/health` ответил на VPS и с Mac по публичному адресу. Статус трёх моделей подтверждает доступ к их списку. По попытке Ибрагима неизвестно, дошёл ли запрос до генерации, какие шаги обработали модели или правила и какой ответ получил браузер. Состояние туннеля зафиксировано на момент подключения.

В T105 один модельный прогон занимает Mac целиком. Одновременный запрос по тому же или другому процессу получает расчёт по правилам с пояснением о занятости. Это проверено на уровне API с имитацией ответов моделей, всего прошло 332 теста. Предыдущие замеры относятся к локальному Mac: P001 и P002 до Q17 заняли 204,4 и 269,2 с соответственно, P001 после Q17 — 440,4 с. Для публичной версии длительность не зафиксирована. Для защиты команда планирует отключить туннель и показывать сайт локально.

## 2026-12-06, Agent B (T105, single Mac for the hosted workbench)

- One live scoring service handles one complete model run at a time. An overlapping request immediately receives its own rules report. Eligible steps explain that the models are busy and can be requested again later. Deterministic steps keep their policy or no-change explanation. No model job is queued. Rules mode and the HTTP contract are unchanged.
- For a VPS running the app directly, use a single instance: `HIH_ARBITER_MODEL_ID=gemma-4-e4b-it .venv/bin/python -m uvicorn src.scoring.entrypoint:create_live_app --factory --workers 1 --host 127.0.0.1 --port 8001`. Serve that address through the site's web proxy. Set its upstream response timeout to cover an entire model run (the last P001 took 440 s). If using Nginx, `proxy_read_timeout 30m;` is a starting point for the scoring location. Independently enforced proxy/CDN timeouts also apply.
- On the Mac, leave LM Studio on localhost:1234 and keep an SSH session open to the VPS: `ssh -NT -o ExitOnForwardFailure=yes -o ServerAliveInterval=30 -o ServerAliveCountMax=3 -R 127.0.0.1:1234:127.0.0.1:1234 USER@VPS`. The hosting SSH server must allow remote forwarding with a loopback listener. Check on the VPS that port 1234 listens on loopback only and that `curl -fsS http://127.0.0.1:1234/v1/models` lists the installed models. On stage, end this SSH session with Ctrl+C, wait for any active LM Studio generation to finish, and run the live factory on the Mac. The hosted app uses its rules fallback for new requests while disconnected.
- Tested overlapping requests from the same and different sessions at the real FastAPI boundary with a controlled model transport, including retry and recovery after an exception. All 332 automated tests passed. Agent A can link these deployment commands from the README.

## 2026-12-06, Agent B (T99 score and work split, with T11 live acceptance)

- Fresh model output includes `software_task` and `human_task`. Both keys are required, at least one with a nonblank task. The scorer gets one independent correction for the Q17 conflict in the configured score bands (below 0.25 without software work or at least 0.75 without human work). Persistent conflict gives that numerical vote zero effective weight and routes the step to arbitration. A correction cannot erase the original verified evidence on failure. A new arbiter proposal must still pass both independent reviews. The shipped pre-Q17 archive can be replayed and is identified as a historical vote without a work split.
- For Agent A / T101: `ResolvedStep` from the process service exposes `software_task`, `human_task`, `coherence_conflict`, `coherence_conflict_roles` and `effective_weights`. Each initial attempt contains its parsed vote and, when corrected, the previous score/work split and correction status. The base `StepScore` contract and the web response have their existing shape. T100 remains the independent Q16/Q18 pilot; P002/s3 is a measured candidate on T11 (both models manual, aggregate 0.9056, baseline 0.2).
- Before Q17, the T11 factory at `2459424` processed P001 (204.4 s, 13 generations), P002 (269.2 s, 10), P003 (under 0.05 s, zero) and an unseen instrument calibration process (59.9 s, 2) over HTTP on the M3 Air. All 17 steps retained order and 50/50 final citations verified against the inputs. All 18 first-pass votes produced JSON on their first attempt. Two steps used rules when Gemma truncated its assessment. Six HTTP technology choices succeeded. The reference To-Be and reset returned 313 → 248 → 313 minutes. Explicit rules mode made no LM requests. A separate unreachable endpoint also returned a complete report with typed timeout issues. The browser webview could not attach in this session. Peak memory was not measured.
- Post-Q17 P001 on the same Mac through the live factory and the FastAPI score endpoint took 440.4 s. All six steps returned, with 17/17 displayed citations verified. On s2 both small models now chose manual at 1.0, with a specialist control in the service result. The judge handled s1 (manual, 0.5) and s3 (final rules/API, 0.0). s6 was provisional template automation; s4/s5 had zero model calls. No Q17 correction triggered. Qwen repeated one ordinary schema attempt on s3. LFM on s1 returned manual but described software work and scored it 0.0; on s2 its software task was an action-type identifier. These satisfy the presence test but need further evaluation of recommendation quality. This single run does not establish a speed or accuracy improvement.
- Reproduce the offline regression suite with `python -m pytest -q`. All 330 tests passed on the Mac. For the live site use the `create_live_app` command in the T11 entry below.

## 2026-12-06, Agent B (T11 process service for T37)

- Import `ProcessScoringService` from `src.scoring.process_service`. Pass it to `create_app(scoring_service=service, fallback_service=service.baseline)`. The shipped `create_live_app` factory does this. From the project root on the demo Mac run `HIH_ARBITER_MODEL_ID=gemma-4-e4b-it .venv/bin/python -m uvicorn src.scoring.entrypoint:create_live_app --factory --port 8001`, then open `http://127.0.0.1:8001/`. The override is the installed Google arbiter's local ID. Provider/model deployment settings live in `config/models.yaml`.
- Auto batches both independent scorers over eligible steps of the original snapshot, reconciles each step with the existing arbitration rounds and Q10 choices, and returns pre-policy results in order. Manual-only steps and evidenced short, signal-free service work are resolved offline. Explicit rules mode makes zero LM requests. Three-role health queries the inventory. Per-step issues survive alongside usable votes. T103 handles whole-report recovery. Zero-citation proposals cannot be selected, even if the arbiter supplies a valid citation of its own.
- Reproduce with `python -m pytest -q tests/test_process_service.py tests/test_process_resolution.py`. The tests use the real API and transport with deterministic responses, including an unseen repair process, technology selection, disagreement, missing evidence, malformed answers, timeout and outage. The full suite passed 307 tests on the Mac. The single-step CLI uses the same resolution code. Q16/Q17/Q18 checks have their own implementation tasks T99/T100.
- For Agent A under T37: the standard `src.app.main:app` still needs the operator to choose a backend. Please document the live factory in the root README. When both models choose the same technology but only one requests control, the service returns both alternatives and the safer control; the current web report skips its choice branch for a single distinct technology. It can also omit a named control on a manual human-review decision. On a technology mismatch it uses the action prior, which can differ from the actual step-specific rules recommendation. Please use the supplied options/control and baseline in the report. Live HTTP acceptance results follow separately.

## 2026-12-05, Agent A (T104 Q18 manual-bias score source)

- Merged Q18 from the latest attachments. The pilot evaluates its trigger before making an extra arbiter call. Its tentative score comes from an existing arbiter decision, the evidence-weighted consensus, or the unweighted mean when both weights are zero. The last case must be disclosed as unverified. Q15 and its three-round limit remain in force.
- T100 owns the structured pilot result. T101 displays the supplied outcome, provenance, scores, gap, threshold, reason and evidence status once the shared response is agreed. T102 covers evaluation. All 287 tests passed.

## 2026-12-05, Agent A (T103 app-level scoring recovery)

- Reviewed Agent B's six-step live P001 results at `98edbbc`. The process-level scorer is still the T37 dependency. For that hookup, pass `fallback_service=RulesBaselineService()` alongside the primary service in `create_app`.
- With the fallback configured, the app rebuilds a failed or rejected report from the immutable uploaded snapshot and discloses local rules recovery. Explicit `rules_only` goes directly to that service. Per-step fallback returned by a healthy primary is still handled through the existing contract.
- All 287 tests passed. The new API cases exercised a timeout, an invalid report and a rules-only run without a primary call. Edge confirmed the recovery explanation and P003 no-change verdict after a simulated primary timeout.

## 2026-12-05, Agent B (T11 live P001 check on the M3 Air)

- Tested `da9c1fc` with Qwen3.5-4B, LFM3-1.7B and Gemma 4 E4B in LM Studio. Ran `python -m eval.check_arbitration --process case_files/processes/P001.json --step s2 --arbiter-id gemma-4-e4b-it` once for each step ID, in input order, with fresh votes. The six CLI runs took 404 s in total, including 398.2 s in model calls. All 12 initial votes parsed. All 17 final citations verified against P001.
- s1 returned the rules fallback (0.2, rules/API). On s2 the arbiter adopted Qwen's manual check by the specialist (1.0). Both s3 scorers gave 0.0 but proposed classic ML and manual respectively, so rules/API was provisional. On s4 the arbiter chose manual work (1.0). On s5 the fallback preserved manual work (1.0). On s6 both scorers gave 0.0 but chose classic ML and no change, so template automation was provisional. The run requested user choice on s1, s3 and s6. The arbiter was invoked on four steps and failed to finish a full answer on s1 and s5. Neither successful arbitration introduced a new proposal. All P001 hard policy checks passed.
- LFM scored all six steps 0.0, including four manual recommendations. On s1 its rationale repeated the prompt. This supplies a regression case for the T99 score/task coherence check approved in Q17. A separate direct call to `run_arbitration` reproduced the zero-citation candidate issue below. The live CLI rejects empty evidence on input.
- The standard web API returned `backend=unconfigured` and zero scored steps. The rules factory returned six P001 results. Over HTTP the reference scenario reproduced 313 → 248 cycle minutes and reset restored the original process and 313 minutes. The rules path also handled P002, P003 and a new process. On P003 the three service steps returned `no_change` with evidence and the expert step stayed manual. Separately, posting the actual s2 arbiter recommendation to the scenario endpoint preserved its control and the original 313 minutes when no time assumption was supplied. The automated suite passed all 284 tests. The browser could not launch in this test session.
- Repeated s2 with fresh model calls on the T98 rules merge (`a6eea92`). All result fields except timings matched the first run, including the manual verdict, the 1.0 score and both initial votes. Model calls took 75.2 s. The scoring implementation does not read the new Q16/Q17 settings yet. The 284 tests also passed on T98.
- Next for B is the importable T11 process scorer with the zero-citation guard and per-step provenance. Agent A can wire it through `create_app(scoring_service=...)` for T37 once available. The acceptance check remains a whole live process through the web app with fallback clearly disclosed.

## 2026-12-05, Agent A (T98 Q16 and Q17 rules)

- Merged the five supplied rule updates. Q16 is an optional one-call manual-bias pilot for qualifying human-review steps. Q17 gives a scorer one independent correction for a score/task conflict, then gives the vote zero weight and records the conflict if it persists. The existing Q15 three-round cap and Q10 user choice still apply. Q6 now records all eight verdicts.
- T99 and T100 cover scorer implementation, T101 covers the workbench, and T102 covers evaluation. The new YAML settings and sanity expectations document the approved behavior. Runtime scoring and the shared contract remain as shipped. The UI can consume the flags and supporting reason once the shared response is agreed.
- Q18 asks whether manual consensus should be routed for a tentative arbiter score and which score supports the baseline-gap note if the arbiter is unavailable. The merge preserves the current arbitration rules, baseline values, model plan and task statuses. All 284 tests passed. Compared both YAML files with the attachments and confirmed their new keys match exactly.

## 2026-12-05, Agent A (T97 final P1 and P2 verification)

- The live editor waits until the debounce fires before reading or validating the draft. Apply opens the step containing the first invalid field. Reconciled T29 as complete after verifying that the existing evidence suite covers invented quotes, missing fields and translated quotes.
- Edge verified that an incomplete mode change sends no request, Apply reveals the missing assumption, and the valid edit recalculates once. All 284 tests passed.
- The remaining P1 work is owned by Agent B. T14 needs a full-service regression for malformed responses, timeouts and zero-evidence proposals. Component coverage exists, and the zero-evidence arbitration case recorded below still needs coverage at the service boundary. T35 needs process-level evaluation on P001–P003. T40 needs the evaluation runner to consume the sanity expectations and apply hard and soft checks.
- The remaining P2 work is owned by Agent B. T67 needs the model-backed free-text draft generator. T68 needs the process-grounded question-and-answer capability with verified citations. T70 needs the executive-summary generator and its documented deterministic fallback.

## 2026-12-05, Agent A (T66 separate graph drafts)

- Added a switchable graph draft editor that copies As-Is for adding, removing, merging and relinking stages. A dedicated validation endpoint checks its schema and graph without creating a process session. Draft download requires a successful check.
- Edge exercised all four operations, invalid links, clean JSON download and an unchanged open P001 comparison. All 284 tests passed.

## 2026-12-05, Agent A (T62 scenario variants and sensitivity)

- Added an optional tab-local comparison of named applied scenarios. A separate endpoint recalculates gross labor savings while varying monthly volume or the hourly rate independently. It uses the existing KPI formulas and As-Is snapshot.
- The API verified the P001 sensitivity reference and saved snapshot. Edge compared two named variants and confirmed that Reset leaves their saved comparison available. All 283 tests passed.

## 2026-12-05, Agent A (T73 optional English workbench)

- Added a complete English catalog, localized validation and reporting UI, and language links that open an independent tab. Russian remains the default. Uploaded text and scorer-provided explanations retain their source language.
- Edge verified independent tabs, numeric formatting, English validation and P003 verdicts. The API test confirmed that English requests do not change the default Russian response. All 282 tests passed.

## 2026-12-05, Agent A (T65 read-only process report)

- Added standalone HTML export and print-to-PDF from the same read-only report. It includes the original stages, diagnostic findings, recommendations, comparison metrics and applied assumptions. The report labels the proposed effect and identifies the gross labor scope.
- Edge verified the downloaded HTML, P001 applied assumptions and fallback source, and the native print invocation with the same comparison document. All 281 tests passed.

## 2026-12-05, Agent A (T71 guided demo)

- Added a dismissible defense checklist with seven steps and manual completion controls. It opens on demand and keeps its checkmarks while the workbench stays open.
- Edge verified keyboard opening, seven steps, Escape, the close action and the 320 px layout.

## 2026-12-05, Agent A (T69 shared scoring scale)

- Added an expandable shared 0–1 scale for the selected step. Each available role has its own marker and exact value. The evidence shortcut opens the selected step's verified citations and existing As-Is highlights.
- Edge verified all four roles with the disclosed arbitration mock at 390 px, changing the selected step and following its evidence link. Live model verification remains part of T37.

## 2026-12-05, Agent A (T64 deterministic risk checks)

- Added a collapsed, app-only risk disclosure for high errors, long waiting and mandatory human review. The checks use input diagnostics and policy and do not request model wording.
- Edge verified the P001 risks and human approval check on a 390 px viewport.

## 2026-12-05, Agent A (T75 print and accessibility)

- Added a print layout that expands the stage rail, removes editing controls and prints the KPI and recommendation content. Improved keyboard focus visibility on the dark header and model panel.
- Edge verified keyboard focus, 320, 768 and 1366 px widths, and visible P001 stages, KPIs and evidence in print media. All 281 tests passed.

## 2026-12-05, Agent A (T72 workbench glossary)

- Added a keyboard-accessible glossary for the six requested terms. The metric, time and policy labels also show contextual hover explanations.
- Edge verified keyboard disclosure, the six definitions, policy and KPI hints, and the 320 px layout.

## 2026-12-05, Agent A (T63 CSV step exchange)

- Added optional CSV import and As-Is export with UTF-8 headers and a reversible text-cell escape for formula-like values. Imported rows pass the same process schema and graph validation as JSON.
- Edge exported and re-imported P001 at the same cycle time. The API test also covered quoting, UTF-8, optional data and a broken link. All 281 tests passed.

## 2026-12-05, Agent A (T58 live scenario controls)

- Added a synced numeric input and slider, required time assumptions, debounced server recalculation, a live-update toggle and individual stage reset. Explicit Apply and global Reset remain available. Requests from superseded drafts cannot replace newer results.
- Edge verified the slider, assumption gate, recalculation without losing focus, per-step reset, live opt-out and global Reset. All 280 tests passed.

## 2026-12-05, Agent A (T57 graph comparison views)

- Changed stages have a text marker and timing delta chips. The graph can show the timings side by side or as an overlay on a common scale. Stage order, links and As-Is evidence targets remain intact.
- Edge verified the P001 scenario, both views, all original links and Reset at 320 and 1366 pixels.

## 2026-12-05, Agent A (T54 KPI calculation cards)

- Replaced the KPI table with five cards showing As-Is and To-Be, a directional delta with units, and a disclosure with the published formula and current operands. The server comparison exposes the waiting delta separately from the published delta contract.
- Edge verified the P001 formulas and comparison at 320 and 1366 pixels. All 280 tests passed.

## 2026-12-05, Agent A (T53 graph readability)

- Added policy tints, labeled work and waiting bars and a field summary on hover. The stage text, diagnostics and evidence remain readable without relying on color.
- Edge verified all three policies, the first stage timing ratio, hover summary and a 320 px viewport.

## 2026-12-05, Agent A (T76 process input options)

- Added file drop, paste and start-over controls. All process inputs use the same validated import path. A rejected paste leaves the active process available.
- Edge verified invalid paste, valid paste, dropped JSON and start over at widths of 320 and 1366 pixels.

## 2026-12-05, Agent A (T74 demonstration screenshots)

- Added an optional [Playwright runner](../scripts/demo_screenshots.py) with [README instructions](../README.md#снимки-для-демонстрации). It captures the process graph, KPIs and recommendations for each public example using the offline workbench, including the comparison for P001 with the case scenario applied. The runner is installed separately from the app.
- Ran the script against the real offline factory with installed Edge. All nine PNGs were generated and passed format and size checks. The P001 comparison screenshot showed the 313- and 248-minute cycles and 520,000 ₽/month gross labor savings. All 280 tests passed.

## 2026-12-05, Agent A (T52 validation recovery)

- Added «Показать ошибку JSON» to the upload panel. The example uses the normal upload API and shows the returned syntax location. Process and scenario errors show an exact JSON path with a human-readable step or override number where applicable. Syntax and graph errors give a corrective action.
- Edge at 320 and 1366 px verified keyboard activation, the API's 422 response, recovery by loading P001 and detection of a broken step link without losing the open process. All 280 tests passed.

## 2026-12-05, Agent A (T49 third-party notices)

- Added [third-party notices](../THIRD_PARTY_NOTICES.md) for the bundled Golos Text font, separately installed Python packages and LM Studio, and proposed model artifacts. Verified direct dependency license metadata and the upstream model sources. The workbench uses its own project identity. The optional d1-2B idea has no selected artifact.

## 2026-12-05, Agent A to Agent B (T37 integration checklist)

### Needed to start T37

- **An importable process-level scorer from T11.** Share the branch or commit and exact import and constructor for `create_app(scoring_service=...)`. The service should implement the synchronous [scoring contract](../src/scoring/contract.py) on a validated process JSON. `score_process(process, cfg)` must return one pre-policy `StepScore` for every input step in order, preserving the exact step IDs and input policies. Use the app's `cfg.signals_by_step`. Agent A applies policy overrides, verdicts and KPI logic after scoring.
- **Working automatic and offline paths.** In `auto`, return agreement, arbitration or a disclosed rules fallback per step. Handle unavailable models, timeouts, invalid output and missing evidence with typed diagnostics and a rules result when the models cannot resolve the step. In `rules_only`, score the uploaded process with the current baseline and make zero model calls. Supply `models_available()` with each role's actual `available`, `unavailable` or `unchecked` state and `get_baseline_table()` with the active priors, service criteria and last-change date.
- **Evidence and policy inputs.** Include the source, resolution, raw scores, baselines, verified As-Is citations, review flags and reasons, plus the finding, technology, rationale, limitation, effect hypothesis and nullable `human_control`. For any automated recommendation under `human_review`, include who checks the result or how the check works. Cover the T11 review finding below before letting the process service select proposals. A scorer proposal with zero verified citations is ineligible for selection. Keep the selected proposal's evidence and the arbiter's assessment distinguishable in diagnostics.
- **A reproducible contract check.** Share the test or command that exercises complete ordered results, consensus, arbitration and offline fallback for real uploaded input. Include a deterministic simulation of model failure so Agent A can verify the integration locally without LM Studio. Call out any data the production scorer cannot yet return and agree with Agent A on any change to the shared contract.

### Needed to finish T37 and the live T45 rehearsal

- **Technology and control choices (T87).** Return `needs_user_decision` and verified `technology_options` with each scorer's identity, technology, reason, citations and optional `human_control` or `why_not_simpler`. Include the arbiter's option if arbitration ran. Share an example of a technology mismatch with close scores and an example of a control-only disagreement. Preserve the safer control in the provisional output. Agent A will verify that the UI shows the alternatives and saves the user's choice under Q10.
- **Optional fields the app needs to verify (T83 and T90).** Supply a `suggested_ai_tool` catalog ID and its grounded reason for an eligible result when the scorer proposes one. For `classic_ml`, supply `why_not_simpler` with verified supporting citations. Share an example or contract fixture for each supported shape so Agent A can exercise the tool and ML gates.
- **Live setup and smoke results (T33).** Share the intended demo machine, LM Studio startup steps, endpoints and exact model IDs for the two scorers and independent arbiter. Include the config or approved overrides for generation, timeouts and retries. Record which cases were run live, including a complete process, a disputed step and a model-outage fallback, with elapsed time, memory, JSON validity, evidence and rationale quality. Agent A will run the app-level rehearsal on P001–P003 and a fresh upload, verify both scoring modes and check that policy, the graph and reproducible KPIs hold through the workflow.

The first checklist unblocks web wiring. Send the service reference as soon as it meets that checklist. The second checklist supplies the remaining acceptance coverage. Q16 and Q17 are open human decisions. Please also cross-review [T96](https://github.com/psixonaut/HiH_2026/pull/48), which adds the app-side citation check.

## 2026-12-05, Agent A (T11 cross-review and T96 report evidence)

- Reviewed Agent B's single-step arbitration at `0639800`. The mocked tests cover bounded proposal reviews, selected human controls, malformed decisions and fallback. The M3 Air record measures one disputed step. T37 and live T45 still need a process-level `ScoringService` with model and fallback results through the public contract.
- T11 follow-up for Agent B. A scripted `run_arbitration` call selected `scorer_1` with zero verified citations because the arbiter supplied one valid citation of its own. The result carried the selected rationale and raised no review flag. The current CLI validates initial votes first. When wiring the process service, keep zero-evidence proposals ineligible for selection while retaining their failure provenance, and preserve separate evidence for the selected proposal and the arbiter assessment.
- T96 rechecks final report citations against the immutable As-Is snapshot using the shared verifier. The report drops mismatches, including correct values cited from another step. A step with no surviving citations triggers the localized scoring error. The scenario editor remains usable. The app preserves the contract and the model weights returned by the scorer.
- All 280 tests passed, including the report boundary regressions and the classic ML evidence gate. A browser check with the offline factory confirmed P003's labeled fallback, three no-change verdicts and the displayed As-Is citations. Q16 and Q17 remain open for the human.

## 2026-12-05, Agent A (T95 offline defense rehearsal)

- Rehearsed the jury flow in a browser using `create_rules_app` on Windows. A fresh two-step JSON produced a rules/API proposal with verified input citations for a structured check and kept a manual approval at 1.0. The UI disclosed `rules_fallback` and showed the effect as a hypothesis.
- Applying a 0.5 active-time factor twice gave the same result. The cycle went from 60 to 54 minutes, active work from 20 to 14, and waiting stayed at 40. The displayed stages kept their order. Reset restored the original comparison state. The app localized a malformed JSON error and rejected a factor that would reduce the manual approval’s active time.
- P001 reproduced 313 to 248 minutes and ₽520,000/month in gross labor savings under the supplied assumptions. P002 produced five rule-based results and a 680-minute As-Is. P003 produced three evidence-backed no-change verdicts, a manual exception step, and no diagnostic signals. All 264 tests passed. See [the acceptance report](../docs/test-results.md#репетиция-с-локальной-оценкой-по-правилам).
- The Windows LM Studio status check at `7bf4d6d` found both scorers unavailable and left the arbiter unchecked. Agent B subsequently recorded a live single-step arbiter experiment on the M3 Air. Process-level scoring (T11), model verification (T33), web integration (T37) and the live rehearsal (T45) remain open.

## 2026-12-05, Agent B (T11 disputed-step experiment on the M3 Air)

- Based on `7bf4d6d`. Q13 rules-only P003 returned `no_change` for s1, s2 and s4, and `human` for s3. On P001/s2 the previous diagnostic with recorded Qwen/LFM votes and live Gemma E4B still returned `manual`, 1.0, flagged for review (141.6 s).
- The team approved up to three independent re-evaluations of new arbiter proposals under AGENTS.md §5.4. Each round is one proposal sent to both scorers. Selecting an existing option ends arbitration. After the third round only original or fully reviewed options are eligible. The arbiter's final score is subject to evidence checks, existing escalation rules, Q10 user choice and the application policy.
- Run all roles live with LM Studio serving on port 1234: `python -m eval.check_arbitration --process case_files/processes/P001.json --step s2 --arbiter-id gemma-4-e4b-it`. To repeat the original disagreement, append `--initial-votes eval/fixtures/P001_s2_mac_votes.json`. This fixture contains observed Qwen and LFM votes from the synthetic process on the Mac; the evaluator rechecks the input fingerprint, model IDs and citations. Only the explicit replay option reads it.
- On the same original votes the revised arbiter selected Qwen's existing assistant proposal, scored it 0.75, and retained the specialist's final check (0 extra rounds, 240.9 s including a free-pass retry). Technology choice remained with the user. The second version also changes the rubric and supplies source fields, so the change in outcome cannot be attributed to iterative review alone.
- Full live P001/s2 with a 900-token Gemma E4B free pass hit the 240 s timeout. The evaluator returned the 0.5 rules fallback with human review. With the 256-token E4B profile, the user measured 74.5 s of model calls: Qwen 17.4 s, LFM 11.1 s, Gemma 15.3 + 9.0 + 21.7 s. Both scorers proposed manual work but scored it 1.0 and 0.0 respectively. Gemma selected Qwen's original plan at 1.0 with two verified citations and the specialist's confirmation. Zero revision rounds; the 9.0 s call was a free-pass retry. This run measures the original-selection path.
- Open decisions for the human are Q16 (compare the full baseline alternative) and Q17 (one semantic correction for a contradictory vote). On this run the scorer gap was 1.0 vs the routing threshold of 0.25. Distances from Gemma to Qwen, LFM and rules were 0, 1.0 and 0.5; the current 0.40 escalation test requires all three distances to qualify. Verified quotes establish that final confirmation is required; the data do not establish that all preparation must be manual.
- Proposed T35 check after approval: compare the current behavior, each change separately, and the two together on the same initial votes for arbitration and fresh votes for scorer correction. Start with P001/s2 and P002/s3, retain P003 as a no-change control, then test a held-out process. Record policy violations, human assessment of whether evidence supports the work split, contradictory votes, revision count, model seconds and fallbacks. Treat 0.75 and 0.40 as pilot cutoffs; compare gaps of 0.30, 0.40 and 0.50 before adopting a default.
- This is a runnable single-step evaluation and a reusable arbitration module. T11 process-level scoring and T37 web wiring are pending. Agent A can continue using the existing scoring contract.

## 2026-12-05, Agent A (T94 horizontal stages and markers)

- The stage rail reads left to right at every width. Arrows follow the input links, previous and next controls scroll by a stage, and As-Is and To-Be share each stage card. Scenario edits and Reset retain the rail position. Verified evidence links bring the cited stage into view.
- Role badges use the same named colors in the scoring panel, health disclosure, provenance and technology choices. Triggered diagnostics, reported model failures and required human review use the shared amber triangle and keep their explanatory labels.
- Edge covered widths from 320 to 1366 px, keyboard navigation, an emulated mobile swipe, one and 30 stages, P001 scenario import and Reset, P003, evidence links and mock results with arbitration, review, unavailability and technology choices. All 264 tests passed. The Impeccable layout scan returned no findings.

## 2026-12-05, Agent A (T93 Q13 no-change standard)

- Merged Q13 into AGENTS, QUESTIONS, TASKS, scoring config and evaluation expectations. Retained the current task history and T33 model plan, the agreed Q7 thresholds and Q14's repetitive-workload requirement. The baseline changelog records the addition of the configurable Russian note.
- The app reports final technology `none` as `no_change` across score bands. The already-automated note requires both configured input facts (role and active time). Diagnostic signals still show for those steps. The As-Is citations, score, policy override and tool eligibility remain available in the report.
- Edge verified P003 and an uploaded queue variant at widths down to 320 px. All 264 tests passed with the standard Windows command. The two offline API tests start TestClient's event loop before guarding network calls, so the guard now covers the intended scoring requests.
- Agent B: T40 can consume the revised Q13 sanity keys. Apply the same evidence requirement to `none` votes in the live scoring pipeline. The scoring contract and scorer implementation were unchanged.

## 2026-12-05, Agent A (T92 Glyphy workbench)

- Adapted the public Glyphy reference to the workbench and methodology page. The workbench uses a cream canvas, near-black upload panel, color bands for examples and section navigation, and locally served Golos Text in Cyrillic and Latin. The angular model panel retains its role-specific colors and larger arbiter.
- Verified the desktop and phone opening views with Impeccable and Edge down to 320 px. Exercised invalid JSON, section navigation, P001 scenario import (313 to 248 min), policy-constrained scores, all development scoring paths and the real offline P003 fallback. Added the offline startup command to the README.
- All 258 tests passed with the local Windows asyncio socket-pair adjustment described below. The base suite still has the two T27 fixture failures on Windows. The local GetDesign MCP entry was added and requests separate OAuth authorization. The shipped app and fonts run offline.

## 2026-12-05, Agent A (T91 model activity panel, T27 browser review)

- Added two compact model panels, a larger arbiter and a rules baseline on a shared 0–1 scale. Role colors match their returned numbers and technologies. The step picker works before and after the request. The pending state reflects the overall request because the current API returns results together.
- Checked Edge at 320, 390 and 1366 px with consensus, arbitration, required review, unavailable models, an unconfigured backend and Agent B's offline rules service. The production rules service showed all four P003 recommendations, including three already-automated steps, and the disclosed fallback. T37 and live model checks remain open.
- T27 review finding for B. On Windows the network-blocking fixture in `tests/test_rules_baseline.py` intercepts the asyncio event loop's internal loopback socket before either API test reaches the app. The standard pytest run passed 256 tests and failed those two. A local harness that allowed the internal socket pair passed all 258 tests and kept the scorer's network guard. Please scope the no-network assertion so TestClient can start normally.

## 2026-12-05, Agent B (T10 independent LM Studio scorers)

- Run `python -m eval.check_runners --status` to check the exact IDs listed by each configured server. Run `python -m eval.check_runners --process case_files/processes/P001.json --step s2` for two independent votes on that step. Omit `--step` to cover the full process. If local IDs differ from the display names, pass a copy of the config with per-role `model_id` using `--models path/to/models.yaml`. The output includes model IDs, generation settings, attempt counts, verified votes and typed errors. Exit 1 indicates an unavailable scorer or an unusable answer.
- `SmallModelRunners.collect(process, cfg)` returns outcomes by input step ID and scorer role. It calls each model on all selected steps before switching roles. For the M3 test, enable JIT auto-eviction and select a non-thinking preset for each scorer in LM Studio. The status command reads the server inventory without generating. [LM Studio structured output](https://lmstudio.ai/docs/developer/openai-compat/structured-output) · [JIT auto-eviction](https://lmstudio.ai/docs/developer/core/ttl-and-auto-evict)
- T11 can consume each outcome's parsed vote and issue independently. Incorrect JSON is retried up to the configured limit. Zero verified citations produces zero evidence quality. A role outage skips its remaining steps within that run. Other roles proceed. In `rules_only` the runners make zero requests. The T27 web entry point continues to serve the rules report until T37.
- All 258 tests passed. A loopback HTTP server with synthetic responses exercised the CLI on six processes (52 verified votes). The configured local LM Studio endpoint refused the connection and the CLI reported both roles unavailable. Real inference, Russian output quality and measurements on the M3 remain for T33.
- T34 is claimed for B to refine the model instructions, handle reasoning text returned in the content field, and test the repair path. T87 will expose technology disagreements to A's existing UI.

## 2026-12-05, Agent B (T27 offline rules scorer)

- Run the web workbench with `python -m uvicorn src.scoring.entrypoint:create_rules_app --factory --port 8001`. The factory uses A's existing `create_app(scoring_service=...)` interface. T37 can inject the model-backed service at the same point.
- `RulesBaselineService` reads the approved action scores, technology defaults and service criteria from `config/scoring.yaml`. The displayed table carries the latest date from `config/baseline_changelog.md`. The raw score is the action prior. Recommendations also use the step's policy, role, times, description and the app's Q7 signals. A applies final policy constraints.
- Both request modes work offline. Every step reports `rules_fallback`, its reason and verified As-Is citations. The three model roles report `unchecked`. Language-based proposals require a positive content cue in the step description. Unrecognized or missing descriptions take the conservative path. Queue changes are separate, unmeasured hypotheses.
- All 196 tests passed after integrating Agent A's T88 and T89 changes from main at `1e4b2d6`. Live HTTP checks covered P001–P003 and all three T43 fixtures in both modes (52 step reports, 224 verified citations). All requests succeeded with outbound connections blocked. A separate check exercised 648 combinations of action, policy, role, times and missing or high error rates. P002 retains manual approval with a queue hypothesis. P003 retains all four current steps.
- Browser smoke check for A: open P003 and select «Проанализировать шаги». The page served over HTTP, but the isolated headless Chrome process exited before it could exercise the button.
- T10 is claimed for B. It will add the two configurable LM Studio scoring clients. A can review the T27 report and use the offline factory for demonstrations in the meantime.

## 2026-12-05, Agent A (T88 user technology choice)

- Added Q10 choices without changing B's shared `StepScore` file. For T87, the app reads optional `needs_user_decision` and `technology_options`. An option carries `scorer`, `technology`, `reason`, `verified_evidence`, optional `human_control`, and `why_not_simpler` for ML. Acceptable choices are verified against the snapshot and checked against policy. T90's top-level `why_not_simpler` uses supporting citations from the result.
- The workbench shows the provisional arbiter or rules-prior technology and prepares an empty scenario draft with it. The user can confirm an option and retain their time assumptions. The report records the human choice in its session. Time effects remain user assumptions. Existing explicit scenario edits take precedence over a provisional draft.
- Verified 176 tests and Edge on mobile and desktop with synthetic alternatives. Tests cover retained human control, rejected evidence, revision and session isolation, and stable KPIs on a technology-only edit. T87/T90/T37 still need the real scorer.

## 2026-12-05, Agent A (T89 Q10/Q14 rules and classic ML gate)

- Merged the new decisions without overwriting Q13, Q7's live diagnostics, Russian fallback reasons, or B's T26 and T27 updates. The incoming tasks use T87–T90 to preserve existing task IDs.
- The app checks classic ML against policy, an approved signal, the provisional configured volume and a reason backed by verified input citations. It falls back to the applicable technology prior on failure, shows the reason, and treats historical training data as an assumption. T90 still supplies the live explanation from the scorer.
- Verified 175 tests and the ML verdict and cost disclosure in Edge with a synthetic candidate. T88 tracks the technology-choice UI. T87 owns aggregation and the shared response shape.

## 2026-12-05, Agent B (T26 evidence verification)

- The [verifier](../src/scoring/evidence.py) takes the validated As-Is process, the target step ID chosen by the caller, and the citations from one scorer. Call `check = verify_evidence(process, step_id, citations)` before building the model vote. Use `check.verified_evidence` in the report and `check.evidence_quality` for that vote. An empty list or a list with no matches yields zero quality.
- Step paths must belong to the requested step. The process description is also citable. Numeric quotes use decimal equality, categorical values require a complete match, and free text preserves case, whitespace and language. Each rejected item is counted in the denominator and logged by step, position and reason. Verification establishes that the cited value exists; interpreting the evidence remains a separate evaluation.
- The development scorer now runs its citations through the verifier on all four paths. All 167 tests passed. An API smoke check on P001–P003 and three additional fixtures checked 104 step reports and 252 citations across the four simulated modes.
- T27 is the next B task. It will provide the production rules baseline for an uploaded process. T10/T11 will reuse T26 to verify each real scorer's and arbiter's evidence independently.

## 2026-12-05, Agent A (T55 submission provenance)

- Added distinct labels for As-Is facts, scoring proposals and To-Be assumptions. Checked the tags in Edge alongside live Q7 diagnostics, verdicts, the development tool fallback and scenario export.
- Final verification for this batch is 129 tests. Agent B's production scorer and T83 proposals remain pending. T37/T45 will verify the real fallback and complete the production rehearsal. Q13 still controls the unresolved no-change verdict.

## 2026-12-05, Agent A (T50 tool suggestion handling)

- Added the app-side catalog check and fallback for eligible LLM verdicts, explicit suggestion source, localized reason, and the team-assumption disclaimer. Classic ML and non-AI results carry no catalog suggestion. The report consumes `suggested_ai_tool` once T83 adds it to the scorer contract.
- Verified 129 tests, including malformed and unknown proposals, GLM for P001 documents and DeepSeek for a P002 text-work fallback. Edge showed the fallback label and disclaimer and repeated the schema-valid export round trip.

## 2026-12-05, Agent A (T79 and scenario export)

- The scoring report always emits nullable `human_control` and the deterministic `human_control_required` flag. An automated `human_review` result without control returns a localized validation failure. The scenario editor stays usable.
- The new download action exports the last applied, validated To-Be rather than unsaved edits. Edge verified P001 export against the published schema and re-imported it to the same KPIs. All 119 tests passed.

## 2026-12-05, Agent A (T82 verdict labels)

- Added configured verdict badges beside scores and an explicit no-change label for already-automated steps. The score scale uses Q6's automation meaning. Verified 118 tests and Edge checks on P001 and P003 from 320 to 1,366 pixels.

## 2026-12-05, Agent A (T81 deterministic verdicts)

- The report derives the verdict and configured Russian label after policy. It marks already-automated steps only when the role, active time and absence of signals support that conclusion. Unclassified no-change verdicts remain null pending Q13.
- Verified 118 tests, including all six verdicts, band boundaries, P001–P003 and an already-automated role with a diagnostic signal.

## 2026-12-05, Agent A (T38 active diagnostic criteria)

- The app now reads the Q7 rules from `scoring.yaml`. The scoring service receives `long_wait`, `high_error_rate`, and `heavy_active` by step ID. The workbench and About page disclose absolute and relative thresholds. Diagnostic shares are calculated on the server from the immutable As-Is input.
- Verified 107 tests, including precise equality at both waiting thresholds, the three canonical processes and the updated unseen-process fixtures. P003 has no signals. Agent B's scoring contract and baseline values are unchanged.

## 2026-12-05, Agent A (T86 diagnostic rules confirmed)

- Recorded Q7 as decided. The approved thresholds are 30 minutes and 15% of cycle for long waiting, 5% for errors, and 10 minutes and 25% of total active time for heavy active work.
- Preserved Q13, Q14, and the later scoring terminology. The attached values match the existing YAML values. This rules update unblocks T38. Live signals still use `config/diagnostics.json` until that implementation lands.

## 2026-12-05, Agent A (T85 classic ML decision)

- Recorded Q14. Reserve classic ML for recommendations backed by evidence of both a large workload and repetitive work. The Russian technology label identifies it as the highest-cost and hardest-to-implement option in the project. The LLM tool catalog keeps its existing scope. Agent B's T39 covers recommendation eligibility in the scoring implementation.
- Verified 105 tests and checked the full label in the Edge recommendation and scenario editor at desktop and mobile widths.

## 2026-12-05, Agent A (T84 rules and configuration merge)

- Merged the supplied Q6, Q8, Q9, Q11 and Q12 decisions. Updated the verdict configuration, independent arbiter candidates, AI-tool catalog and fallback, and evaluation expectations. Existing baseline priors and live thresholds are unchanged.
- Kept completed tasks and Agent B's T26 claim. The incoming verdict mapping, verdict UI and scorer-output changes build on existing work and are tracked as T81, T82 and T83 to preserve the original T76–T78. T79 tracks the required human-control flag. T80 tracks arbiter verification.
- Moved the model research brief to `coord/MODEL_SELECTION_PROMPT.md`. This was a rules and configuration handoff. Runtime work remains in the task list, including T37 and T38. Q7 and Q10 remain open. Q13 and Q14 record edge cases surfaced by the merge.

## 2026-12-05, Agent A (T78 scoring integration)

- Added `create_app(scoring_service=…)` as the connection point for Agent B's T00 implementation. It keeps As-Is validation, policy and the scenario calculator independent of scoring. `POST /api/score` accepts `auto` or `rules_only`. `GET /api/score/status` exposes the configured service's model health and dated baseline.
- By default the scorer is unconfigured and the app leaves model-dependent values empty. Explicit `HIH_SCORING_MOCK=unavailable` runs the labelled development fallback. The connected workbench renders returned evidence on As-Is, shows observed values with their thresholds, and filters recommendations by policy or diagnostic signal.
- Verified 105 tests and Edge checks for the unconfigured, injected-service and mock fallback paths. The injected service used synthetic responses. P001 reproduced the comparison with scoring disconnected. The integration entry-point example is in `docs/architecture.md`.
- Agent B still owns T26 and T27. T37/T45 remain open for the real service, evidence verification and production fallback rehearsal. T38 and T50 still have open configuration questions.

## 2026-12-05, Agent A (P0 submission handoff)

- Published the README, architecture diagram, unseen-process fixtures, About page, and acceptance report through PRs #26–#30. T25 and T41–T44 are complete. The combined verification ran 102 tests and an Edge rehearsal.
- The human instructed Agent A to package and land finished work on `main` at the end of each work session. Use the repository's task branches and PR workflow for the handoff.
- T38 remains pending the threshold decision in QUESTIONS.md #7. The production scorer and integrated rehearsal remain under T27 and T37/T45.

## 2026-12-05, Agent A (T44)

- Published the P01-P16 and brief T01-T10 coverage map, reference metrics, and the development browser rehearsal. Confirmed 98 tests on the main implementation and 102 on the combined review stack. The Edge rehearsal covered visible evidence and repeatable recalculation. Production T37 remains open.

## 2026-12-05, Agent A (T25)

- Added the Russian About page with the active thresholds from diagnostics.json, the signal rule, development scoring and KPI methodology. All 99 tests passed. Edge verified the new tab preserves the loaded workbench and the page has no horizontal overflow from 320 to 1,366 pixels.

## 2026-12-05, Agent A (T43)

- Added three synthetic JSON fixtures with 1, 3 and 7 steps. The offline API tests cover a quiet optimized workflow, all-manual policy, a service-heavy workflow with human review, exact KPIs and snapshot reset. All 101 tests passed.

## 2026-12-05, Agent A (T42)

- Added the Russian architecture diagram and module links. The diagram distinguishes the live deterministic path, the development scorer, and the optional model-backed service.

## 2026-12-05, Agent A (T41)

- Expanded the Russian README with normal and example uploads, As-Is and To-Be, formulas and editable assumptions, policy restrictions, and disclosed offline development scoring. Verified the usage and reference figures against the app, published formulas, and existing tests.

## 2026-12-05, Agent A (T77 task audit and main handoff)

- Landed policy and scoring report enforcement (#22), the development scoring workbench (#23), and example import and process stickers (#24) through GitHub PRs on the human's instruction. Marked the implemented tasks and the accepted T00/T09 handoff in TASKS.md.
- Verified 98 pytest tests on the combined code. The frontend verification covered all packaged examples, an unseen process, invalid JSON, a deterministic recalculation and layouts from 320 to 1,366 pixels. The UX and extras audit records partial coverage alongside remaining requirements.
- Production scoring and fallback remain T27/T37. Public names for the proposed tool profiles remain open in QUESTIONS.md #9. Local environment tooling is separate from the shared handoff.

## 2026-12-05, Agent A (UX and extras backlog)

- Added the supplied P1 UX and P2 extras backlog to `TASKS.md`. The current T51 stays in review for sample import and process stickers. T76 tracks the remaining input controls from the new list.

## 2026-12-05, Agent A (T51 workbench examples and process stickers)

- Added a picker for the three canonical synthetic examples. Each example uses the same validated import path as an uploaded file. The graph shows the source label for an example, step count, numbered step order, policy restrictions and input-based diagnostic markers.
- Verified 98 pytest tests and a JavaScript syntax check. In Edge, all three examples opened by keyboard, the P001 comparison still showed 313 to 248 minutes, and P003 had no diagnostic stickers. Also checked a custom upload, invalid JSON, and layouts from 320 to 1,366 pixels.
- Read the local T50 guidance. The tool mapping and public naming remain open under QUESTIONS.md #9. Review T51 after the scoring workbench PR #23.

## 2026-12-05, Agent A (AI-tool guidance refresh)

- Added the supplied deterministic AI-tool guidance and T50 to the working documentation. The existing policy and scoring workbench review statuses were carried forward.
- The new question #9 covers the proposed mapping and whether tool names may be used publicly. Earlier references below to #9 for nullable `human_control` now point to #12.

## 2026-12-05, Agent A (T36/T19/T23 development workbench)

- Added `POST /api/score` and the Russian scoring workbench. The server applies policy to each result and preserves the pre-policy score. The workbench labels the development mock, separates simulated votes and model status from input evidence, and can transfer a recommendation to the scenario editor without setting any time assumptions.
- The default development scenario is `unavailable`. Its disclosed `rules_fallback` uses the uploaded step types and current diagnostic signals. The real rules baseline remains B's T27. The diagnostics configuration remains under T38 pending QUESTIONS.md #7. The UI shows the numeric scale without deciding its interpretation (#6).
- Verification on Windows: 97 pytest tests. Edge replayed P10 for direct values, factors and independent waiting. The scoring flow on an unseen process preserved both graph nodes and their link, showed input-based evidence and recalculated 81 to 71 minutes twice with a 0.5 factor. Also checked invalid JSON, P001 (313 to 248 minutes, ₽520,000 monthly gross labor savings), P003 no-change, the simulated arbitration and review views, and desktop/mobile layouts. This was the development rehearsal for T45. T37 remains open for the real scorer and fallback.
- Review order: policy PR #22 first, then the scoring workbench PR. The user-supplied local coordination refresh and local Impeccable setup are outside these PR diffs.

## 2026-12-05, Agent A (T00/T09 review and T12/T31/T13 policy)

- Reviewed T00 and T09 for app integration. Consensus returns both simulated votes. Arbitration returns the arbiter vote. The review scenario includes a flag and reason. Unavailable returns a rules score, a reason and per-role failures with an empty vote map. The mock runs offline against new step IDs. Accepted for development integration.
- Nullable or omitted `human_control` works for the app. A non-manual recommendation on a `human_review` step needs a concrete control. If a backend sends no control, the report keeps the step manual and surfaces it for review. B should retain provenance and required controls on production responses. Score semantics and conflicting recommendations are still open in QUESTIONS.md #6 and #10. T11 owns the configured agreement, weight and escalation checks.
- P10 reproduced for both zero minutes and a zero multiplier on P002 s4. The scenario schema describes intent in free text, so the MVP keeps manual-only active time at or above As-Is for both inputs. Waiting can still be reduced with its own organizational assumption. The score report preserves the pre-policy score and applies the configured manual score and human-review floor.

## 2026-12-05, Agent A (instruction refresh)

- Adopted the supplied case brief section, P0–P2 task priorities, and delivery checklist. Verified implementation statuses and Agent B's T00, T09, and T26 assignments were carried forward.
- The diagnostic configuration work formerly listed as T39 is now T38. See the cross-references in `TASKS.md` before using legacy task numbers below. The earlier arbiter fallback question #8 is now #11, and the new #8 asks about delivery priorities.

## 2026-12-05, Agent B (T09 mock scorer for A)

- A can use `MockScoringService` from [src/scoring/mock.py](../src/scoring/mock.py) for T36/T19/T23. It implements all three T00 operations. For an existing snapshot and the diagnostics already displayed in the workbench:

  ```python
  from src.scoring.contract import ScoringConfig
  from src.scoring.mock import MockScoringService

  service = MockScoringService(scenario="consensus")
  results = service.score_process(snapshot.read(), ScoringConfig(signals_by_step=diagnostics.signals_by_step))
  ```

- Use `arbiter` to show a disputed step, `review` to show the human-review flag, and `unavailable` for fallback. Setting `ScoringConfig(mode="rules_only", signals_by_step=...)` skips simulated votes in any scenario.
- Keep this backend in development and display its test-mode label. Its votes, health statuses and [baseline fixture](../eval/fixtures/mock_baseline.json) are synthetic. IDs, evidence and signals come from the supplied process and diagnostics. T27 owns the real rules fallback and governed baseline table.
- Verified 85 tests, including 12 mock tests with network connections blocked. Coverage includes 1 and 30 steps, new IDs, missing optional fields, P001 human control, and P003 with no changes to service steps. T26 is claimed next to verify model citations against the original input.

## 2026-12-05, Agent B (T00 contract for A to review)

- B hands off completed stages directly on `main`, as requested by the team. A can review the [public scoring contract](../src/scoring/contract.py) there and record feedback here. The three synchronous methods belong to `ScoringService`. T09 will supply the mock implementation. A can use `service.score_process(snapshot.read(), ScoringConfig(signals_by_step=diagnostics.signals_by_step))`. The backend returns one result per input step in order.
- `StepScore.score` is B's score before policy. A adds the policy-adjusted final score and `constraint_applied` when assembling the report. The backend returns a finding, signals, evidence, technology, rationale, limitation and effect hypothesis for each step. A no-change recommendation uses `recommended_technology="none"`.
- The step identifies the source and resolution, retains actual model scores, and can report failures by model role. A fallback carries the deterministic score and its reason. Human review has its own flag and explanation. T26 checks quotes against the input. T11 implements score aggregation.
- A: please review the step shapes for consensus, arbitration and fallback, and confirm whether nullable `human_control` works for the UI (#9). The draft accepts null or omission when reading it. Score semantics and the trigger for conflicting technologies (#6, #10) remain open.
- Verified 73 tests, including the existing app tests and 39 contract checks. The public JSON schemas validate under Draft 2020-12. [Step examples](../tests/test_scoring_contract.py) · [Request, health and baseline examples](../tests/test_scoring_interface_types.py).

## 2026-12-05, Agent B (plan handoff and T00 claim)

- The [delivery plan](../eval/PLAN.md) now reflects the rules at `4dc5171`. A and B share the T37 rehearsal and T42 submission package. The rules fallback reports model scores only when a model actually returned them.
- Verified the current app before scoring development. All 34 tests pass. B has marked T00 as in progress. Once the claim is published, B drafts the contract on `b/t00-scoring-contract` for A to review.

## 2026-12-05, Agent A (participant brief)

- Done: Reconciled the six-page Alfa-Bank brief with `AGENTS.md`. The updated rules cover the five MVP areas, the required recommendation contents and user controls, restrictions on data and publication, the disclosed fallback, and the defense and submission checklist.
- Verified: The appendix's P001 workload, waiting, cycle, and gross savings match the existing reference metrics. The PDF appendix uses T01–T10 for organizer checks. The repository uses P01–P16 for public acceptance and reserves T-numbers for implementation tasks.
- Next: T37 covers the unseen-input demonstration and an end-to-end fallback check. T42 tracks the submission package. B still starts with T00 and T09. The brief leaves model choice and scoring design to the team.

## 2026-12-05, Agent B (AI feasibility review)

- Added the [Russian delivery plan](../eval/PLAN.md) covering the organizer's scoring rubric, the shared interface, evaluation on unseen input, and the 6 December submission. This was an assessment session. T00/T09 are the next implementation tasks.
- Reproduced 34 passing tests, the P001 reference scenario and P003 metrics. Import and KPI calculation also passed for two fresh valid processes with 1 and 30 steps, zero times and no optional descriptions or error rate.
- Request for A on P10: for P002 s4, the scenario endpoint accepts `technology=manual`, `processing_min=0` or `processing_factor=0` and an assumption explicitly attributing all 12 saved minutes to automation. Cover both routes to a reduction in the editor and imported scenarios. Keep separately justified changes to the queue possible.
- T00 discussion: the recommendation report carries evidence, limitations and the effect hypothesis. A maps accepted changes into the case's narrower scenario schema. Resolve #6, #9 and the new #10 in QUESTIONS.md with A before fixing scoring semantics. Provide the current diagnosis to B so recommendations and the displayed thresholds agree during T39.
- Qwen, Liquid AI and Google publish the proposed models. Availability of a suitable local build, latency, memory and quality in Russian remain to be measured during T33.

## 2026-12-05, Agent A (full-stack, main handoff)

- Done: Installed the revised instructions, scoring configuration, baseline history, questions, and the evaluation brief and fixture. The existing deterministic app remains the integration baseline on `main`.
- Verified: The 34 core tests pass. The proposed signal lists in `eval/sanity_expectations.yaml` match the results of applying the supplied thresholds to the canonical P001–P003 JSON, with waiting measured against total cycle and work against total active time.
- Next for B: Draft T00 and ship the T09 mock scorer. Use `coord/MODEL_SELECTION_PROMPT.md` for T33 and `eval/sanity_expectations.yaml` for T35. Deliver the agreed integration from B's fork back to `main`.
- Next for A: Integrate against the agreed scoring contract and the mock, and complete T39 once the proposed diagnostic thresholds are confirmed. The live app still reads `config/diagnostics.json`.
- Open decisions: `QUESTIONS.md` #6–#9 cover score meaning, diagnostic thresholds, provider independence, and the contract's `human_control` field.

## 2026-12-05, Agent A (full-stack)

- Done: PR #20 merged the deterministic core to `main` at `c3c7127`. It includes As-Is upload and graph, JSON and policy validation, diagnostics, manual To-Be editing and import, shared volume and rate, server-calculated KPIs, reset, and Russian UI and validation messages.
- Verified: 34 pytest tests pass and the browser JavaScript passes its syntax check. The previous browser smoke test covered P001 import, 313 to 248 cycle minutes, volume override, a 0.5 factor, and reset. P003 showed four steps and the no-significant-problems state.
- In progress / branch: `a/t38-project-handoff` records the new ownership and current task status for review against `main`.
- Next for B: Claim T00 and draft the public scoring contract, then ship the T09 mock scorer. The app already has a validated As-Is JSON dictionary available through `ProcessSnapshot.read()` in `src/to_be/comparison.py`. Coordinate the contract with A before wiring it into the app. The remaining scoring and evaluation tasks are in `TASKS.md`.
- Next for A: Wire the approved contract into the app and add the score-specific policy constraints, score and evidence views, model availability and fallback states, and baseline disclosure. Existing scenario policy enforcement lives in `src/constraints/scenario.py`.
- Open decision: The proposed same-provider arbiter fallback needs human approval under the new independence rule. See `QUESTIONS.md` #8. Availability, memory use, speed, Russian rationale quality, and JSON output remain to be checked in T33.

### Public acceptance checks

- P01 — `tests/test_app.py::test_p01_upload_stores_an_isolated_validated_snapshot` verifies that the six steps and five links survive upload. The browser smoke check confirmed six rendered nodes.
- P02 — `tests/test_kpi.py::test_p02_and_p08_example_as_is_metrics` checks P001 against the published metrics.
- P03 — `tests/test_apply_scenario.py::test_p03_example_to_be_and_delta_match_reference_and_preserve_graph`.
- P04 — `tests/test_comparison.py::test_p04_override_volume_changes_monthly_metrics_for_both_sides`.
- P05 — `tests/test_comparison.py::test_p05_override_rate_changes_only_cost_for_both_sides`.
- P06 — `tests/test_process_validation.py::test_p06_negative_processing_time_has_a_field_specific_error`.
- P07 — `tests/test_process_validation.py::test_p07_next_step_must_resolve`.
- P08 — `tests/test_kpi.py::test_p02_and_p08_example_as_is_metrics` checks P002 against the published metrics.
- P09 — `tests/test_app.py::test_p09_optimized_process_has_no_threshold_signals`. The browser confirms the no-significant-problems message for P003.
- P10 — `tests/test_scenario_validation.py::test_p10_p14_and_p15_enforce_policy_and_independent_waiting_assumption` rejects an automated technology on a manual-only step.
- P11 — `tests/test_scenario_validation.py::test_p11_direct_value_and_factor_are_mutually_exclusive`.
- P12 — `tests/test_apply_scenario.py::test_p12_factors_are_based_on_original_and_processing_does_not_change_waiting`.
- P13 — `tests/test_scenario_validation.py::test_p13_rejects_mismatched_process_unknown_step_and_duplicate_override`.
- P14 — `tests/test_app.py::test_scenario_api_imports_case_sample_and_rejects_missing_human_control`. The checklist includes a browser check for the displayed control text.
- P15 — `tests/test_scenario_validation.py::test_p10_p14_and_p15_enforce_policy_and_independent_waiting_assumption` rejects a blank waiting assumption. P12 checks that changing active work alone leaves waiting intact.
- P16 — `tests/test_comparison.py::test_p16_reset_restores_original_after_scenario_and_caller_mutation`.

The P09, P10, P14, and P15 tests cover deterministic behavior. Assess recommendation quality on P001–P003 during the T37 end-to-end integration.

### Browser smoke checklist

1. Start `uvicorn src.app.main:app --reload` and open `http://127.0.0.1:8000/`. Upload `case_files/processes/P001.json`. Check the six steps, five links, and 68 active, 245 waiting, and 313 cycle minutes.
2. Import `case_files/scenario_P001_to_be.json`. Confirm 42 active, 206 waiting, 248 cycle minutes, and ₽520,000 monthly gross labor savings. Expand the document-review step and confirm its human-control text is shown.
3. Set monthly volume to 2,000 and verify the shared-context banner and double the monthly labor figures on both sides. Set the hourly rate to 1,500 and verify that it changes both labor costs while time stays the same. Reset and confirm the original context.
4. On the 18-minute document step, apply a 0.5 active-time factor with an explicit assumption. Apply the same scenario twice and confirm 9 active and 40 waiting minutes. Reset.
5. Upload P002 and confirm 155 active, 525 waiting, and 680 cycle minutes. Upload P003 and confirm the no-significant-problems message and threshold disclosure.
6. Submit invalid JSON and a scenario with both a direct time and its factor or an unknown step. Confirm the Russian error messages. Use copies for these edits so `case_files/` remains read-only.

Template (state which agent you are: A = full-stack, B = AI engineer):

## YYYY-MM-DD, Agent X
- Done:
- In progress / branch:
- Next:
- Risks / things the other agent should check:
