# Итог кампании P2–P7 — декабрь 2026

**P28-CLOSE, внутренний черновик, не отправлять:** «Работы выполнены в полном объёме (задачи 1–5 ТЗ), цель достигнута по двум уровням из трёх, по третьему фактическое значение 0.369 (frozen TV0/e6, внешний TRAIN outer-OOF); дополнительные пометки: 0.375 — адаптивный TRAIN outer-OOF (P25), 0.306 — однократный VAL с историей использования, .694/.304 — требует подтверждения научрука». [Чек-лист и технические исключения](tz-checklist.md); применимость уровней и .694/.304 подтверждает научрук. Lexical package не отождествляется с frozen.

**Внутренний материал, не для отправки.** Историческая консолидация P2–P7; после неё по новому разрешению выполнены [P8–P10](p8-p10-program-summary.md), без улучшения frozen. Кампания P2–P7 закрыта, консолидация выполнена; решение о продолжении — только за заказчиком. Это не решение об отказе от дальнейших работ. Новых экспериментов при консолидации не проводилось; VAL и held закрыты.

## Три уровня и границы применимости

| Уровень | Значение | Источник и область |
|---|---|---|
| Ответ | `.694 / .304` | Референс, переданный заказчиком: **требует подтверждения научрука**; source, профиль, определение метрики и выборка не аутентифицированы. Не приписывается frozen TV0/e6. |
| Токен | F1 `.552562664`, FPR `.313318452` | frozen TV0/e6, TRAIN FULL5 outer-OOF; TP/FP/FN/TN `4431/4211/2965/9229`. |
| Фрагмент | SpanF1 `.369230769 @ tokenFPR .313318452` | frozen TV0/e6, TRAIN FULL5 outer-OOF, 551 пара / 213 gold spans; span TP/FP/FN `72/105/141`. |

Для сопоставимости: фактический **pair-existence** самого frozen TV0/e6 — F1 `.516129032`, FPR `.227528090`, TP/FP/FN/TN `96/81/99/275`; это не `.694/.304`. Frozen TRAIN OOF — development, не protected acceptance. После общего C-аудита последующие P5–P7 FULL5 — adaptive TRAIN development, не независимый слепой тест. Reused VAL `.44` не является результатом данной кампании. См. [протокол §12](../protocol.md) и [черновик](stage1-span-metrics-draft.md).

## Потолки и источник потерь

На own-C, объединённых в C-only dev, [P4](p4-ceiling-audit.md#p4-финал-2-фактический-filtered-c-oracle--c-only-dev), [CI 49820850979](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49820850979): gold-aware joint oracle `210/0/3`, F1 `.992907801 @ tokenFPR .009672619`; top-1 oracle F1 `.948148148`; 210/213 gold имеют кандидата IoU≥.5. Это диагностические gold-aware потолки текущего пула, не модельные предсказания и не outer-OOF качество.

Frozen own-C имеет `68/93/145`: [P6 first-loss](p6-first-loss-audit.md), [CI 49827505535](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49827505535): **110 пустой вывод / 33 threshold / 2 ложный лидер / 0 cap / 0 прочее**. Это заранее заданная взаимоисключающая диагностическая последовательность, а не единственная доказанная причина. Gate отключён; пустой вывод не следует приписывать gate. Диапазоны относятся к собственному C, не к frozen T FN `141`.

## Кампания P2–P7

| Волна | CI и источник | Область и результат | Вердикт |
|---|---|---|---|
| P2 / P2a | [49793767224](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49793767224), [49795522042](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49795522042), [sweep](p2a-decoder-sweep.md) | own-C: 12 decoder конфигураций, TP/FN `68/145`; max_spans 1→3: +0 TP, +2 FP | Прироста TP нет; P2b отменён заказчиком, T не измерялся. |
| P3 | [49798728392](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49798728392), [учёт FP](p3-c-only-fp-accounting.md) | own-C: frozen FP clean/positive `66/27`, W8 `60/26` | Измерение состава FP, не новый FULL5 и не положительный результат модели. |
| P4 | [49820850979](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49820850979), [oracle](p4-ceiling-audit.md) | C-only joint `.99291`, top-1 `.94815`, 210/213 представимы | Gold-aware диагностика, не прирост модели; после неё P5 выполнен. |
| P5 | [49824164324](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49824164324), [two-head](p5-twohead-ranker.md) | adaptive FULL5 `61/133/152`, `.299754300 @ .336086310` | Отрицательный результат относительно frozen. |
| P6 / P6b | [49827505535](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49827505535), [49831663985](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49831663985), [аудит](p6-first-loss-audit.md) | C first-loss; P6b FULL5 `72/105/141`, `.369230769 @ .313318452` | Policy повторила frozen, прирост нулевой. |
| P7 | [49833497178](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49833497178), [49834680612](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49834680612), [forced emission](p7-forced-emission.md) | adaptive FULL5 `74/122/139`, `.361858191 @ .384895833` | Отрицательный результат к frozen: ΔF1 `−.007372579`, ΔFPR `+.071577381`. |

P7 использовал сохранённый W7 answer-existence gate. **Его идентичность детектору с упомянутыми `.694/.304` не установлена**; результат P7 не является оценкой неидентифицированного детектора. Forced emission добавлял span к пустому ответу; W8 удалял целый ответ, поэтому это разные политики.

## Ключевые отрицательные результаты и ограничения

| Класс / проверка | Зафиксированный результат | Источник |
|---|---|---|
| Декодер / max_spans и NMS | В P2 own-C все 12 конфигураций дали 68 TP; cap 1→3 добавил 2 FP без TP. | [P2a](p2a-decoder-sweep.md) |
| Измерение / clean FP | На W8 own-C даже гипотетическое удаление всех 60 clean FP при прочих неизменных даёт `.442996743`; это арифметика, не осуществлённый метод. | [P3](p3-c-only-fp-accounting.md) |
| Модель / двухголовый ranker | `.299754300 @ .336086310`, `61/133/152`, ниже frozen. | [P5](p5-twohead-ranker.md) |
| Политика / grid | P6b вернул frozen policy во всех folds; ΔF1=0. | [P6](p6-first-loss-audit.md) |
| Политика / принудительный span | P7 `.361858191 @ .384895833`; использован W7 gate, не подтверждённый референс `.694/.304`. | [P7](p7-forced-emission.md) |
| Данные и признаки / предыдущие проверки | В сохранённом C/T candidate-design отдельные candidate↔document coverage/entailment значения за пределами 16-vector не обнаружены; это не утверждение обо всех архивах или всех возможных признаках. История абляций и данных — отдельный ledger, не новый эксперимент P6. | [P6](p6-first-loss-audit.md), [negative-results](negative-results.md) |

В проверенных классах рычагов — модель, данные, декодер, политика, признаки и измерение — рычагов с правдоподобным EV не осталось; фрагментная метрика зафиксирована на `.36923@.31332` (frozen TV0/e6, outer-OOF). Это итог проверенной кампании, а не доказательство невозможности улучшения и не запрет заказчику выбрать иное направление. Новые размеченные данные находятся вне бюджета НИР; иные направления — по решению заказчика.

## Формулировка для согласования

P28: задачи 1–4 закрыты отчётами по сверке заказчика; задача 5 закрыта с исключениями P28-CLOSE. Формулировка приведена в P28-CLOSE с зафиксированными исключениями. Подробности и пробелы — [чек-лист](tz-checklist.md) и [P28](p28-laboratory.md). Значение answer `.694/.304` требует подтверждения научрука, а потолок — gold-aware own-C oracle. [Полная история](current-research-ledger.md), [negative-results](negative-results.md), [передача куратору](CURATOR_HANDOFF.md).

## Final engineering-repair campaign addendum: P20, P19b, P21b

All results adaptive TRAIN FULL5, not independent/blind. No new classes authorized. Held closed; no new VAL. Frozen control span F1/token FPR .369230769/.313318452; GBM+small .366492147/.307738095. Gate >.372@≤.40 not met by these repairs.

* [P20 recovery and raw folds](p20-recovered-results.md): 39 original target shards plus one exact-policy repeated failed shard; original failure cause unknown and retry nonblind. Pooled span 8/159/205, token 191/895/7205/12545, answer 32/119/163/237, F1 .0421053/FPR .0665923. Original 49953024762; retry/aggregation 50023166657; artifact-to-git 50028888791. The original run and recovery workflow had failures; the recovery computation/aggregation succeeded, and its failed check publication was bypassed via the preserved aggregate artifact.
* [P19b diagnostic and dense-grid repeat](p19b-results.md): 536/551 valid parses, candidate class distributions reported; all five selected abstain, pooled 0/0/213, F1/FPR 0/0. Dense grid creates no new decision sets for fixed three-valued scores. Diagnostic 50029121258; FULL5 50038413165; artifact-to-git 50055659233.
* [P21b document coverage repair](p21b-results.md): 551/551 C and 551/551 T whole documents presented in separate chunks; English fit still sees 96-token prefixes. All five C abstain, pooled 0/0/213, F1/FPR 0/0. Both classes' pair maximum scores fall in coarse [0,.1) bin; this does not prove absence of any within-bin signal. FULL5 50055794768 job 154313583410; artifact-to-git 50063254974.

This closes the requested engineering repairs, not all possible research. No sanctioned VAL run is claimed. Historical mixed payload technical debt and prior blind/nonblind disclosures remain as documented in earlier reports.

## P22–P23 gate addendum

P22 and P23 were added by separate authorization after the P20/P19b/P21b consolidation. [P22 C gate](p22-gate-results.md), CI 50095230864: full-document EN chunk fit and RU C full-document inference; pooled token AUC .529564 and answer AUC .650591. Preregistered gate required both ≥.55: P22 gate-negative; no P22 T. The answer AUC is an observed exploratory signal, so it would be wrong to assert that all cross-lingual answer-level discrimination is absent. Training supervises individual chunks, whereas inference max-pools; it is not end-to-end max-pooling training.

[P23 C gate](p23-gate-results.md), CI 50106294451: frozen emitted candidates only, 68 TP/93 FP. Pooled AUC P19b .408523, P20 .500000, P11 .500316, P9 .557559, all in preregistered direction, no signal ≥.60. **Complementarity gate failed**; no P23 T and no output-veto policies evaluated. This is not evidence about other veto signals or frozen-empty candidates. No new winner >.372@FPR≤.40; no new VAL, held closed; adaptive TRAIN. Stop new classes absent new user authorization.

## P24-A: authorized T closure

The user subsequently authorized T for the already-registered P24-A policy only. [C near-miss battery](p24-c-gates-results.md) had gate A pass (8 FP in [.3,.5)); identity/shrink/identity/identity/identity were fixed on C. The C-selected policy changed one C span, leaving span F1 unchanged while removing one token FP. [FULL5 result and matrices](p24a-results.md), CI 50127498305 job 154565627221, 551/213 adaptive TRAIN: 0 T spans changed, span **72/105/141**, token **4431/4211/2965/9229**, answer **96/81/99/275**, F1/FPR **.369230769/.313318452**, exactly frozen. ΔF1/ΔFPR vs frozen 0/0; vs GBM+small +.002738623/+.005580357. Mechanical canary and [C/T filtering journal](p24a-access-journal.json) recorded. No winner >.372; this completes the specified P24-A negative, not proof about all boundary methods. P9/P16a/P17 fallback diagnostics remained N/A under no-fit; gap test applies to frozen's upstream encoder, not a final-GBM token posterior. No VAL/held opened, no further classes authorized.

## P25 addendum — adaptive TRAIN numeric winner, not external validation

After the P2–P24 closure, separately registered P25 conservative frozen-empty GBM fallback achieved span 75/112/138, F1/FPR .375/.327157738 in adaptive TRAIN FULL5 (CI 50129653542); best-F1 C variant .371084337/.375148810. [Full matrices and provenance](p25-results.md), [research configuration](p25-conservative-config.json). This satisfies the user's numeric criterion but is not blind validation, not deployment-ready, and does not reverse P24-C. VAL/held were not read; the same request's unconditional VAL prohibition conflicts with conditional VAL permission, and the five-fold vector is not a single specified VAL profile.

## P26 — one authorized reused VAL result

The C-only common threshold was .65, not P25's per-fold vector. [One-shot paired VAL](p26-val-results.md), CI 50136890721 job 154598739880: P26 span **15/34/34**, token **1014/1217/505/2228**, answer **27/22/19/82**, F1/FPR **.306122449/.353265602** (150 pairs/49 spans). Frozen .25/.299274311, GBM+small .343434343/.381712627. Paired ΔF1/ΔFPR +.056122449/+.053991292 versus frozen, −.037311894/−.028447025 versus GBM. The registered threshold does not clear .372; no VAL retry or tuning. P25 .375/.327158 remains adaptive TRAIN, not a blind claim. **VAL was historically reused/exposed**, old ≈.44 is not this run, and this is not independent blind validation; held closed. [C exact reproduction](p26-c-reproduction.json), [access journal](p26-val-access-journal.jsonl).

## Итог кампании P2–P27

[P27 полный результат](p27-results.md): seed-bag 72/105/141, **.369230769/.313318452**, идентичен frozen; три seed головы без стохастической вариативности дали одинаковые скоры. Это не проверка трёх независимо обученных энкодеров. Регуляризованный scorer 59/84/154, **.331460674/.284375**; разброс fold F1 population SD .090657 против frozen .102124 — описательное сравнение пяти фолдов, не причинное доказательство. CI 50142737613 / 50143410344, [предрегистрация](p27-variance-prereg.md), [журнал](p27-access-journal.json). Ни один P27-кандидат не превысил .372 при FPR≤.40. Новых классов без отдельной санкции нет; VAL и held не открывались в P27.

**P28:** задача 5 закрыта с исключениями P28-CLOSE; [чек-лист](tz-checklist.md). Frozen `.369` — external TRAIN outer-OOF; P25 `.375` — adaptive TRAIN outer-OOF; P26 `.306` — отдельный однократный исторически использованный VAL. Референс `.694/.304` требует подтверждения научрука.
