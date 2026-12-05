# V6 — параллельный фронт 1→6, пока human A/B снаружи

> Редакционное уточнение нового стандарта (не изменение закрытого опыта):
> исторические VAL-selected значения этого отчёта — **selection-inflated**;
> их CI условны, не selection-corrected. Primary для новых studies — inner
> TRAIN CV → honest outer OOF → frozen final VAL. Старые runs/rules/results
> неизменны; [новая таблица и ограничения re-baseline](v6-contract40.md).

## Scope и receipts

Новый пользовательский scope: координаты → 5–10k synthesis → TRAIN OOF mining
→ lexical families → RuFacts weak .1–.3 → combined retrain / VAL selection /
freeze **без ожидания human A/B**. Это не ретроактивное завершение review.
A/B agreement и арбитраж не измерены. **Held не открывается, blind control и
product promotion не выполняются.** Завершённые MT.20/probe и V5control не
повторяются; PR50 остаётся draft.

[Prospective design](../v6-parallel-levers-plan.md),
[Phase-P plan](../../data/levers_v6_plan.json),
[Phase-S protocol](../v6-parallel-study-plan.md),
[public evidence index](v6-parallel-evidence/index.json),
[terminal study receipt](../../data/levers_v6_study_receipt.json).

**Итог измерений: отрицательный.** Sole Phase-S CI47513062018 SUCCESS означает
выполнение протокола, не quality PASS. Ни один новый tested lever не улучшил
контроль **SpanF1=.4369747899**. Обязательная combined research freeze:
**.3826086957**, Δ**−.0543660943**; цель≥.46 **не достигнута**. Product defaults
не заменены. Полная карта13 arms, включая четыре отдельные lexical families
и три веса RuFacts, приведена ниже; повтор ради лучшего результата запрещён.

> **Последующее уточнение статистической силы:** [V6-N bootstrap](v6-next-noise.md)
> даёт контроль SpanF1.436975 [95% CI.317757;.548394]. В13arms входят2controls;
> все11новых вмешательств имеют отрицательные точки, но после Holm11 значимо
> хуже0/11. Ниже сохранены исходные измерения/решение не внедрять; слова
> «отрицательный результат» означают point/no-adoption outcome, не доказанное
> ухудшение каждого метода или architectural ceiling.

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

Phase P была только подготовкой, без fit/inference. Следующий **единственный**
Phase-S run **[47513062018](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47513062018)**,
attempt1, source `6291d025bf4965187bb300bbef4372c37b6bfc1a`, job145652499374,
завершился **SUCCESS** за22m29s. Пререгистрация
[issue28/7436981632](https://github.com/Igorr112323/Smarty_Chumkov/issues/28#issuecomment-7436981632)
и committed [protocol](../v6-parallel-study-plan.md) предшествуют запуску.
Plan SHA `dff2d43a4dc534312cc4e0055c537f32009b78091f22cf8826f14dd5a3a1e1b8`
не менялся после результатов.

- **13 полных arms**: каждый lexical forest /pair gate /token head заново
  обучен и независимо точно повторён в отдельном процессе по сохранённым
  numerical matrices. Ещё3 OOF fold forests имеют independent exact repeats.
- Original-reference свежие forests **и gate** точно совпали с original
  checked-in моделями; fixed-policy F1 точно `.4369747899159664`.
  Exported/compiled stdlib vs sklearn: lexical max_abs
  **1.1102230246251565e−16**, head **0.0** во всех13 arms.
- **1036 passed /0 skipped /0 failures /0 errors** в CI authored mechanical
  regressions; все meaning tests пяти token channels пройдены. Это инженерные
  проверки, не annotation agreement и не measured human quality.
- Никакого нового held/blind control, human-probe/MT repeat, speed acceptance
  или default promotion. Все model-quality measurements выполнены только CI;
  локально разобраны уже опубликованные aggregates, без загрузки private rows.

Полные неизменённые CI JSON:
[study /all matrices /FN–FP /policies](v6-parallel-evidence/v6-front-study.json),
[TRAIN OOF ledger](v6-parallel-evidence/v6-front-mining.json),
[freeze /real-runtime parity](v6-parallel-evidence/v6-front-freeze.json),
[meaning tests](v6-parallel-evidence/feature-semantics.json).

### 4.1. Coordinate correction: label-only эффект отдельно от обучения

Одни и те же original predictions были пересчитаны на старом и corrected
VAL reference, **без повторного inference или fit**. Все raw metrics совпали
точно — и при historical fixed policy, и при original-reference free-selected
policy:26 TP /44 FP /23 FN, F1 **.4369747899**. Исправление14 доказанных source
endpoints честно выполнено, но само по себе **не дало label-only gain** на этом
VAL; это не основание отменять подтверждённую convention correction.

Свежий corrected-TRAIN refit при прежней fixed policy дал25/43/24,
F1 **.4273504274**. Разрешённый одинаковый свободный VAL selector вернул
26/44/23, **.4369747899**: итоговый coordinate-control ΔF1=**0.0**.
Нельзя приписывать восстановление operating point новым данным или human
relabeling. Ни inputs/membership/types/splits, ни evaluator/matcher не менялись.

### 4.2. Полная карта `рычаг→ΔF1`

VAL **150 пар /49 gold spans**, corrected reference. У каждой строки новая
модель и **один и тот же bounded free selector**: alpha.1, tokenFPR≤.35,
cap32/global96/passes2 с финальным per-type refinement; не exhaustive proof.
`Δ` — абсолютный SpanF1 относительно свободно выбранного coordinate control,
который численно равен историческому `.436975`. Fixed-policy F1 не скрывается.

| Arm | Span TP /FP /FN | Free-selected F1 | ΔF1 | Fixed-policy F1 | TokenFPR |
|---|---|---:|---:|---:|---:|
| original reference, original labels | 26 /44 /23 | .436975 | — | .436975 | .298403 |
| coordinate control | 26 /44 /23 | **.436975** | **.000000** | .427350 | .298403 |
| +6000 synthetic | 21 /45 /28 | .365217 | **−.071757** | .314050 | .256894 |
| +TRAIN OOF mining | 22 /44 /27 | .382609 | **−.054366** | .346457 | .343977 |
| lexical: contextual number/entity compatibility | 18 /29 /31 | .375000 | **−.061975** | .324786 | .205515 |
| lexical: fuzzy forms /abbreviations | 17 /17 /32 | .409639 | **−.027336** | .369748 | .155298 |
| lexical: phrase-level coverage | 25 /48 /24 | .409836 | **−.027139** | .369748 | .283309 |
| lexical: TRAIN-IDF overlap | 17 /31 /32 | .350515 | **−.086459** | .327869 | .242380 |
| lexical: all four | 20 /37 /29 | .377358 | **−.059616** | .341880 | .215675 |
| RuFacts weak .1 | 25 /53 /24 | .393701 | **−.043274** | .358974 | .330044 |
| RuFacts weak .2 | 25 /55 /24 | .387597 | **−.049378** | .325203 | .338752 |
| RuFacts weak .3 | 21 /40 /28 | .381818 | **−.055157** | .352000 | .300145 |
| combined: corrected +6000 +OOF, no accepted lexical/RuFacts | 22 /44 /27 | **.382609** | **−.054366** | .346457 | .308273 |

Все четыре lexical families и all-four combination не проходят заранее
заданный порог **≥+.005 absolute F1**. Accepted lexical set=**[]**; условный
accepted-union arm не нужен. У RuFacts лучший отдельный вес — **.1**, но и он
хуже control; поэтому условный combined-with-RuFacts arm **не запускался**.
Это не отдельное измерение «RuFacts в комбинации не помогает», а выполнение
prospective inclusion rule без постфактум поиска веса.

Лучший новый intervention (без controls) — phrase coverage **.4098360656**,
всё равно **−.0271387243**. Лучший observed noncombined fallback —
**coordinate control .4369747899**, tied original reference. В dispatched
protocol обязателен именно combined freeze; он не подменён более удачным
noncombined arm после просмотра результатов.

### 4.3. FN recovered /TP lost /FP added /FP removed

Сравнение с coordinate control, тот же matcher и corrected reference.
`FP added/removed` — сменившиеся FP coordinates, не только net FP count;
нельзя выдавать нулевую разницу количества FP за отсутствие новых FP.

| Arm | FN recovered | TP lost | FP added | FP removed |
|---|---:|---:|---:|---:|
| coordinate control | 0 | 0 | 0 | 0 |
| +6000 synthetic | 0 | 5 | 17 | 16 |
| +TRAIN OOF mining | 0 | 4 | 13 | 13 |
| contextual compatibility | 0 | 8 | 8 | 23 |
| fuzzy forms /abbreviations | 1 | 10 | 5 | 32 |
| phrase coverage | 0 | 1 | 14 | 10 |
| TRAIN-IDF overlap | 1 | 10 | 11 | 24 |
| all four lexical | 0 | 6 | 19 | 26 |
| RuFacts .1 | 2 | 3 | 15 | 6 |
| RuFacts .2 | 1 | 2 | 18 | 7 |
| RuFacts .3 | 0 | 5 | 12 | 16 |
| combined freeze | **1** | **5** | **21** | **21** |

Fuzzy и IDF каждый восстановили по одному `number` FN, но потеряли по10 прежних
TP. RuFacts.1 восстановил1 entity +1 unsupported-addition, потерял1 contradiction
+1 unsupported-addition +1 temporal. Combined восстановил1 unsupported-addition,
но потерял2 contradiction +1 number +1 unsupported-addition +1 temporal.
Все opaque IDs, gold indices, predicted/gold type tables и FP coordinates —
в исходном study JSON; ни source texts, ни новые gold labels здесь не публикуются.

### 4.4. Сырые четыре confusion matrices

В ячейках **TP /FP /FN /TN**; span TN не определён. Token universe — прежний
`\S+`/inclusive-endpoint matcher:1519 positive /3445 negative tokens; pair
existence46 positive /104 negative pairs. Frozen fragment universe1374,
85 positive /1289 negative; structured split может дать outside-universe
predictions, которые отдельно видны справа, а не молча исключены из span score.

| Arm | Span | Token | Pair existence | Fragment candidate | Outside fragment universe |
|---|---|---|---|---|---:|
| original reference | 26 /44 /23 /N/A | 1085 /1028 /434 /2417 | 38 /32 /8 /72 | 26 /44 /59 /1245 | 0 |
| coordinate control | 26 /44 /23 /N/A | 1085 /1028 /434 /2417 | 38 /32 /8 /72 | 26 /44 /59 /1245 | 0 |
| +6000 synthetic | 21 /45 /28 /N/A | 894 /885 /625 /2560 | 33 /32 /13 /72 | 21 /45 /64 /1244 | 0 |
| +TRAIN OOF | 22 /44 /27 /N/A | 1067 /1185 /452 /2260 | 37 /29 /9 /75 | 22 /43 /63 /1246 | 1 |
| contextual compatibility | 18 /29 /31 /N/A | 888 /708 /631 /2737 | 28 /19 /18 /85 | 18 /29 /67 /1260 | 0 |
| fuzzy forms | 17 /17 /32 /N/A | 814 /535 /705 /2910 | 21 /13 /25 /91 | 17 /17 /68 /1272 | 0 |
| phrase coverage | 25 /48 /24 /N/A | 1053 /976 /466 /2469 | 38 /34 /8 /70 | 25 /47 /60 /1242 | 1 |
| TRAIN-IDF | 17 /31 /32 /N/A | 914 /835 /605 /2610 | 27 /20 /19 /84 | 17 /31 /68 /1258 | 0 |
| all four lexical | 20 /37 /29 /N/A | 1009 /743 /510 /2702 | 35 /21 /11 /83 | 20 /37 /65 /1252 | 0 |
| RuFacts .1 | 25 /53 /24 /N/A | 1164 /1137 /355 /2308 | 39 /38 /7 /66 | 25 /52 /60 /1237 | 1 |
| RuFacts .2 | 25 /55 /24 /N/A | 1143 /1167 /376 /2278 | 39 /40 /7 /64 | 25 /53 /60 /1236 | 2 |
| RuFacts .3 | 21 /40 /28 /N/A | 984 /1034 /535 /2411 | 30 /30 /16 /74 | 21 /40 /64 /1249 | 0 |
| combined freeze | 22 /44 /27 /N/A | 977 /1062 /542 /2383 | 35 /30 /11 /74 | 22 /43 /63 /1246 | 1 |

### 4.5. Что именно обучалось /OOF /weak scope

Original lexical TRAIN:2584 parent +**6973** synthetic microclaim pairs,
сгенерированные из прежних1400 document units, итого9557. Original head:
2584 +2001 pairs из прежних400 units, **79 989 genuine cached candidate rows**.
Все arms заново fit90% lexical scorer/gate и10% token-head component при alpha.1;
не ограничивались изменением только10% head. Пять per-token channels неизменны:
doc_attention_share, attention_entropy, cos_proximity, doc_overlap, uncertainty.
Новые32 lexical features не выдаются за новые transformer channels.

- **6000 synthesis действительно обучали lexical/gate**, не только прошли QC:
  добавлены221 300 candidate rows /12 645 positive, effective candidate weight
  14 937.816313871635. Source factor.35 и pair factor.1 — не фиксированная доля
  overall effective weights. Никакие fictitious five-channel vectors для них
  не созданы; head freshly refit на исходном genuine cache с corrected targets
  и refreshed lexical-score channel.
- **TRAIN OOF:**1775 known document/donor components, largest209; folds
  **862 /861 /861**. Все2584 parent pairs предсказаны ровно один раз моделью,
  не обученной на их known component. Каждая fold augmentation/vocabulary
  построена только на fit-fold TRAIN; all-TRAIN risk/head/IDF не использовались.
  При fixed candidate cut.5: **1524 FP-like negatives +190 missed-gold positives**,
  всего1714 existing candidates, weights×2;179 pairs с missed gold,
  unrepresentable gold0. Это candidate-level FP-like, не decoded product FP.
  Ни boundary gold, ни новый пример из VAL не добывался. Ограничение exact/
  normalized/known-donor grouping не устраняет неизвестную historical fragment
  lineage или семантические парафразы.
- **RuFacts1000 pairs** дали9560 additional lexical candidates:700 positive,
  7343 explicit negatives, **1517 unknown/weight0**. Tiny units — anchors, не
  boundary IoU gold. Effective source weights.1/.2/.3:
  **298.7979802375732 /597.5959604751464 /896.3939407127272**;
  head cache остаётся прежним, label0/label1 явно разделены. Organizer rights
  restrictions и unknown fact strings не исчезли после numerical experiment.

## 5. Combined freeze, real runtime parity и сохранение evidence

Заморожен **`combined_without_RuFacts`**: исправленные координаты +все6000
synthetic +TRAIN OOF reweighting; accepted lexical set пуст и RuFacts weight0
по заранее заданным правилам. Candidate SHA
`af2a07ddc428a9a327b35b3f6b3c209c0a6168f37e96235269793bb75bf3881f`;
models SHA `f43623697c369b5f56bc7dc21a60e1e1c0fcbd5d4c8a33311f243165ba4699f6`,
IDF SHA `d9fcf1425f77d2687a25377470a4aef817fd9e467ebd9b5e1e3e7347458a3b81`.
Manifest закрепляет все source/encoder/data/policy SHA.

**После freeze** выполнен полный VAL150 через настоящий offline encoder и
пять реальных token channels: coordinates/types/risks и все raw matrices
**точно совпали** с cached route. Tuning после freeze **не было**. Это
implementation parity, **не независимый/blind/held quality control** и не
speed measurement. Замороженный неудачный candidate сохранён для аудита,
**не рекомендован к promotion**. Контроль остаётся fallback; product default
head/ranker/evaluator не изменены.

Artifact **15930378851**, `v6-front-contribution-study`, **266 142 748 bytes**,
GitHub-advertised digest
`sha256:53ed6b893b454f81710847564aeb01c7d0a566525202d0b20fed8bc2f9d4a82c`,
expires2027-03-05. В нём numerical raw matrices, row IDs, weights, every fit,
independent repeats, search curves, predictions и frozen runtime manifest.
Для closure private artifact не скачивался; проверена его REST metadata, а
четыре public reports восстановлены с size/SHA validation и сохранены в Git.
Их exact hashes — в [evidence index](v6-parallel-evidence/index.json).
[Terminal receipt](../../data/levers_v6_study_receipt.json) закрывает эту study;
no-repeat guard отказывает до corpus/model access. Исходные планы, approvals,
старые measured pins и historical receipts не переписаны. Closure-only suite
локально: **1003 passed /19 skipped**, включая9 новых archive-integrity tests;
это authored/public-receipt проверки без corpus/model inference, не новые
product-quality/performance measurements.

## 6. Честный вывод и следующий путь к .50

**Проверенные реализации этих рычагов не помогли.** Даже после разрешённого
свободного VAL operating point synthesis даёт−7.1757 pp, OOF−5.4366 pp,
лучшая новая lexical family−2.7139 pp, лучший RuFacts вес−4.3274 pp,
combined−5.4366 pp относительно `.436975`. Нельзя рекламировать добавленные
6000 строк, найденные hard cases или снижение TokenFPR как улучшение SpanF1.
Minimum numerical map выполнен; **quality goal≥.46 не выполнен**.

Это результаты конкретного generator/weights/OOF recipe/features/unchanged
encoder и bounded selector на многократно использованном маленьком VAL,
а не доказательство универсального architectural ceiling или «.50 невозможно».
Переиспользование этого VAL делает maxima оптимистичными; повтор этой study,
новые fractions или постфактум пороговые попытки здесь не выполняются.

Рациональный следующий отдельный план для движения к .50:

1. Независимый человеческий review **67 raw gold +1 safe mFAVA unresolved
   strings** и semantic boundary/type disagreements по зафиксированному guide,
   с независимыми A/B и арбитражем; before/after/reason/SHA ledger. Не менять
   gold под predictions и не имитировать недоступный historical blind guide.
2. Расширить качественный, rights-cleared original-human TRAIN нужными доменами
   и стилями границ, сохраняя исходные substrings/offsets/provenance; приоритет
   reviewed gold >original-human mFAVA >silver >synthetic. Exposed tiny mFAVA
   probe не становится independent evaluation от нового названия.
3. Для нового исследования заранее закрепить объём/learning-curve arms,
   document/donor-isolation и independent evaluation design. Сравнить новую
   разметку/расширение со свежим control отдельными CI contributions; не
   превращать предложения в уже измеренный путь к .50 или обещанный прирост.
4. Held не открывать без нового явного разрешения и заранее frozen candidate;
   прежний V5control не повторять/не переносить. Отдельно остаётся genuine
   runtime speed repair; нынешний quality-negative freeze его не сертифицирует.

Held частично mFAVA-human-derived — provenance/value fact, не новая held metric.
Probe1 TP /5 FN, F1≈.286 — tiny exposure-qualified **directional recall signal**,
не independent generalization/A/B. RAGTruth24 649 keys /7373 fuzzy transfers
механически восстановлены, но human semantic translation review открыт.
Human A/B agreement по-прежнему **null**, PR50 **draft**, main не merge.
