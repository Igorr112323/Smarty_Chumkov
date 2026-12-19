# P1-DIAGNOSIS — ZERO-FIT: tokenF1 → SpanF1, WAVE7/WAVE8

**2026-12-03. Вердикт: EVIDENCE-BLOCKED / NO NEW FIT AUTHORIZED.** Это development-диагноз, не WAVE9, эксперимент, acceptance или promotion. Причина — недостаток разрешённых A/C score/stage evidence, а не доказанная невыучиваемость признаков.

## 1. Scope, HEAD и происхождение

- Проверенный исходный local/origin HEAD: `3c5cdd1e752ba21d10cac53e3299579b04e87799`, ветка `arena/a09b0669-smarty-chumkov`. Локальный commit P1 и diffstat приведены в итоговом ответе; исходные production/evaluator/policies/планы/веса не изменены.
- Счётчики P1: **0 fits; 0 optimizer updates; 0 encoder/generator/teacher inference; 0 threshold/grid searches; 0 outer-T per-pair/per-type mining; 0 VAL/held opens; 0 raw artifact downloads; 0 dispatches; 0 workflows/transports/watchers/successors; 0 pushes**. Старый бюджет P0 закрыт.
- Использованы уже локально сохранённые source-bound публичные агрегаты и статический код. Новая аутентификация через сеть не заявляется. W7/W8 stored-publication SHA повторно проверены по существующим validation receipts; error-navigation result — по его сохранённому SHA. Read-only git diff подтвердил неизменность просмотренного W7 core относительно `749166a` и W8 runner относительно `d1d5a1c`.

| Источник | Run / source commit | SHA256 использованного публичного aggregate JSON |
|---|---|---|
| Error navigation, исторический контекст | [49180295461](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49180295461) / `f22e3d77d9f69e50590e25756297770a2fabbe89` | `6f92e68a2aa239e70ed78ebb2192d0d72c94b503776c96c3db1917ed409f66d2` |
| W7, пять fold publications + FULL5 | [49262227885](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49262227885) / `749166a9ae0a29ca1f3b2ee45af86a45306c3669` | FULL5: `c908666e06030480403891fd32ec63b5f80959b140adeaa783208297b44be0d6` |
| W8, fixed-policy gate | [49266076106](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49266076106) / `d1d5a1c303bad4e02bbd9ac28a6f8595116880ad` | `1e2fe709b660d4938cb8b9552dc9051b12e1fb63b333d25fd9e580e28cc45e15` |

Native ZIP lineage, **только ранее сохранённые metadata, payload не открыт**:
- Error aggregate: artifact `16704141221`, SHA256 `8eda20f052fe66e0bd008039d99c70d3ef9964ba9ef2dd6b732f0c8065ab49ec`.
- W7 FULL5: artifact `16737864379`, SHA256 `98ad5e4a0ba299e7253786a67dd76e43bd142dd1de131f3335dce23cee72c291`.
- W8 FULL5: artifact `16739813923`, SHA256 `b8f07aeb50da23422f946f2a16bd4ba99ad0d69be7e1f3a20da4ee2625223145`.
- Все пять W7 fold artifact ID/размеры/полные digest, SHA публичных fold reports и просмотренных исходников — в [aggregate JSON](v7-evidence/p1-span-mechanism-diagnostic.json). Это не новые файлы предсказаний.

## 2. Native oracle и единицы измерения

**Кодовый факт:** `spanver/claims.py:candidate_spans(answer)` использует только исходный ответ; gold туда не передаётся. Он объединяет legacy sentence/clause/adjacent/whole candidates и input-only clauses/numbers/names. `fresh_ranker.score_candidates` использует тот же generator. `candidate_features` требует полного равенства saved lexical coordinates этому generator; `fold_inputs` проверяет то же для frozen scores. Исторический аудит подтвердил эти bindings; P1 его не переисполнял. Это реальная native universe, не gold-snapped oracle и не новый lattice.

**Разные единицы:** опубликованные population metadata дают **551 pairs = 356 clean + 195 positive pairs; 213 gold spans**. Это исторические агрегатные cardinalities, не новое чтение T-примеров. `213−195=18` — дополнительные spans, **не число multi-span pairs**. Точное число multi-span pairs неизвестно (`null`); арифметические границы — 1…18. Числа distinct FN-pairs с representable/exact candidate также `null`.

Сохранённые legitimate own-A design / own-C audit aggregates:

| Fold | A pairs | A representable gold anchors | A exact anchors | C pairs | Сохранённый W8 gate |
|---:|---:|---:|---:|---:|---|
| 0 | 330 | 137 | 133 | 110 | .4 |
| 1 | 331 | 127 | 126 | 110 | .4 |
| 2 | 331 | 121 | 115 | 110 | .4 |
| 3 | 331 | 121 | 113 | 110 | .4 |
| 4 | 330 | 124 | 116 | 111 | `null` = disabled |

A-наборы пересекаются: immutable DAG включает каждую строку в A ровно трижды; кандидатная геометрия зависит только от input. Поэтому `ΣA pairs=1653=3×551`, `Σanchors=630`, `Σexact=603` дают **210/213 representable spans, 201 exact, 3 отсутствуют**. Это сводка universe по A, не сумма уникальных A-примеров, не A-score quality и не FN recovery. Несколько gold могут иметь один anchor: individual representability не гарантирует одновременный one-to-one recovery.

Заданный исторический frozen FN oracle **138/141 representable, 129 exact, 3 absent** не позволяет объяснить провал только границами. Его pair-unit эквивалент неизвестен; P1 не открывал T-журналы, чтобы его восстановить.

### Clean FP: независимо проверенные pair и span counts

Следующая таблица — **только уже опубликованный FULL5-контекст**, не A/C механизм выбора рычага. Distinct pairs взяты отдельно из публичного `metrics.pair_existence.fp`, а не выведены из количества FP-spans.

| Policy | Clean emitting pairs | Clean FP-spans | Spans / emitting pair |
|---|---:|---:|---:|
| Frozen TV0/e6 | 81 | 81 | 1 |
| W7 ranker | 82 | 82 | 1 |
| W7 frozen + joint gate choice | 79 | 86 | 86/79 ≈ 1.08861 |
| W8 fixed frozen + gate | 77 | 77 | 1 |

Для frozen совпадение **81 pairs и 81 spans** теперь подтверждено независимым aggregate field; само по себе «81 clean FP-spans» этого не доказывало. Histogram multiplicity W7 joint-gate не опубликован: известны 79 emitting pairs и 7 дополнительных spans, но не их распределение. A/C-specific emission rates и частота «все clean candidates высоки» по-прежнему недоступны.

## 3. A → C: stage-loss, ranks и scores

`null` ниже — **нет доступного измерения, не ноль**; «—» — соответствующего этапа в данном arm нет. Top1/3/5 — запрошенные диагностические ranks, а не реально существующий pre-score shortlist: native decoder сортирует всю universe.

| Scope | Scorer / fixed arm | Universe absence | Top-k shortlist | Score threshold | NMS/count/min-length/unit | Pair gate |
|---|---|---|---|---|---|---|
| A base-inner-OOF features | Frozen | null | — | null | null | — |
| A base-inner-OOF features | W7 ranker | null | — | null | null | — |
| A base-inner-OOF features | W7 frozen joint gate | null | — | null | null | null |
| A base-inner-OOF features | W8 fixed gate | null | — | null | null | null |
| C, original saved policy | Frozen | null | — | null | null | — |
| C, original saved policy | W7 ranker | null | — | null | null | — |
| C, original saved policy | W7 frozen joint gate | null | — | null | null | null |
| C, original saved policy | W8 fixed gate | null | — | null | null | null |

Глобальные 3 absent spans из раздела 2 не подменяют fold/scorer-specific first-loss attribution. Для W7 primary policies unit merging запрещён исходным `no_unit_merge`; точные frozen decoder settings не извлекались. Gate проверяется до candidate decoder; далее идут score/min-length, greedy NMS, count cap, при extended policy — unit postprocessing. Поэтапные потери нельзя честно получить из конечных TP/FP/FN.

Для **каждого** A/C × frozen/ranker × `unsupported_addition/number/contradiction/other` в JSON явно зарегистрированы отсутствующие: IoU≥.5/exact top1/3/5, median rank, MRR, margin к strongest same-pair nonmatching hard negative. Также `null`: clean/positive max-candidate и gate quantiles, saved-score AUROC/AUPRC, fold emission rates и candidate thresholds. Новые scores, curves или thresholds не вычислялись.

Старый публичный C audit подтверждает reconstructability всех оригинальных counts: base grid 1213, gate-expanded 12130. Но receipt «reconstructed=true» не содержит нужных конкурирующих totals, quantiles или loss-stage attribution.

**Блокер доступа:** `downloaded → fetch → extract_archive` извлекает все члены mixed native artifact; `open_registered_parent` хеширует/копирует все файлы. Same-run handoff имеет строгий CI context. Безопасный A/C-only путь этими средствами не подтверждён. P1 не вызывал эти readers, не скачивал mixed packet, не подделывал Actions env и не добавлял whitelist transport. Отдельные A/C members существуют по исходнику, но наличие имени файла не означает доступность допустимым способом.

## 4. W7 implementation postmortem: факты отдельно от причин

1. **Labels и anchors.** `design` задаёт BCE-positive любому candidate с max gold IoU≥.5, positive weight 4, затем нормирует weights внутри pair. Каждый gold независимо выбирает max-IoU anchor с original-index tie-break. Exclusive bipartite assignment нет; один candidate в принципе обслуживает несколько gold targets.
2. **Сравнения не равны взаимоисключающим labels.** Pairwise hard negatives имеют IoU<.5 ко **всем** gold. Для exact anchor localization competitor допускается BCE-positive overlap, если его best-gold owner — тот же gold. Это сочетает независимое абсолютное «повысить positive» и относительное «exact выше overlap», но не доказывает противоположные labels/циклы одинаковой пары. Авторские IoU-table fixtures показывают nonexclusive anchors и overlap ролей; эмпирическая частота не измерена.
3. **Функция потерь.** Candidate BCE + margin-.5 pairwise + .5×margin-.25 exact localization + top-8 clean penalty; top-4 comparisons/anchor. Pair-normalized веса — не pair-level normalized probability competition. Residual MLP поверх исходных lexical/DL logits даёт независимые sigmoid scores. Нет multi-span set/listwise objective с явным ∅-конкурентом.
4. **Но ∅ достижимо.** Candidate threshold отбрасывает все низкие scores; `threshold=None` возвращает `[]`. Separate gate также может вернуть `[]`. Нет архитектурного «обязательно один span», single-span softmax не предлагается. Clean BCE targets и дополнительный clean penalty уже существуют. Отсутствие joint ∅ competition не равно отсутствию abstention capability и не доказывает причину clean FP.
5. **Gate.** Target = наличие любого gold span, не наличие IoU-matched TP. Вход — mean/max/min/std 16 excluded base features + log candidate count + log answer length (66); answer-balanced BCE. Maxima **не** взяты из fitted ranker на его train-A: конкретного такого leakage здесь нет. C/T не используются для head fit; original outer exclusions/IDF exclusions проверены историческими receipts.
6. **Crossfitting и parity.** Inner-OOF относятся к encoder/lexical/IDF features. Ranker и gate учатся на всём A; второго head-level inner crossfit нет. A-head train scores нельзя назвать genuine head-OOF. На A и C используется одна candidate/gate feature function, но C base emissions получены refit-A, а A — inner fits на меньших subsets. Empirical score/calibration shift и clean-target parity outcomes не измерены. Это возможный train/serve shift, не установленная причина падения.
7. **C policy и scales.** W7 frozen+gate совместно перевыбирал candidate threshold/NMS/count/min-length и gate по C; это не mask поверх неизменной frozen policy. Joint C search — Cartesian thresholds и count masks, **не** сложение/умножение candidate probability и gate probability как общей шкалы. Per-fold score calibration не гарантирована, но несовместимость шкал по опубликованным A/C данным не установлена. Пулить scores разных folds как доказанно сопоставимые нельзя.
8. **W8.** Base policy фиксирована; prediction — либо весь baseline output, либо `[]`. Saved gates `.4/.4/.4/.4/null` подтверждены, но причина `null` на fold4 **неизвестна**: C ten-choice totals/tie diagnostics не опубликованы. Selector предпочитает C SpanF1 при budget, затем ≤.38, меньший FPR, empty base, ранний index. Это правило, не доказательство, что fold4 выиграл именно tie-break. T здесь не используется для объяснения.

**Что объяснено, а что нет:** установлен фактически исполненный independent-candidate objective и его отличие от exclusive multi-span/set decisions. Не установлено, какой stage/feature/threshold дал потерю recall. Исторически frozen `72/105/141` → ranker `57/106/156`; exact TP `50→54`, nonexact TP `22→3`, net TP `−15`. Это агрегатная арифметика, не paired transitions: нельзя объявить «восстановлено четыре старых FN» или причинно приписать −19 nonexact TP localization loss. W7 joint-gate clean FP-span рост не доказывает, что gate добавлял spans при одинаковой базе; база C-перевыбиралась.

Исторические SpanF1/actual tokenFPR: frozen `.369230769/.313318452`, W7 ranker `.303191489/.324702381`, W8 `.360313316/.307366071`; contractual PASS нет. Это не новые оценки P1.

TokenF1 считает union покрытых токенов; SpanF1 требует отдельные one-to-one IoU≥.5 matches в predicted order. Exactness/coverage/число predictions/ошибки на clean answers могут расходиться. TokenF1 и existence — только secondary: они не заменяют contractual SpanF1 и actual tokenFPR.

## 5. unsupported_addition и document coverage

16 исключённых W7 inputs: `lexical_probability`, `lexical_logit`, шесть geometry/length/position features; `DL_mean/max/min/start/end/std/above_half_fraction/mean_minus_lexical`. Отдельного document-coverage dimension в этом vector нет. Это **не** значит «модель не видит документ»: lexical GBM и encoder используют document, а meta получает их сжатые risks.

В существующих input-only `claim_evidence` есть `aligned_content_recall`, `global_content_missing`, `exact_normalized_fragment`; `lexical_v6` даёт `idf_global_recall`, `idf_aligned_recall`, clause/phrase coverage. `lexical_scores` использует эти признаки с fit-local IDF и исключёнными базами. Ничего не пересчитывалось и не добавлялось. Простая lexical coverage сама по себе не устанавливает entailment: возможны paraphrase, числа/операторы и неверная комбинация поддержанных слов.

Профили exact-gold против strongest hard negative по 16 features, coverage и saved scores в A/C недоступны (`null`). Исторические `74/141 unsupported_addition FN` — контекст, не новый типовой T-анализ и не доказательство feature bottleneck. Nonseparability не измерялась; даже её отсутствие улучшения без fit не доказывало бы невыучиваемость. Новых текстов, annotation/QC/AI-review/gold repair и «human ceiling» нет.

## 6. Count sensitivity — НЕ прогноз, результат или T tuning

| Чисто арифметическое изменение | TP/FP/FN | SpanF1 |
|---|---|---:|
| Исходно | 72/105/141 | 144/390 = .369230769 |
| Только убрать 40 clean FP-spans | 72/65/141 | 144/350 = .411428571 |
| Только вернуть 21 FN-span | 93/105/120 | 186/411 = .452554745 |
| Оба изменения | 93/65/120 | 186/371 = .501347709 |

Это не план «выбрать нужные T-ошибки», не обещание эффекта и не 40 clean pairs. Реальные изменения могут менять все counts, overlaps, matching и actual tokenFPR. Actual tokenFPR этих гипотез неизвестен; **только полный evaluator** определяет contractual PASS `SpanF1≥.50 @ actual tokenFPR≤.40` и остальные M1–M20.

## 7. Решение и передача

**Ровно один вердикт: EVIDENCE-BLOCKED / NO NEW FIT AUTHORIZED. Нового FULL5 эксперимента не предлагается и не исполняется.** Нет A/C подтверждения, позволяющего выбрать конкретный минимальный set/listwise head вместо очередного generic pairwise ranker. Блокеры: отсутствуют разрешённые saved A/C ranks/margins/stage outcomes, A-head genuine OOF provenance и C-only причина W8 fold4. Missing evidence не подтверждает и не опровергает научно structured-set/null гипотезу; это не scientific FAIL objective.

Для возможного **отдельно разрешённого read-only collector**, не реализации в P1, в JSON зафиксирован минимальный запрос:
- A/C-only source-bound members, original policies и provenance head-score OOF; без T members, больших weights и новых scorer calls. A-only records/matrix не дают права заново получить fitted-A scores или назвать их OOF.
- Pair/span/multi-span units; distinct clean emitting pairs и multiplicity histogram именно в A/C.
- IoU≥.5/exact ranks, top1/3/5, median/MRR, same-pair nonmatching margins по четырём группам; policy-fixed first-loss attribution с exclusive evaluator-consistent multi-span accounting.
- Saved clean/positive quantiles, AUROC/AUPRC, all-candidates-high rates при исходной policy; five-fold thresholds и C ten-choice saved diagnostics/tie reason, **без новой reselection**.
- Уже доступные excluded feature/coverage summaries exact-gold vs hard negative; никаких ID/coordinate/text journals в публичной выдаче.

Отдельная рекомендация по **P0B/product/contract**, без исполнения: получить CI full collection/trace diagnostics (не объявлять ModernBERT compatibility доказанной причиной без native trace); закрывать runtime lineage=null, model speed debt и настоящий five per-token-feature interface, не подменяя его lexical channels. Сохранить quality/speed/ML gates и архивы V6; без repin/skip/xfail. НТО и календарные/некодовые обязательства вести отдельно: ориентир 24.03.2027 требует проверки в АС «Фонд-М».

Успех будущего FULL5 даже `>.372 @ ≤.40` **не разрешает VAL**, successor или promotion. Legal/self terminal FAIL/null и закрытые V6/QC1300/silver/stacking не пересматриваются.

## 8. Проверка и STOP

- Добавлены только: один stdlib analysis script, один focused test, этот MD (≤250 строк), aggregate JSON (25,344 B, <64 KiB). JSON не содержит raw texts/IDs/coordinates/scores, только bounded aggregates и hashes.
- Воспроизведение: `.venv/bin/python tools/v7_span_mechanism_diagnostic.py`; затем `.venv/bin/python -m pytest -q tests/test_v7_span_mechanism_diagnostic.py` — **14 passed**. Проверки: authored IoU witnesses, count arithmetic, ограниченные public/static reads, отсутствие runtime/training/network imports, fail-closed на изменённый aggregate, `null` для missing data, byte-identical JSON. Это не новая scientific evaluation.
- P0B уточнение публикации: вердикт evidence-blocked, не научное опровержение. SHA исходного metrics workflow сохранён как исторический governance context, не как immutable mechanistic input: его разрешённый P0B repair не меняет результаты P1. Git source SHAs и SHA256 aggregate/artifact bytes — разные типы идентификаторов.
- SHA256 aggregate JSON: `e04ef68cf1752aa11b1867358d18f6514823a35bf14c491783ab3b6e1c86f144`.
- Push сознательно не выполняется: `.github/workflows/metrics.yml` имеет unfiltered `pull_request`, rebuild/read VAL и `evaluate_protocol --split val`. P0-исключение для automatic metrics на P1 не перенесено; workflows не редактировались ради обхода.
- **Полный STOP после отчёта.** Никаких новых fits, VAL, dispatch, collector, watcher, successor, merge/release/tag/Windows publication до отдельного прямого curator GO.
