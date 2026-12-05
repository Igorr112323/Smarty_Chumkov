# V6 — параллельный фронт 1→6, пока human A/B снаружи

## Scope и receipts

Новый пользовательский scope: координаты → 5–10k synthesis → TRAIN OOF mining
→ lexical families → RuFacts weak .1–.3 → combined retrain / VAL selection /
freeze **без ожидания human A/B**. Это не ретроактивное завершение review.
A/B agreement и арбитраж не измерены. **Held не открывается, blind control и
product promotion не выполняются.** Завершённые MT.20/probe и V5control не
повторяются; PR50 остаётся draft.

[Prospective design](../v6-parallel-levers-plan.md),
[Phase-P plan](../../data/levers_v6_plan.json),
[public evidence index](v6-parallel-evidence/index.json).

## 1. Координаты: сначала CI audit, затем подготовка, без fit/inference

Sole Phase-P run **[47511311367](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47511311367)**,
attempt1, source `8d33ca1ebbfeb411f9297d79db09de9cdd7191a6`, SUCCESS;
job145646980389, artifact **15928673606** `v6-front-preparation`.
Пререгистрация: [issue28/7436726473](https://github.com/Igorr112323/Smarty_Chumkov/issues/28#issuecomment-7436726473).
Raw annotations проверены **до C1U**, который иначе переписывает `span.text`.
[Полный audit](v6-parallel-evidence/v6-front-coordinates.json),
[before/after/reason/SHA log](v6-parallel-evidence/v6-front-correction-log.json).

| Dataset / стадия | Фактические slices по supplied text | Где применён `−1` | Подтверждён off-by-one? |
|---|---|---|---|
| raw `gold_v3`, все699 разрешённых TRAIN+VAL | **208 I /14 E-only /67 neither**, 289 spans | В C1U нет `−1`; raw payload смешанный/stale. Только для14 exact E-only однократно `end−1` до rebuild | **Да,14**; остальные67 не исправлялись догадкой |
| raw safe `mfava_train_v3`, 2 пары | 4 I /0 E /1 neither | Нет нового decrement; legacy C1 source fields отсутствуют | Не доказан;1 mismatch остаётся открытым |
| safe `mfava_train_extra` и `mfava_train_v2`, по2 пары | По5 I /0 E | Legacy `start+len−1` создаёт last-character index, не повторная конверсия | Нет в безопасном срезе; protected rows не проверялись |
| safe raw v19, 1638 пар | **1332 I /0 E** | Inclusive при создании вставки; C1U не декрементирует | Нет в разрешённом срезе |
| **CURRENT regenerated v26 до C1U**, 395 пар | **395 I /0 E**; независимый donor-clause text | `start+len(clause)−1` создаёт I **один раз**; archived end не читается | **Нет двойного `−1`** |
| Тот же CURRENT v26 после C1U | 395 I | C1U переписывает text/union, не `end−1` | Нет нового endpoint shift; один post-repair equality сам по себе не independent QC |
| **ARCHIVED v26, НЕ TRAIN** | **512 E-only /0 I** | Bytes остаются E; не конвертируются и не admitted | Да относительно старой неверной I-декларации; это не lineage текущих395 |
| Original head microclaims, 400 units→2001 pairs | **1601 I /0 E** | `len(answer)−1` при создании нового span | Нет; regenerated pairs/augmentation SHA не изменились |
| Approved parent до correction | TRAIN1940 I, VAL49 I | C1U уже создал `span.text` из offsets | Это **не независимое** подтверждение исходных annotations |
| Proposal после uniform correction/rebuild | TRAIN1940 I, VAL49 I | Только14 доказанных raw E→I до общих C1U/P1 | Membership/order/text/type/split сохранены |
| Protected `gold.jsonl` /`gold1200*.jsonl` | **Не проверялись**, metadata-only | Не утверждается | Unknown, не «все inclusive»; held не открывался |

`I` — Unicode code points, оба конца включены; `E` — `[start,end)`.
Source-supplied text независим от **нынешней** C1U-перезаписи, но отсутствуют
`original_text/start/end` pre-C1 fields: это не доказательство сохранности
исходных human semantic boundaries. Текущий converter-код и старый payload
нельзя считать одной и той же исторической execution identity.

14 source endpoint corrections привели к изменению **7 TRAIN +5 VAL пар**;
две source correction были поглощены прежним union. Ни строки, ни спаны не
удалялись ради метрик. Исходный approved parent и его SHA не перезаписаны.
Для нового исследования используется отдельный CI-pinned sidecar:
- TRAIN2584/1940, SHA `46edbdea2748296f37c3d72ea3a4b1cf0de1a80c65dc634164c7181621a9a7fb`;
- VAL150/49, SHA `1385f00a8cdc7f7a9b0a62936a2e9c51583c881971dfc817e13fc58c41140845`.

Пересчёт метрик старых предсказаний на corrected reference и эффект нового
обучения должны быть разделены. **67+1 unresolved strings остаются review
задачей**, не молча «исправленным human gold».

## 2. Подготовленный V6.2 synthetic TRAIN

**6000 пар /6500 spans**, явно programmatically authored synthetic, не human
gold; external corpus texts/VAL/model predictions не входят в generator.
Четыре домена по1500 пар: legal, corporate, educational, science/technology.
Пять стилей по1200: paragraph, bullets, numbered, briefing, question/answer.
По1500 clean /easy-single /near-boundary-single /multi-error (2–3 ошибки).
По1300 error spans для number /entity /contradiction /condition omission /
unsupported fabrication. Omission — потеря существенного условия в
сформулированном утверждении, а не воображаемый offset отсутствующего текста.
Это шаблонные controlled fact worlds, **не доказанная реальная domain coverage**.
Новый SHA `a9876bfa237094591296524753600aa91ff7bb5bb8c140f6b6a4056b11f1ff5b`.

## 3. Подготовленный RuFacts weak TRAIN

**1000 пар**, 500 label1 +500 label0;500 selected claim units. Координаты fact
units E→I проверены по независимому `span` text. Boundary spans всегда пусты
как обозначение **отсутствия boundary gold**, не clean label. Explicit label0
может давать negative candidates; label1 — только содержащие anchor clauses /
whole-answer classification. Остальные кандидаты unknown, не negative.
2096 raw records отвергнуты strict adapter/duplicates/protected filtering;
это не 2096 human annotation errors. Права организаторов ограничены, первичная
unrestricted license не установлена. Source rows/texts не публикуются в issue.
SHA `dbfe5120d294b3d13bfd8c5efa5c173150b21c8a13925de948b165ca58912a7c`.

Всё TRAIN-only: upstream RuFacts val не становится нашим VAL. У всех новых
TRAIN outputs **0 запрещённых VAL/historical-held overlaps**, включая
normalized/component/ID/donor fingerprints. Known regressions: **102 held-v1
IDs**, **21 historical-union v19 docs** воспроизведены; exact current-held3
по-прежнему unknown. Fingerprints не ловят семантические парафразы.

## 4. Численные contribution experiments

На момент Phase-P receipt **новых model metrics нет**: подготовка не обучает
и не запускает модель. Отдельный prospective Phase-S plan/CI добавит raw
matrices, OOF ledger, четыре lexical family experiments, RuFacts .1/.2/.3,
combined fresh refit и freeze. Цель VAL SpanF1≥.46, минимум — честная карта
`рычаг→ΔF1`, FN recovered /FP added. Нельзя выдавать подготовленные6000 строк
за уже измеренное улучшение или отсутствие улучшения — за universal ceiling.
