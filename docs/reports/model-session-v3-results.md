# PR50: multi-error v4 и реальная замена encoder — итог CI

**Приёмка сессии неполная.** После freeze оба backend проходят semantic **32/32**; полный model delivery также прошёл. Настоящая большая база измерена и **не продвинута**. Однако val SpanF1 ≥ 0.47, новые dev 20/20 и model warm1k/cold50k **не достигнуты**. PR50 остаётся draft.

Проверенный runtime freeze: **`03fa9ec3170b51cd9d61a0b6c0fc839476e4f289`**. После повторного слепого контроля меняются только документация/комментарии, не head, config, runtime или пакет. Все числа качества и скорости ниже получены в CI. [Машиночитаемые агрегированные квитанции](model-session-v3-ci.json) сохраняют полную точность, raw matrices, все warm samples, source SHA и SHA полученных отчётов; blind case details в них отсутствуют.

## 1. Статус требований

| Требование | Итог | CI |
|---|---|---|
| Semantic: clean 8/8 + complete error cases 24/24 | **PASS: 32/32 в обоих backend** | lexical [47360192615](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47360192615), model [47360184877](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47360184877) |
| Новые 20 multi-error dev / 42 gold spans | Ensemble **18/20**, 40 TP / 0 FP / 2 FN; lexical **17/20**, 39 TP / 0 FP / 3 FN. Не полное закрытие класса | val/dev-only [47358080974](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47358080974) |
| Старые 28 dev | **28/28** в обоих backend | [47360192615](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47360192615), [47360184877](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47360184877) |
| Val SpanF1 ≥ 0.47 | **FAIL: 0.436974790 ensemble / 0.440677966 lexical** | actual runtime [47360184877](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47360184877) |
| Val token FPR ≤ 0.35 | PASS: 0.298403483 ensemble / 0.285050798 lexical | actual runtime [47360184877](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47360184877) |
| Реальная большая база, независимые fit и сравнение | Исследование выполнено; **измеренный отрицательный результат, без интеграции** | [47352197219](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47352197219) |
| Model warm1k ≤ 0.03 s; исходный gate ≤ 0.025 s | **FAIL: 0.056003322 s** | [47360198535](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47360198535) |
| Model cold50k ≤ 1 s | **FAIL: 1.967544986 s** | [47360198535](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47360198535) |
| Warm50k / все три 2M-сценария | PASS обоих наборов gates в обоих backend | [47360198535](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47360198535) |
| Полный regression suite и offline delivery | **654 passed, 0 failed/errors/skipped; offline CLI PASS** | [47360184877](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47360184877) |

Зелёный delivery означает regression floor, совместимость и исполнение. В его отчёте остаются `session_targets.span_f1_ge_047=false` и `multierror_dev20=false`: `all_pass=true` не означает полной quality/speed приёмки. Исходный M1 ≥ 0.55 также не объявляется выполненным. Диспетчерские jobs для других компонентов помечены `skipped` по выбору `component=model-verify`; **0 skipped относится именно к 654 unit regressions**, не ко всем jobs workflow.

## 2. Диагноз опубликован до правки декодера

Авторизованный trace двух известных промахов: [CI 47349577286](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47349577286), source `d2a564a`. Содержательный [#28/7413826549](https://github.com/Igorr112323/Smarty_Chumkov/issues/28#issuecomment-7413826549) опубликован **до v4 runtime edits**.

| Известный случай | Generation → score/type-cut | Точное место потери | Frozen IoU matcher |
|---|---|---|---|
| 10 | Exact entity `[0,32]`, risk 0.8381861741 ≥ cut 0.6472188867; precision/unit/evidence проходят. Number `[34,75]` — primary с risk 0.9539406670 | Скалярный extra strength 1 поднимает secondary cut до 1.0; независимая entity отбрасывается | Выбранный number имеет IoU 0/1 с двумя gold; evaluator не теряет существующий prediction |
| 27 | Exact units `[26,49]`: 0.8388814042 ≥ 0.3157979947; `[51,78]`: 0.9250098058 ≥ 0.2852976918. Precision/unit/evidence проходят | Универсальная alignment ≥ 0.5 отбрасывает оба novel units с alignment 0. Сохраняется compound `[26,78]` с risk 0.9773526372 | IoU 0.4528301887 / 0.5283018868 правильно сопоставляет только второй gold |

Это decoder gates/localization, а не отсутствие raw candidates и не основание смягчать IoU. Одного `max_spans=0` недостаточно.

## 3. Исправление класса, declared dev и freeze

- **20 новых multi-error пар / 42 inclusive gold spans** зафиксированы в `0ca523c` до отбора (`tests/fixtures/multierror_dev_v3.json`). Разнообразие: number/entity/addition/contradiction/scope, semicolon, три ошибки и поддержанный контекст. Gold задан при конструировании, не из predictions. Это positive dev; прежние 28 dev, включая clean-контроли, сохранены отдельно.
- V4 допускает исходные независимые units по alignment **или** достаточной novelty/excess-risk, различает full-sentence/clause scope и extra strength по типу. Нет acceptance-ID/text exceptions, искусственных gold spans, нового matcher или cardinality limit.
- Selection читает только approved val + 48 declared dev, сохраняя token FPR ≤ 0.35, прежний val F1 floor и old dev 28/28. Координатные и совместные сетки ограничены; глобальный optimum не заявляется. Последняя сетка strength строится из наблюдаемых **val** atomic-risk-excess границ и midpoints, а не из acceptance.
- Последний residual trace и этот lock опубликованы [#28/7414918836](https://github.com/Igorr112323/Smarty_Chumkov/issues/28#issuecomment-7414918836) до последней правки сетки. Финальный val/dev-only [CI 47358080974](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47358080974), source `1cec86a`: ensemble **18/20, 40 TP / 0 FP / 2 FN**, old 28/28; lexical **17/20, 39 TP / 0 FP / 3 FN**.
- У ensemble оба оставшихся FN ниже обычных type cuts: number risk ≈ 0.1047869198 < 0.3157979947 и entity ≈ 0.2957561893 < 0.61. Raw candidates есть; на этом declared dev **0 eligible decoder misses**. У lexical остаётся ещё 1 selection loss. Это разделение причин, **не всеобщее закрытие multi-error класса**: `class_closed_on_dev=false` у обоих.
- История и промежуточные ограничения сохранены в [declaration](../model-session-v3.md). Selection не импортирует/читает acceptance32 или диагностический trace двух известных acceptance IDs. После renewed control нового отбора нет.

**Точные CI bytes заморожены в `03fa9ec` до renewed blind control:**

| Компонент | SHA-256 / состояние |
|---|---|
| Head | `8a57d1a10d3ffc7449f7a96cd8864f099d0494d099e45825cfb46afc7c5b99fe` |
| Lexical decoder config | `f5389afb3728a3074f59b12ce45054d0772ecb880abf0c405b0ce90ecf8fee24` |
| Original learned model | `235c3730fd8814dc5cdc1f97a2068a16dc7a6b918d512c864260ef3aea00f62e` — **не изменён** |
| Encoder/tokenizer bundle | `0c9bc782f0395f436c3de02adf16e91db3d2ae4240831b1bcf59af3f62862cf0` — **не изменён** |

Alpha 0.1 сохранена: это **90/10 lexical+model ensemble**, а не скрытая lexical-only подстановка. Span-confidence — точные согласованные CI calibration bytes, не ручные параметры. `data/decoder_selection_evidence.json` и `data/model_head_evidence.json` содержат источник, hashes, raw matrices, residual traces и сохранённую lineage оригинальных независимых head fits из CI 47242973864. Новый локальный fit не выполнялся.

## 4. Реальный runtime: val и post-freeze control

Val: **150 pairs / 49 gold spans / 3445 negative metric tokens**, прежние evaluator и знаменатели. Источники: model delivery [47360184877](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47360184877), lexical semantic [47360192615](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47360192615).

| Backend | Val span TP/FP/FN/TN | SpanF1 | Val token TP/FP/FN/TN | Token FPR | Strict semantic |
|---|---|---:|---|---:|---|
| Lexical v4 | 26/43/23/null | 0.440677966 | 1085/982/434/2463 | 0.285050798 | 32/32 = clean 8/8 + errors 24/24 |
| 90/10 ensemble v4 | 26/44/23/null | 0.436974790 | 1085/1028/434/2417 | 0.298403483 | 32/32 = clean 8/8 + errors 24/24 |

F1 не вырос против frozen v3; **token FP выросли**: lexical 924 → 982, ensemble 968 → 1028. Это semantic/class improvement, не общий val-quality gain. FPR остаётся ≤ 0.35, но цель F1 ≥ 0.47 не решена. Span TN/FPR — `null`, не вымышленные отрицательные spans.

| Ensemble control | Span TP/FP/FN/TN | Token TP/FP/FN/TN | Pair-existence TP/FP/FN/TN | Complete cases |
|---|---|---|---|---|
| Post-freeze blind32 | 26/0/0/null | 122/0/0/67 | 24/0/0/8 | **32/32** |
| Old declared dev28 | 14/0/0/null | 62/0/0/69 | 14/0/0/14 | 28/28 |
| New declared multi-error20 | 40/0/2/null | 172/7/4/15 | 20/0/0/0 | **18/20** |

24/24 — **полные error cases со всеми gold spans и без unmatched FP**, а не просто наличие флага. В blind32 — 26 gold spans: TP26 нельзя смешивать с 24 error cases. Повторный контроль рассмотрен только по агрегатам; model-eval report не содержит `cases`. У lexical semantic receipt доступны агрегированные case counters; отдельная raw matrix в нём не публикуется и здесь не выдумывается. Политика после контроля не менялась.

### Val FN23 и FP44: преимущественно ranking, не generation

Следующие таблицы — ensemble final selection [47358080974](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47358080974), а не held.

| Gold type | Matched | Below type cut | Joint selection | Filtered | No raw candidate |
|---|---:|---:|---:|---:|---:|
| number | 8 | 0 | 1 | 0 | 0 |
| entity | 3 | 2 | 0 | 0 | 0 |
| contradiction | 3 | 5 | 1 | 0 | 0 |
| unsupported_addition | 10 | 8 | 2 | 1 | 0 |
| scope | 0 | 1 | 0 | 0 | 0 |
| temporal | 1 | 2 | 0 | 0 | 0 |
| omission | 1 | 0 | 0 | 0 | 0 |
| **Total** | **26** | **18** | **4** | **1** | **0** |

| FP candidate type | Total | On clean | On error | No gold overlap | Localization |
|---|---:|---:|---:|---:|---:|
| unsupported_addition | 32 | 21 | 11 | 25 | 7 |
| number | 11 | 10 | 1 | 10 | 1 |
| entity | 1 | 1 | 0 | 1 | 0 |
| **Total** | **44** | **32** | **12** | **36** | **8** |

Все 49 val gold и 42 new-dev gold имеют raw candidates при frozen IoU ≥ 0.5. В этой кампании не найдено отсутствующего generation-класса, поэтому генератор не расширялся без основания. Per-type operating points переотобраны, но **44 FP / 23 FN ансамбля не уменьшены**; дальнейшая val-quality работа остаётся открытой.

### RAGTruth_ru: аудит не равен разрешению на training

CI source audit, в том числе [47358080974](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47358080974): **6000 translated pairs / 7830 transferred spans + 1500 negative pairs**, invalid coordinates 0, opaque protected/val overlap 0. Это **не 12k вручную проверенных русских spans**.

`source_in_approved_registry=false`, `manually_verified_russian_labels=false`, `training_extension_promoted=false`. Нулевой overlap не равен approval: registry `data-v4.1.0` не расширялся, held-тексты не читались. Новая train-only версия требует отдельного подтверждённого approval/provenance. Ни большая база, ни активная head не обучались на неутверждённом RAGTruth.

## 5. Приоритетная реальная замена encoder: выполненный отрицательный эксперимент

Полная сравнительная таблица SpanF1 / token FPR / semantic / speed, все 9 head/blend cells, 6 cold/warm-сценариев и паспорт — в [encoder-swap-v3.md](encoder-swap-v3.md). Источник: [CI 47352197219](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47352197219), source `be374e4`; результат опубликован [#24/7414757892](https://github.com/Igorr112323/Smarty_Chumkov/issues/24#issuecomment-7414757892).

- `DeepPavlov/rubert-base-cased`, **177,853,440 parameters**, immutable revision `4036cab694767a299f2b9e6492909664d9414229`. Dynamic int8 Linear/fbgemm с float embeddings. Weights **454,977,407 bytes**, полный bundle **460,203,349 ≤ 530,000,000 bytes**. Safe primitive-int8 offline reload прошёл; source/file hashes и экспериментальный паспорт сохранены. Upstream license metadata — **null/unresolved**; принятая лицензированная поставка не заявляется.
- Те же approved 2584 train + 400 существующих train-derived units / 150 val, те же пять честных per-token channels, retrieval и все окна. Три свежих HGB head grids × alpha 0.1/0.25/0.5; выбранная 140-tree/15-leaf head независимо fit в отдельном процессе даёт **точно те же веса**. Export/sklearn parity ≤ 1e-10; все 150 val feature streams exact; actual runtime matches.
- Новая база: F1 **0.433333333** против delivered **0.436974790**, token FPR **0.280986938**. Gain **−0.003641457** к delivered и **0** к старому encoder с matched decoder; требование ≥ +0.02 **не выполнено**. Semantic 32/32 достигается и старым encoder + matched v4: это не эффект размера базы. Matched-control search сам ниже delivered val floor, не production non-regression pass.
- Replacement warm50k **1.031826726 s** не проходит оба gate (0.8/1 s); 1k/cold50k также FAIL. Все 2M проходят, но медленнее старого encoder. **Большая база не интегрирована.** Это реальная замена feature-layer encoder с новой task head, не ещё один tiny2 adapter и не task fine-tuning 177M base tensors.

Экспериментальный bundle/head/passport остаётся в CI, не заменяет активную поставку. Его mechanical `all_pass=true` не подменяет решение **`promotable=false`**.

## 6. Скорость: финальный frozen-head CI, все сценарии

Источник: [47360198535](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47360198535) на `03fa9ec`. **Model job и workflow — FAILURE.** Методика по запросу пользователя опубликована в [protocol.md §9](../protocol.md#9-методика-времени-обработки-cold-и-warm-публикация-существующей-методики); benchmark workloads, evaluator и gates не менялись.

| Backend / scenario | Cold, s | Worst warm, s | Frozen warm gate | Session warm gate |
|---|---:|---:|---|---|
| lexical / answer-1000 | 0.035287686 | 0.010032916 | PASS | PASS |
| lexical / answer-10000 | 0.076419495 | 0.064375406 | diagnostic | diagnostic |
| lexical / answer-50000 | 0.045711566 | 0.033760726 | PASS | PASS |
| lexical / answer-2000000 | 1.327385672 | 1.419130037 | PASS | PASS |
| lexical / document-2000000-short-answer | 1.364860779 | 1.305085354 | PASS | PASS |
| lexical / document-2000000-answer-2000000 | 2.655396073 | 2.472967009 | PASS | PASS |
| model / answer-1000 | 1.916223239 | 0.056003322 | **FAIL** | **FAIL** |
| model / answer-10000 | 1.974163290 | 0.246605247 | diagnostic | diagnostic |
| model / answer-50000 | 1.967544986 | 0.337149817 | PASS | PASS |
| model / answer-2000000 | 9.441028760 | 7.322340556 | PASS | PASS |
| model / document-2000000-short-answer | 5.223812308 | 3.471862907 | PASS | PASS |
| model / document-2000000-answer-2000000 | 12.579737062 | 10.857302595 | PASS | PASS |

- Frozen warm gates: **0.025 / 0.8 / 45 s**; дополнительные session gates: **0.03 / 1 / 60 s**. 10k — diagnostic. Worst of 5 warm при < 2M, 1 warm при 2M; отдельный fresh worker для каждого backend/scenario, не median/best sample. Model warm1k **0.056003322 > 0.03 и 0.025**.
- Model cold50k **1.967544986 > 1 s**; lexical cold50k **0.045711566 s**. Lexical job не устанавливает torch/модельные веса и не включает их загрузку.
- Cold timer включает первый `predict`: ленивые model imports, SHA/load, tokenizer, encoder и всю обработку. Исключает предварительный module import, создание fixtures и старт интерпретатора. ОС page cache не гарантированно пуст. Полный process wall включает cold + все warm и не равен latency одной request. Warm — сервис с уже загруженными неизменяемыми ресурсами. Перенос инициализации за timer не выдаётся за решение cold.
- Точные оптимизации: Unicode non-Cf fast path с полным fallback, bounded per-request word normalization, exact-vector tree-risk reuse, explicit-mask **instance-local** HF warning guard и `inference_mode`. Нет межзапросного user-text/result cache; сохранены tokens/windows/retrieval/пять каналов и SHA/stat/membership/symlink invalidation.
- Отдельный CI cProfile из 47356358689 — **атрибуция с overhead, не gate timing**: лишний padding-warning import Dynamo устранён, но torch/HF import + load доминируют в cold; eager forward и lexical/precision обработка остаются в warm1k. Нужна дальнейшая работа над inference backend/loading/hot path. Это объяснение ограничения, **не отмена FAIL и не доказательство невозможности**.

Предыдущие провалы не заменяются удачным rerun:

| Source / CI | Model worst warm1k, s | Model cold50k, s |
|---|---:|---:|
| `9033527` / [47255498718](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47255498718) | 0.042210481 | 1.458654306 |
| `b0b8fc3` / [47354914246](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47354914246) | 0.041807337 | 1.621436825 |
| `e1df4cf` / [47356365035](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47356365035) | 0.046785952 | 1.525589836 |
| `03fa9ec`, final / [47360198535](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47360198535) | **0.056003322** | **1.967544986** |

Финальный результат численно хуже старых на 1k/cold; относительный model speedup/non-regression **не заявляется**. Разные runners не дают контролируемого причинного сравнения, но абсолютные gates остаются невыполненными. Повторяющийся benchmark text не доказывает bound для произвольного уникального 2M ввода.

## 7. Regression, безопасная загрузка, offline delivery и M8

Финальный [delivery 47360184877](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47360184877) на `03fa9ec`: **654 passed, 0 failed/errors/skipped**, meaning tests **4/4**, explicit empty-answer interception PASS. Исторические 627 и encoder-study 638 относятся к другим snapshots, не подменяют 654. Локальные 611 passed / 20 skipped / 32 deselected перед freeze — только mechanical regressions, не продуктовые измерения.

- Exact original/reference против optimized, **раздельные model instances**: все 150 val + 4 synthetic, **154 pairs / 8900 token rows / 3525 candidates**. Все pinned source/AST checks PASS. Обе canonical streams в **этом delivery run** имеют SHA `6f601cc852a7b7297e99d52d19fc77ab9b46641cdeecaa1a34b975f02f45e8d0`. Это не подмена другим run: pre-freeze selection proof имел SHA `ab06fb4c…`; межпрогонное равенство этих разных receipts не заявляется.
- HF warning shortcut действует только на данном eval-instance при явно переданной `attention_mask`; без mask сохраняется исходная диагностика. Global Torch/Transformers не monkeypatch. Primitive-int8 format прошёл реальный `weights_only=True` reload; unsafe pickle fallback отсутствует.
- Offline CLI из чисто распакованного ZIP, вне checkout, с запрещённым network: те же spans + `ai_share`, что в runtime, returncode 0. ZIP: **345283 bytes**, SHA `02478fdea0a64aeaed53bf1d6c30e97debb44e34f9243dd3a6c1da9e0fd0b995`. Weight ZIP/head/`model_provenance`/`SHA256SUMS` сохранены в [delivery artifact 15854886095](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47360184877/artifacts/15854886095), expiry **2027-03-04T15:01:26Z**, не добавлены в Git. Это Python model delivery, не новая Windows-публикация.
- Active lexical confidence воспроизведена точно; actual val matches selection. Val PAVA — development span calibration, не held, AI-share или authorship.
- Contract M8 / #15 не регрессировал: **17/17 checks PASS**, тот же lexical `sentence-copy-novelty` estimator в обоих backend, все **30 withheld synthetic mixtures**, max error **0.050000000000000044**, mixture/source-group LOO **0**. Проверены original independent fit 47249260028, AST/config SHA и empty input. Model estimator — `experimental_not_shipped`; это не доказательство AI-авторства.
- Реальный Git Windows-autocrlf/SHA regression сохранён в полном suite; component SHA validation не смягчена. Никакого 403/publication retry или новой Windows-публикации #25. Удержанные EXE/SHA/passport остаются отдельной lexical-preview поставкой.

## 8. Честные границы результата

**Сделано:** trace до class fix; 20 новых dev до selection; v4 без acceptance exceptions; exact freeze до повторного слепого контроля; semantic 32/32 в обоих backend; реальное исследование 177M encoder с независимыми head fits и отрицательным решением; опубликованная методика/полные CI timings, включая lexical cold; 654 regressions и offline SHA-bound delivery.

**Не достигнуто:** val F1 ≥ 0.47, strict new dev 20/20, model warm1k ≤ 0.03 s / cold50k ≤ 1 s. Большая база не прошла promotion. Нет заявления о полной приёмке, всеобщем закрытии multi-error класса, performance non-regression или готовности merge.

Протокол 1.0.0, matcher, формулы, знаменатели и registry `data-v4.1.0` не менялись; held не открывался. Структурное закрытие M19 / #26 не пересматривается; полная model-runtime lineage — отдельная задача. CI-generated README/STATUS вручную не редактировались. **PR50 остаётся draft, main не слит, #25 publication/retries на паузе.**
