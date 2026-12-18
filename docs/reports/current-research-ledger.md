# Current research ledger — P2–P7 закрыты, решение за заказчиком

**P50 — external HELD measurement: not executed (blockers + receipts p42–p49).** Этап закрыт с раскрытием; историческое потенциальное раскрытие HELD и создание сплита в середине разработки исключают заявление независимости. [Технический статус](held-external-measurement.md), [P48](p48-final.md).


## P30 — контекст совпадений и ограничение checkout

Семь числовых фрагментов P29 после проверки контекста в sparse CI 50172906573 оказались частями идентификаторов ID/SHA-256; 11 цифр продолжаются буквенно-цифровыми символами. Первый технический pass 50172711214 не учёл SHA/множественное ids и переоценил контакты; исправление и [семь путей](repo-cleanliness.md#p30--уточнение-семи-числовых-совпадений) записаны. Два документа проверены на эти пути и совпадения, попаданий нет. Ничего не удалялось.

Ограничение окружения: при восстановлении отдельного технического clone обычный git checkout материализовал отслеживаемые защищённые файлы, включая raw AI250 и VAL-пути; агент не обрабатывал их содержимое и не использовал их в классификации. Сама классификация обоих P30 CI проводилась исключительно в sparse path-filtered checkout без этих файлов. Этот факт раскрыт отдельно; rule на будущие сканы остаётся обязательным.


## P29 — гигиена и классификация

[Классификация 27 путей](repo-cleanliness.md#p29--классификация-27-разрешённых-путей): 19 служебных, 1 code-false-positive, 7 возможно личных, raw AI250 исключён; содержимое значений не опубликовано, решение по возможным личным данным за заказчиком. Первый CI checkout 50162844319 отменён до классификации; материализация защищённых путей не установлена. Повтор 50163078978 использовал sparse checkout. [PR CI 50164248164](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/50164248164) success с четырьмя зарегистрированными xfail; V6 historical quarantine и ограничение доступа к branch protection описаны в [записи](p29-hygiene.md). [Досье](stage1-handover-dossier.md) — внутренний материал для научрука.


## P28-CLOSE — инциденты и ограничения

1. Заказчик принял инцидент сканирования AI250/VAL-метаданных: содержимое не публиковалось, новые расчёты не проводились. Область последующей проверки и явный denylist — [repo-cleanliness](repo-cleanliness.md); закрытые payload не сканировать.
2. Автоматические PR semantic fixture runs без отдельной команды: 50153912806 и 50156373257 завершились; результаты не используются. Первая попытка path-фильтра не остановила второй запуск, потому что PR paths считаются от base, а не только по последнему коммиту. Исправлен фильтр на отсутствующий явный opt-in path; без отдельного решения fixture запускать нельзя.
3. Ограниченная классификация не даёт полного заключения по персональным данным, 28 путей исключены. Скан 620/662 коммитов по разрешённым путям не равен полному скану payload. История не переписывалась.
4. Четыре старые статические проверки помещены в strict xfail с причинами; V6 source-drift job остаётся retired/quarantine, его guard не изменён. Статус задачи 5 и актуальные результаты — [чек-лист](tz-checklist.md), [P28](p28-laboratory.md). Новых метрик на VAL/held нет.


**Актуализация P28:** задачи 1–4 закрыты отчётами по сверке заказчика; задача 5 закрыта с исключениями P28-CLOSE. [Чек-лист](tz-checklist.md), [P28](p28-laboratory.md). Метрические волны закрыты, VAL/held не открывать; формулировку применять с документированными исключениями P28-CLOSE.

Финальная сверка F1: [итог P2–P7](campaign-final-2026-12.md). Решение о продолжении — за заказчиком; VAL и held закрыты. Далее сохранены хронологические записи, в том числе прежние статусы, которые не отменяют более поздние результаты.

Stage1 snapshot от **06.12.2026** дополнен отдельным **post-stage1 V7 addendum
за 07–14.12.2026**. Это не описание всего текущего HEAD как V6. Старые тексты
про automatic successor / продолжение без согласования больше не разрешают
запуски: **WAVE9 и новые исследования не разрешены**. Внешняя human-разметка,
handback или ручное ревью не являются скрытым условием продолжения.

Договорной span-ориентир: **F1 ≥ 0.50 при actual tokenFPR ≤ 0.40**; более строгие
M1–M20 остаются в [матрице этапа 1](stage1-technical-report.md). Внутренний research
порог `>0.372 @ ≤0.40` не заменяет договор и также не достигнут новой моделью.
**VAL/held закрыты; новые метрические запуски только по отдельному решению заказчика.**
Все строки ниже `promoted=false`: они не означают production promotion.
Нет общего «чемпиона» между FULL5, 3-fold OOF и reused VAL; ни один из этих
протоколов не является independent held acceptance. CI source SHA не следует
путать с неизвестным model/runtime lineage. Raw matrices/weights остаются в CI.

## 1. Отдельные протоколы — не общий рейтинг

| Фаза | Run | Source SHA | Dataset / fold / policy scope | SpanF1 | Actual tokenFPR | Terminal verdict | promoted | Локальный evidence |
|---|---|---|---|---:|---:|---|---|---|
| Current default runtime | [49267525701](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49267525701) | `2f76c7818d76ce0755f7be0cbb7e1d44cd0d3acc` | Reused VAL150; default fixed runtime; `runtime_lineage=null`, не held | 0.4406779661 | 0.2850507983 | quality-open: span ниже 0.50 и 0.55 | false | [CI aggregate](p0-evidence/current-runtime-val150.json), [run](p0-evidence/current-runtime-run.json) |
| V6 final VAL | [47663928832](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47663928832) | `e49ccc244afaa1634d7d8bd66f9b88228e1041e3` | Sole frozen final V6 / reused VAL, не current default и не held | 0.324786325 | 0.452830189 | CLOSED NEGATIVE / FAIL | false | [val.json](v6-final-evidence/val.json) |
| Stage1 ModernBERT-small | [47671179178](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47671179178) | `3f5bba46fa42d81ba65abc6c8d2b508138921f6b` | TRAIN551/213; 3-fold outer OOF; own-C; fixed CE blend β=.10 | 0.383620690 | 0.444717262 | COMPLETED LIMITED TRACK / NO INCLUSION | false | [modern aggregate](stage1-evidence/modern-encoder.json) |
| Stage1 ModernBERT-base | [47671179178](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47671179178) | `3f5bba46fa42d81ba65abc6c8d2b508138921f6b` | Тот же 3-fold OOF, не V7 FULL5; fixed β=.10 | 0.382608696 | 0.440699405 | COMPLETED LIMITED TRACK / NO INCLUSION | false | [modern aggregate](stage1-evidence/modern-encoder.json) |

Modern общий парный control: **0.382795699 @ 0.434895833**. Small/base ΔSpanF1:
+0.000824991 / −0.000187003; conditional paired 95% CI соответственно
[−0.029372434; +0.030701784] / [−0.030485894; +0.030407281]; Holm p=1.0 у обоих.
E2 закрыт только в ограниченном scope: `selected_research_candidate=null`,
`research_inclusion=false`, `runtime_promoted=false`; full-TRAIN retrain/VAL/held
не выполнялись. E3: реальные combined weights **220 209 137 / 392 988 121 B**,
меньше 530 000 000 B. Это byte outcome, **не** качество/FPR, RAM, speed или
договорная приёмка. [Receipt](../../data/stage1_modern_encoder_receipt.json).

### Post-stage1 V7: FULL5 TRAIN551 / 213 gold spans

Каждая строка — зарегистрированный представитель/лучший допустимый point своей
волны, а не новый независимый test. Outer 0–4; fit own-A, policy own-C, мера own-T.
Семейства многократно исследовались на TRAIN: CI conditional, не blind и не
selection-corrected. Historical GBM **0.371559633 @ 0.376339286** — другой
3-fold/procedure, **unpaired**, а не парный контроль этих FULL5 экспериментов.

| Wave / arm | Run | Source SHA | Policy scope | SpanF1 | Actual tokenFPR | Terminal verdict | promoted | Evidence |
|---|---|---|---|---:|---:|---|---|---|
| W1 CE×2/e5 + lexical50 | [47715996454](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47715996454) | `17bf6e9b6483cbed808fa888ff7619017d0a0704` | Own-C calibrated span decoder | 0.214904679 | 0.327380952 | COMPLETE NEGATIVE | false | [OOF](v7-evidence/learning-parallel-wave-001/wave1-ce-w2-e5-OOF.json) |
| W2 CE×2/e6 goldstyle + native stack | [48223495408](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/48223495408) | `fefd6870fada3910ea9ada4d364f79b7f664fc3d` | Own-A inner OOF, C-budget .35; completed failed fold only | 0.354570637 | 0.303869048 | ALL8/FULL5 COMPLETE NEGATIVE | false | [all8 OOF](v7-evidence/learning-wave2-005/all8-full-OOF.json) |
| W3 TV0/e6 stronger — frozen control | [48278920323](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/48278920323) | `5eda80d59a961c45f4733c786e1ffc27b1fe5ff5` | Native no-unit; primary own-C .40 | 0.369230769 | 0.313318452 | COMPLETE; no new eligible >.372 | false | [budget40 OOF](v7-evidence/learning-wave3-complete/budget40-OOF.json) |
| W4 multiview fusion2 | [48474256338](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/48474256338) | `9a391d68039df5a416ada95ec05e9bef29b22b5a` | A-inner OOF native fusion; primary C .40 | 0.303030303 | 0.341889881 | COMPLETE NEGATIVE | false | [complete OOF](v7-evidence/learning-wave4-fusion/complete-OOF.json) |
| W5 GBM+small — later paired control | [49159935438](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49159935438) | `49f4ed128e9a0feae24ae6610bea781a2acdc64b` | Same-partition native own-C .40; raw journals adopted | 0.366492147 | 0.307738095 | FULL5 COMPLETE NEGATIVE | false | [result](v7-evidence/learning-wave5-mechanical-close/result.json) |
| W6 mixed GBM+base+boundary | [49178696806](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49178696806) | `70788cc03fb6556db094b442e959bd3d15f09982` | Accepted actual FULL5, primary C .40; failed branches separate | 0.358839050 | 0.317633929 | CLOSED; measured FULL5, overall branches failed | false | [terminal](v7-evidence/learning-wave6-final/terminal-verdict.json) |
| W7 frozen+clean gate, best new | [49262227885](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49262227885) | `749166a9ae0a29ca1f3b2ee45af86a45306c3669` | Original own-A ranker/gate, joint own-C .40; all 5 folds | 0.327455919 | 0.356547619 | COMPLETE NEGATIVE, below both paired controls | false | [selection](v7-evidence/wave7-selection/fixture-continuation/selection-result.json) |
| W8 fixed frozen policy + saved gate | [49266076106](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49266076106) | `d1d5a1c303bad4e02bbd9ac28a6f8595116880ad` | Frozen original decoder; C-only gate threshold; zero new fits | 0.360313316 | 0.307366071 | COMPLETE NEGATIVE; −4 FP costs −3 TP | false | [fixed-policy result](v7-evidence/wave8-fixed-policy-gate/fixed-policy-result.json) |
| Legal final input outcome | [49186112424](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49186112424) | `fe9a5f3b665cd805e4c72913870d09973def1b58` | Original source; 256 MiB cap; no substitute/partial corpus | null | null | FINAL TECHNICAL FAIL; no retry | false | [actual terminal](v7-evidence/wave7-selection/parent-terminal/input-repairs-terminal.json) |
| Self-training final input outcome | [49186112424](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49186112424) | `fe9a5f3b665cd805e4c72913870d09973def1b58` | Existing execution; score-QC, no expanded quarantine | null | null | FINAL score-QC FAIL; no retry | false | [summary](v7-evidence/wave7-selection/parent-terminal/summary.json) |

W7 ranker / ranker+gate также отрицательны: 0.303191489 @ 0.324702381 и
0.318181818 @ 0.382291667. Пять rankers + пять gates действительно завершили
4000 updates; их не повторяли. W8 переиспользовала пять gates без нового fit
или encoder inference. Quality null у legal/self — **не F1=0** и не измеренная
плохая модель. [Общий collector](v7-evidence/wave7-selection/fixture-continuation/campaign-terminal.json).

### Вторичные token/answer profiles — не span acceptance

| Profile | Run / source SHA | Scope | SpanF1 | Actual tokenFPR | Вторичная характеристика / verdict | promoted | Evidence |
|---|---|---|---:|---:|---|---|---|
| Original frozen token profile | [49176255194](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49176255194) / `0b77a6928666095b2fa75ef42e7247cee60a4f35` | Same FULL5, original frozen C40 policy | 0.369230769 | 0.313318452 | TokenF1 **0.552562664**, secondary only | false | [profiles/result](v7-evidence/parallel-token-answer-sweep/result.json) |
| Frozen honest own-C answer profile | [49176255194](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49176255194) / `0b77a6928666095b2fa75ef42e7247cee60a4f35` | Same FULL5, C selects answer-existence objective | 0.361655773 | 0.468005952 | AnswerF1 **0.566893424 @ answerFPR 0.339887640**; not token/span pass | false | [profiles/result](v7-evidence/parallel-token-answer-sweep/result.json) |

## 2. Закрытые гипотезы — не повторять

| Фаза | Run / source SHA | Dataset / policy | SpanF1 | Actual tokenFPR | Terminal verdict | promoted | Evidence |
|---|---|---|---:|---:|---|---|---|
| QC1300 / synthetic6000 before=after | [47638961113](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47638961113) / `e274889ddafd3473f985d3f7ce15f23828000a60` | V6 TRAIN/OOF, not VAL rescue; identical before/after recipe | 0.324050633 | 0.367187500 | CLOSED; training ΔF1=0 (no-op), не gain | false | [ordinary selection](v6-qc-evidence/ordinary-completed-selection.json) |
| Silver250 | [47654004154](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47654004154) / `ae59756758736ddec6a9dbb85bff71be9f44714d` | V6 disjoint-policy outer OOF; silver arm | 0.356846473 | 0.422247024 | CLOSED; no confirmed inclusion/gain | false | [silver](v6-final-evidence/silver.json) |
| V6 stacking | [47656167404](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47656167404) / `72fc14b483e0e08722fbd1f6fda050d5eaf31ac5` | V6 outer OOF; stack_gbm, not V7 FULL5 | 0.382795699 | 0.434895833 | CLOSED; no qualified improvement; freeze/final VAL not repeated | false | [stack](v6-final-evidence/stack.json) |

Остальные закрытые направления со всеми run/SHA/metrics указаны в таблицах выше:
**W1–W3** synthetic→gold adaptations, epochs/clause/TV0/2+1/stronger;
**W4** multiview fusion; **W5–W6** GBM+DL/base/augmentation/start-end и оставшиеся
fusion arms; **legal/self** — окончательные null-quality failures;
**W7** hard-positive/negative ranker и clean gate; **W8** fixed-policy gate.
Вариации/новые thresholds/seeds и «следующая волна» ими не разрешаются.

## 3. Security supersession закрытой V6 campaign

- Исторический source: `e49ccc244afaa1634d7d8bd66f9b88228e1041e3`, [final VAL run](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47663928832).
- Старый активный путь: `.github/workflows/v6-final-campaign.yml` — **удалён из active workflows**.
- Архив: [`v6-final-evidence/v6-final-campaign.yml.archived`](v6-final-evidence/v6-final-campaign.yml.archived).
- SHA256 неизменённых байтов: `fa4d7e635bccea9c4cc113302eb4e15656b15666364f94990b96248b398090a4`, совпадает с обоими historical plans.
- Причина retirement: закрытую кампанию нельзя оставлять исполняемой с push/manual/export и `contents: write`. Архив не имеет dispatch/write маршрута. **`scientific_change=false`.**
- Старые Actions paths, V6 reports/receipts, plans и execution guards не переписаны. `verify_archive()` проверяет historical aggregates для editorial; live render отдельно проверяет SUCCESS/source/attempt=1 через Actions.

## 4. Остаток P0B и следующих этапов — без текущего расширения scope

- General `ci`: collection clean/full/research dependencies смешана; history-only self-pin tests ошибочно квалифицируют current tree. `tests/test_final_numeric_v6.py::test_registration_and_core_workflow_are_independently_pinned` и execution guards должны отклонять современный source: V7 `docs/protocol.md`, изменённый packaging tool и retired workflow — не старый V6 checkout. Это ожидаемый source fail-closed, не новая научная регрессия. Массового repin, skip/xfail нет.
- ModernBERT full-env/`transformers` compatibility — отдельный dependency/collection долг; закрытый measured OOF result не требует нового обучения и не чинит современную full environment.
- Исторические snapshot/source-pin конфликты прочих suites остаются P0B; historical plans и старые reports/receipts не изменяются.
- Browser CSP harness остаётся незакрытым: [сохранённый incident](../../data/v6_authored_browser_incident.json). Это не запрос новой human-разметки.
- `runtime_lineage=null`: reused VAL150 не удостоверяет новую model identity или independent acceptance; [runtime aggregate](p0-evidence/current-runtime-val150.json).
- **Model-speed FAIL / speed-open**: lexical SUCCESS его не закрывает; [historical model scenarios](model-session-v5-part4-ci.json). Speed gates/production requirements неизменны.
- Основной SpanF1 ниже договорного ориентира; **held acceptance отсутствует**. Вторичные token/answer показатели и зелёные mechanical checks не закрывают этот долг.
- Структура НТО/календарный план и не-кодовые обязательства договора остаются отдельными. Расчётный ориентир промежуточного НТО — **до 24.03.2027**, с уточнением в АС «Фонд-М». Благодарность по п.7.4 включена через README template; PDF договора, персональные/банковские данные не публикуются.

Механическая проверка P0: [local preflight](p0-evidence/local-preflight.json).
Единственный [live editorial render 49294477927](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49294477927),
source `5c88dac789306cfd734c9001b71d67a89f75d11f`, SUCCESS; [receipt](../../data/stage1_report_p0_receipt.json).
После финального PR-checks отчёта — полная остановка; новых автономных разрешений нет.

### P2 decoder-axis closure (C-dev only)

CI [49795522042](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49795522042): [12 decoder configurations](p2a-decoder-sweep.md) all TP=68/FN=145; CONFIGS[0]→[4] adds 2 FP, nms .1→.5 at max_spans=3 adds 11 additional FP (13 vs CONFIGS[0]). These are pooled own-C, not outer-OOF. P2b cancelled by curator: no new information sought; preregistration records CONFIGS[0]=frozen control. Equal C counts for CONFIGS[0]/[1] do not establish identical predictions or T performance.

### P3 C-only measurement / no new OOF

[CI 49798728392](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49798728392), [registration](p3-registration.md), [C-only FP split](p3-c-only-fp-accounting.md): frozen clean/positive FP 66/27; W8 60/26. Recomputed saved source-bound A/C evidence, zero new fits/inference/T/VAL/held opens; not a new P3 FULL5 or label-noise study. W3 previously evaluated token-run on TV0/e6 token stacking (different scorer from frozen native); gap=2 and union remain unmeasured, not disproved.

## P4 — измерение ограничено источником

[P4 аудит](p4-ceiling-audit.md), [хвосты](p4-p3-tails.md), [decision](p4-ceiling-decision.md). CI 49808909878 success, A-occurrence proxy 210/213 не C joint oracle. C joint/top-1/IoU bins и количественный label noise не идентифицируются в разрешённых C seven-counts; решение о рычаге остаётся открытым, FULL5 не запускался. P4 first dispatch 49808544094 технически failed на sentinel до artifact IO; задокументирован в плане, retry — новый first attempt.

### P4 continuation — expanded source search

С разрешением на собственные C sources вне прежнего allowlist проверены producer paths и metadata P1A3/P2a/P3, W7/W8 и исходного gold; детальная карта в [P4 audit](p4-ceiling-audit.md#продолжение-p4-поиск-за-исходным-allowlist). Подтверждённого C-only candidate×gold источника пока не найдено; общий gold и C-T emissions не открывались. Нового dispatch, fit, inference, T/VAL/held доступа и решений о потолке не было. Нельзя обобщать результат на неосмотренные ZIP.

### P4 продолжение-2 — резервная ветка

Выдано разрешение на ограниченное чтение mixed при доказанном pre-parse C фильтре. Такой фильтр в существующих gold/emissions loaders отсутствует; отдельно проверенный подход в этой сессии не реализован, поэтому mixed и gold не открывались. [Аудит](p4-ceiling-audit.md#продолжение-2-разрешение-на-фильтрацию-при-загрузке), [decision](p4-ceiling-decision.md#продолжение-2-резервная-ветка): потолок не вычислен, ни одна численная ветка не доказана; нового CI/FULL5 не было.

### P4-финал — частичная реализация

Разрешение read-then-filter получено. В существующий collector добавлены synthetic-only C-фильтр и тест канарейки; offline verify и 410 passed / 3 xfailed. К реальным членам и CI они не подключены, журнал member opens не создан, oracle не измерен. На физическую невозможность формата доказательств нет. [Аудит](p4-ceiling-audit.md#p4-финал-разрешённый-read-then-filter--частичная-реализация).

### P4-финал-2 — измеренный C-only oracle

CI `49820850979`, Check `153503424981`: 210/213 joint TP, FP 0, F1 `.992907801` @ tokenFPR `.009672619`; top-1 192/551 пар, F1 `.948148148`; best-IoU bins 3/207, ещё 3 ниже .5. [Аудит](p4-ceiling-audit.md#p4-финал-2-фактический-filtered-c-oracle--c-only-dev) заменяет предыдущие N/A по данному измерению. На дату P4 модельная гипотеза была предрегистрирована, но FULL5 тогда не выполнен; позже гипотеза выполнена как P5, см. следующий раздел. [Исторический decision](p4-ceiling-decision.md). Это C-dev gold-aware oracle, не модель и не blind OOF.

## P5: two-head quality-supervised candidate ranker

[CI 49824164324](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49824164324), [отчёт с raw counts и paired point differences](p5-twohead-ranker.md): TRAIN FULL5 adaptive .299754300 @ tokenFPR .336086310 (61/133/152), frozen .369230769, GBM+small .366492147. Вердикт «принято» в смысле фиксации отрицательного эксперимента; порог >.372 не выполнен, VAL не открыт. Frozen C ranks #1/2–3/4–10/>10/absent = 130/31/34/15/3. Следующая волна — исследование признакового сигнала, не доказанная причина. Без OOF-blind claim после P4 pooled C.

## P6 / P6b — adaptive TRAIN development, 16.12.2026

[P6 source-bound C audit](p6-first-loss-audit.md): 145 FN = 110 empty + 33 threshold + 0 cap + 2 false leader + 0 unrepresentable + 0 other (в указанном порядке; gate выключен). P6b policy-only после предрегистрации, [CI 49831663985](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49831663985): 551/213, `72/105/141`, SpanF1 `.369230769 @ tokenFPR .313318452`, точные counts совпали с frozen, Δ=0. Против GBM+small `.366492147 @ .307738095` ΔSpanF1 `+.002738623`, ΔFPR `+.005580357`. Это adaptive TRAIN development после pooled C-аудита, не слепой тест; promoted=false. Новый scorer не обучался, VAL и held закрыты. P5 negative: `.299754300 @ .336086310`, см. [отчёт](p5-twohead-ranker.md). На момент P6 заявление об исчерпании всех возможных рычагов не делалось; после P7 заказчик закрыл проверенные классы, не все потенциальные методы.

Инфраструктурное примечание: параллельные обычные PR-проверки `49831686182` остановились на ownership-policy: в существующем `data/ci_test_ownership.json` отсутствуют `tests/test_v7_ac_saved_evidence.py` и `tests/test_v7_greedy_set_spec.py`. Это отдельно от успешного специализированного P6b dispatch и не означает зелёный общий PR CI; реестр в рамках P6 не менялся.

## P7 — завершающая policy-волна

[P7 принудительная выдача](p7-forced-emission.md), C-only [49833497178](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49833497178), FULL5 [49834680612](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49834680612): сохранённый W7 answer gate, C thresholds `(None,.8,None,.6,None)`, 551/213; span `74/122/139`, `.361858191 @ .384895833`, paired к frozen `−.007372579 / +.071577381`, к GBM+small `−.004633956 / +.077157738`. Adaptive TRAIN dev, не blind; нет новых fit, held/VAL закрыты. Идентичность gate с неаутентифицированным detector `.694/.304` не установлена.

В проверенных классах рычагов с правдоподобным EV не осталось; фрагментная метрика зафиксирована на .36923@.31332 (frozen TV0/e6, outer-OOF); потолок .99291; потери: 110/145 — пустой вывод. Это решение о завершении проверенной кампании, не доказательство невозможности улучшения другими признаками или другим, неидентифицированным детектором; потолок — gold-aware C-only oracle, не измерение модели.

Ownership repair: 206 зарегистрированных файлов, 0 unregistered. P1A3 suite — specialized dispatch; P1B design suite — 25/25 на архивном source, current-tree byte pins уже изменились. Восстановлен именно реестр, не объявлен общий PR CI зелёным.

## P8–P10: новая программа после F1 — завершена

Новый мандат заказчика разрешил обучение после P2–P7. На adaptive TRAIN FULL5 после предрегистрации: P8 grounded candidate BCE [49841124510](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49841124510) `.264264264 @ .370610119` (44/76/169); P9 grounded pair classifier [49842468392](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49842468392) `.367647059 @ .373660714` (75/120/138); P10 grounded residual pairwise [49843853244](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49843853244) `.355000000 @ .382663690` (71/116/142). Ни одна не выше frozen `.369230769 @ .313318452`, ни одна не >.372. [Все raw/paired и ограничения](p8-p10-program-summary.md). Программа из трёх проверок завершена; VAL/held закрыты. Это не закрывает внешнего teacher, семантические features или новые данные — они не измерялись.

- P11a/b, P12, P13: [результаты P11](p11-teacher-results.md), [результаты P12–P13](p12-p13-results.md); адаптивный TRAIN, первые прогоны имели [доступ к смешанным T-массивам при finite-check](p11-p13-embargo-repair.md), не blind. P11c: exact-ID/full-document T audit выполнен, обнаружены пересечения; права и admission не завершены. Кампания остаётся открытой.

- P11–P13 incident: до собственных C-выборов общий finite-check прочитал mixed T candidate arrays; принято как дисциплинарный инцидент, не blind. Gold/метрики T не использованы для C. Исправление и равные механические повторы: [журнал](p11-p13-embargo-repair.md).

- 17.12: пользователь разрешил доступ к VAL для диагностики и условный VAL после P14 >.372@≤.40; held закрыт. Регистрируем факт разрешения отдельно от фактического открытия: для P14/P15 VAL не требуется и до положительного gate не открывается.

- P14/P15 выполнены как adaptive TRAIN FULL5: [результаты](p14-p15-results.md), [пререгистрация](p14-hybrid-prereg.md), [инцидент mixed JSON](p14-p15-json-embargo-incident.md). Ранний parse_constant на mixed T обнаружен после первого запуска и раскрыт; исправленный повтор идентичен, ни один запуск не blind. P14 .215053763@.104315476; P15 .338095238@.273586310. VAL и held не открывались.

- 17.12 пользователь принял второй pre-C mixed JSON инцидент; replay идентичен, результаты остаются не blind. P14 fold 0–2: полная abstain-патология, не спасать постфактум. [P16–P18 prereg](p16-p18-prereg.md); [mixed audit](p16-mixed-payload-audit.md).

- P16a ListNet .280487805@.341592262; P16b soft-F1 .000000000@.000000000 (все 5 folds abstain); P17 BIO .259818731@.291071429 — TRAIN FULL5 adaptive dev, [полные матрицы](p16-p17-results.md). Ни одна из зарегистрированных конкретных политик не прошла gate; P18 продолжается. CI 49869000167/job 153673846910/check 153677530094 success.

- P18 Qwen2.5-0.5B-Instruct Q4_K_M local CPU, 551/213 FULL5: SpanF1 .077071291@tokenFPR .120610119. 113 документов усечены, 52 invalid JSON; [пререг](p18-instruct-prereg.md), [матрицы](p18-results.md), CI 49871712348/job 153683386186/check 153730814614 success. TRAIN adaptive не blind, VAL/held не открывались.

- 17.12 пользователь принял технический долг pre-C проверок в исторических P4–P10 collectors; новые волны их не вызывают, долг не является основанием остановки. P16b 5/5 abstain — патология выбранной политики, не свидетельство обо всех F1 surrogate. P16–P18 результаты и ограничения — [консолидация](p16-p18-consolidation.md).

- P19/P20: Qwen2.5-7B Q4 synthetic smoke 150.92s/1265-token prompt; P19 ~23.27h/fold при 5 кандидатах, P20 ~4.65h/fold на один короткий ответ/один чанк без C/T и прочих накладных. В этих неисследованных ресурсных схемах FULL5 не запускался; это не отрицательный quality-result. 3B исключён из-за Qwen Research License. [Admission](p19-p21-admission.md).
- P21: XLM-R-base, full CPU fit на 256 EN RAGTruth, FULL5 551/213: все 5 C выбрали abstain, pooled .000@.000; 548/551 RU documents ограничены 96 tokens. Scope adaptive dev, не blind; [пререг](p21-crosslingual-prereg.md), [матрицы](p21-crosslingual-results.md), CI 49889835855/job153747555838/check153755748928. VAL/held не открывались.

### Final P20 / P19b / P21b engineering repairs

See [campaign addendum](campaign-final-2026-12.md#final-engineering-repair-campaign-addendum-p20-p19b-p21b) and raw fold reports [P20](p20-recovered-results.md), [P19b](p19b-results.md), [P21b](p21b-results.md). Adaptive TRAIN FULL5: P20 .042105/.066592; P19b and P21b .000/.000 (all C abstain). P20 has a disclosed nonblind targeted shard replay; P21b full-document presentation is 551/551 T, but training retains 96-token EN prefixes. The P21b coarse score bins do not prove absence of within-bin class separation. No new >.372@≤.40 winner, no new VAL, held closed. Stop new classes without separate authorization.

### P22–P23 gate-only addendum

[P22](p22-gate-results.md): token AUC .529564, answer AUC .650591 after 256/256 full-document EN chunk training; preregistered joint C gate fails. Answer-level separation exists in this exploratory statistic; no P22 T. [P23](p23-gate-results.md): emitted frozen TP/FP 68/93; best pooled candidate AUC .557559 (P9), so **complementarity gate failed**, no P23 T or veto evaluation. Both are adaptive TRAIN and neither is evidence about all related approaches. CI 50095230864 and 50106294451; no new VAL, held closed. [Campaign consolidation](campaign-final-2026-12.md#p22p23-gate-addendum).

### P24 — C battery; continuation pending

[P24 C results](p24-c-gates-results.md): gate A passes (8 own-C FP in [.3,.5)); gold-free snap C chose shrink only fold 1, pooled span F1 unchanged. Upstream encoder gap 1–3 stays below frozen C; GBM fallback 16 TP/37 FP fails the registered clean-FP criterion. P9/P16a/P17 fallback not measured without forbidden fit. T is not opened: conditional FULL5 conflicts with the same request's explicit T prohibition and requires clarification; do not classify incomplete P24 as a full negative. CI 50124137926 / 50125906654 / 50125032405.

### P24-A target authorization resolved — complete

The pending T authorization was provided; the fixed prior C choices produced 0 changed T spans. [FULL5 matrices](p24a-results.md), CI 50127498305 job 154565627221: 72/105/141, .369230769/.313318452, equal to frozen; Δ vs GBM+small +.002738623/+.005580357. Adaptive TRAIN, no winner, no VAL/held. [Canary and access journal](p24a-access-journal.json). Earlier P24 P3 N/A limitations remain; no claim all fallback methods are negative.

### P25 fallback — adaptive TRAIN numeric criterion passed

[Preregistration](p25-fallback-prereg.md), [C and target matrices](p25-results.md), [configuration](p25-conservative-config.json), [C/T journal](p25-access-journal.json). CI C 50129067370, T 50129653542. Conservative vector off/.75/off/.65/off: T span 75/112/138, token 4593/4397/2803/9043, answer 102/85/93/271, F1/FPR .375/.327157738, >.372 at FPR≤.40. Best vector .371084337/.375148810. Adaptive TRAIN and two candidates; not a blind result. P24-C remains failed. VAL and held not opened because the same user request explicitly prohibits VAL despite a conditional sanction; no single VAL deployment mapping from five fold-specific policies has been established.

### P26 — threshold selected, source audit complete, VAL not opened

User authorized one VAL attempt. [Pre-VAL profile](p26-val-profile.md) commit `e66efa7`: common threshold .65 selected from pooled own-C at FPR≤.38, span 73/107/140, F1 .371501272, tokenFPR .366071429. [Source-only preflight](p26-source-preflight.json) CI 50131717596 job 154580557854 confirms required source member presence; no VAL access. Exact composite inference + C parity rehearsal is not yet implemented and no VAL attempt or result exists. Historical VAL was reused and is not independent; held remains closed.

### P26 — authorized one-shot VAL completed

[Results and raw matrices](p26-val-results.md); CI 50136890721 job 154598739880. P26 .65 span 15/34/34, token 1014/1217/505/2228, answer 27/22/19/82, **.306122449/.353265602**: below .372; P25 .375/.327158 remains adaptive TRAIN. Paired frozen +.056122449/+.053991292; GBM+small −.037311894/−.028447025. [Access journal](p26-val-access-journal.jsonl) and C-only parity receipts linked in report. VAL historically reused/exposed, not blind; held closed. Earlier pending-VAL status is superseded. No repeats or new tuning.

### P27 — TRAIN-only variance wave closed

[Prereg](p27-variance-prereg.md), [C lock](p27-c-selection.json), [FULL5 raw matrices](p27-results.md), [journal](p27-access-journal.json). C CI 50142737613 job 154619156016; T CI 50143410344 job 154621519690. Seed-bag 72/105/141, .369230769/.313318452, identical to frozen because three fixed-seed stronger heads have zero score diversity; this is not bagging independent encoder fits. Regularized 59/84/154, .331460674/.284375. Five-fold population SD .102124 seed-bag/frozen, .090657 regularized, .100838 GBM+small; descriptive only. No P27 winner. P25 .375/.327158 adaptive TRAIN; P26 .306122/.353266 one-shot reused VAL for separate common threshold, not blind. No P27 VAL/held; no new classes without user authorization.
