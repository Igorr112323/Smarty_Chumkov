# NEXT wave — token / answer product threshold sweep

**Статус: пререгистрация и authored implementation, НЕ исполненный sweep.**
Registration `v7-next-wave-token-answer-product-sweep-001`, план
[`data/v7_next_wave_token_product_plan.json`](../../data/v7_next_wave_token_product_plan.json).
`execution_sealed=false`, `actual_complete_wave6=null`: неизвестные будущие run,
artifact ID, table/verdict SHA не выдумываются. Новый objective разрешён
пользователем; повторное согласование источника/successor не требуется.
Но incomplete wave6 не является её научным отрицательным decision boundary.
До фактического FULL5 всех трёх ветвей этот runner отказывает **до API и payload IO**.

## 1. Раздельные вопросы и неизменные определения

1. Есть ли на исходной TRAIN FULL5 OOF популяции token operating point с
   **micro token F1≥0.50 и actual tokenFPR≤0.40**?
2. Такой же отдельный вопрос для **answer `pair_existence` F1≥0.50 / FPR≤0.40**.
   Legacy `pair_level`, где TP требует span match, не используется.
3. Honest threshold-only сравнение: собственный C выбирает policy, собственный
   T только измеряет. Actual FULL5 FPR может превысить C budget; тогда точка
   не допускается и не спасается T-selected stricter C budget.
4. Pooled TRAIN-OOF product development: отдельная явно разрешённая задача
   выбора порога на наблюдённой популяции. Она **не blind confirmation**,
   не selection-corrected оценка и не замена первичного SpanF1-вердикта.

Evaluator `spanver/evaluate.py` и версия `1.0.0` неизменны. Unicode inclusive
span endpoints, IoU≥.5 matching, `\S+` tokens и **endpoint coverage**, micro
confusion counters и определение answer existence не заменяются BPE-метрикой,
пересечением произвольной длины, token-max projection или averaged fold F1.

Полная популяция: **551 исходная TRAIN-пара /213 gold spans**, оригинальные
5 outer ×3 inner source-component A/C/T. Positive / negative token denominators
**7396 /13440**, answer existence **195 /356**. Никаких row drops, смены gold,
квот, нормализации ответов или перемещения C/T.

Дополнительный product target .50/.40 **не переписывает** формальный M2≥.58,
старые release gates и scientific gate SpanF1>.372@actual tokenFPR≤.40.
Пользовательский reference .694@.304 пока не имеет аутентифицированного здесь
source/profile; его уровень и scope не угадываются и не подставляются.

## 2. Уже измеренная точка — не новый sweep

Замороженный `wave3_best_frozen` TV0/e6 control уже дал token F1
**0.5525626636737748**, actual FPR **0.3133184523809524**,
TP/FP/FN/TN **4431/4211/2965/9229**, без нового threshold selection.
Answer existence той же конфигурации: **0.5161290322580645 /0.22752808988764045**,
96/81/99/275. SpanF1 остаётся **0.36923076923076925**, 72/105/141.

Это authenticated accepted wave5 closure
[49159935438](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/49159935438),
не VAL, не качество нового full551 refit и не разрешение продвигать runtime.
[Исходный профиль](../../data/v7_working_token_product_profile.json),
[протокол §12](../protocol.md#12-токенный-рабочий-профиль-продукта-и-обязательный-next-wave-sweep),
[юридический меморандум A7](../reports/legal-memorandum.md#a7).
Существование этой точки **не отменяет обязательную полную следующую кривую**.

## 3. Фиксированный набор источников, без completed-fit replay

|Profile|Saved native scores|Decoder geometry/count/NMS/min-length|
|---|---|---|
|`frozen-TV0-e6`|wave3 `stack_native_stronger_inner_OOF`, meta gold-e6-tv0 outer0–4|Exact original own-C.40 `stack_native_stronger_inner_OOF__no_unit_merge__fpr_budget`|
|`lexical-native-frozen`|Тот же source packet, `lexical_native_only`|Exact original own-C.40 `lexical_native_only__fpr_budget`, включая уже выбранный unit postprocessor, если он есть|
|`mixed-gbm-small-base-boundary`|Уже завершённые оригинальные wave6 mixed outer0–4|Exact original own-C.40 policy той же variant|
|`mixed-gbm-base-boundary`|Уже завершённые оригинальные wave6 mixed outer0–4|Exact original own-C.40 policy той же variant|

Это заранее фиксированные четыре profiles, не поиск удачного encoder/seed или
новая family на основе будущей token-кривой. Сравнение описательное и условно
на уже выбранных в истории моделях; прежняя recipe selection не становится blind.
Таблица основной wave6 по legal/self и её eligibility остаются отдельными.
Новые источники/teacher/model/encoder/lexical/IDF/meta fits и model inference:
**ноль**. Повторить fit, потеряв источник emissions, запрещено: missing→FAIL.

Каждый из пяти source/policy packets заранее связан с конкретными
`run_id/head_sha/artifact_id/name/size/ZIP digest`; они перечислены в плане.
Для mixed сохраняются оригинальные native handoff run/head/**plan**/name,
без переписывания provenance и без подмены CI environment под старый run.
Frozen same-run handoff reader не ослабляется; используется отдельный уже
проверенный cross-run adoption guard.

Проверки до новой threshold selection:

- Actual API identity и ZIP SHA **до** извлечения; regular bounded members;
  native manifests и все file bytes, если пакет имеет handoff.
- Exact saved executed DAG и все/только original refit-A excluded C/T emissions.
  Candidate coordinates должны равняться исходному label-free native universe;
  невозможно убрать неудобные negative candidates.
- Original C raw matrix/grid/order SHA и воспроизведение его выбранной policy.
  Новые C labels не выбирают другую geometry: меняется **только tau**.
- Frozen evaluator recheck original selected C counts и точных saved T predictions
  плюс полных метрик. Затем исходный FULL5 aggregate каждого profile должен
  в точности совпасть с заранее аутентифицированным anchor в плане.

## 4. Точная кривая и sparse raw matrices

Пороги: **каждое исходное unrounded score**, дополнительно 1.0, 0.0 и `None`
(abstain, в том числе при native risk ровно1). Сравнение inclusive `score≥tau`.
Scores не округляются и не биннируются; plots не создают допустимую точку
интерполяцией. Tie scores вступают одновременно, frozen coordinate tie-break
и greedy probability-first NMS сохраняются.

Для обычного native decoder descending-risk NMS/min-length/max-count имеет
prefix property при изменении только tau. Поэтому достаточно пересчитать
каждый изменившийся **per-pair prefix** неизменённым evaluator; suppressed
candidate thresholds всё равно остаются на полной кривой с прежними counts.
Для уже frozen extended unit postprocessor эта оптимизация **не предполагается**:
полный frozen decoder вызывается на каждом exact per-row score breakpoint.
Authored parity tests сравнивают каждый point с полным unchanged evaluator.

Raw native matrix representation:

- `empty_per_pair[N,11]` — span TP/FP/FN, token TP/FP/FN/TN,
  answer-existence TP/FP/FN/TN при abstain;
- `event_pair_indices`, exact float64 `event_thresholds`, integer
  `event_deltas[E,11]`;
- `curve_thresholds`, `curve_totals[K,11]`, exact pair order и column order.

Сумма base + событий с threshold≥tau восстанавливает **каждую per-pair matrix**
и всю micro-кривую. `span.tn/fpr` остаются null, не фиктивным нулём.
Никакого ресэмплинга отдельных tokens/spans.

## 5. Выбор порога и тест существования

Отдельно для token и answer objectives:

1. Среди measured points FPR≤.40 выбрать max F1.
2. Exact tie: меньший FPR, затем меньший FP, затем более высокий tau;
   abstain предпочитается в неразличимом tie. Ни SpanF1, ни T не tie-break.
3. После выбора сообщить existence PASS только при F1≥.50, FPR≤.40 и
   ненулевых actual-positive и actual-negative denominators.

**Honest:** это правило выполняется на каждом own-C. Два threshold locks
сохраняются durable flush/fsync journal **до измерения новых policies на T**;
раздельные objectives могут выбрать разные tau. Ошибка записи lock запрещает
это T measurement. Предшествующий recheck старой fixed T policy проверяет
идентичность уже сохранённого источника и не выбирает новые tau.
T labels не меняют выбор, что проверено authored T-label mutation regression.
FULL5 — micro sum собственных пяти T, не средняя пяти F1. T overshoot→ineligible,
без threshold rescue.

**Development:** pooled own-T scores с их original per-fold frozen geometry
дают полную TRAIN-OOF curve и два отдельно помеченных development-selected
product profiles. Их эмпирические target PASS не объявляются blind evaluation,
новым causal effect или подтверждённым population budget. Метрика существования
и honest-C estimate публикуются **обе**, даже если выводы различаются.

## 6. Интервалы, таблицы, артефакты

20 000 whole-source-component bootstrap draws, seed20261203; те же frozen
component/weights helpers. Для каждого selected honest и development policy:
11-count per-pair matrices, component allocation, сами draw weights,
95% marginal percentile token/answer F1 и FPR, zero-denominator draw counts,
paired differences vs исходный frozen TV0/e6 control с теми же draws.

CI условны на моделях, observed gold и уже выбранных policies. Они **не**
повторяют fit/threshold/family selection, не устраняют overlap training folds,
не simultaneous/multiplicity-corrected и не гарантируют population FPR≤.40.
Development-selected CI явно имеет то же ограничение, а не лечит selection bias.

Runner: [`tools/v7_next_product_sweep.py`](../../tools/v7_next_product_sweep.py).
Workflow: [`v7-next-token-product-sweep.yml`](../../.github/workflows/v7-next-token-product-sweep.yml).
Выходы `out/v7-next-token-product-sweep/` в native CI artifact:

- на profile/fold: exact C `curve.json`, `curve.csv`, token/answer `F1-FPR.svg`,
  sparse raw NPZ, raw row order, curve/source/decoder bindings;
- на profile: FULL5 honest T predictions, два 11-count/20k-draw bootstrap NPZ,
  per-fold original geometry и own-C product threshold locks;
- pooled TRAIN-OOF development CSV/JSON/SVG/raw и два selected profile rechecks;
- `RESULTS.md`: original anchor metrics, own-C FULL5 и development existence
  findings в раздельных строках; conditional CIs/paired deltas, zero
  fit/inference counters, source/file SHAs и JSON результатов;
- durable fold-begin / C-policy-lock / completed-profile journal; каждый
  законченный profile отдельно сохранён и не теряется при позднем сбое.
  Самопроизвольный favorable rerun workflow не разрешён; возможная recovery
  обязана отдельно связать и принять уже сохранённые native prefixes;
- durable accurate TRAIN-only download/read intent и unchanged byte-reader journal.

Публичны aggregate metrics/curves/hashes; raw rows, texts, spans, coordinates,
per-pair identities и predictions остаются **только native CI artifacts**.
Никаких broker/keys/external-storage ceremony. Authored fixtures не выдаются
за фактическую scientific curve; до выполнения реальные CSV/SVG отсутствуют.

## 7. Activation и запреты

После настоящей complete трёхветочной wave6:

1. Сохранить её FULL5 table + однострочный source-bound verdict, native collector
   и raw-fit audit hashes; сохранить принятые работы, ничего не переобучать.
2. Заполнить **реальными** terminal run/head/attempt/artifact/plan/native file SHA
   `actual_complete_wave6`, seal новый product plan; старые202/146+7 и17 recovery
   execution pins не менять. Это механический шаг по уже данному разрешению,
   **не запрос нового согласия** на successor/source.
3. Один first-attempt manual CI dispatch с exact branch/head/plan SHA.
   Никакого entire-wave replay, выборочного favorable metric retry, нового
   seed, T-selected .35/.38 fallback, source substitution или quota waiver.
4. После actual outputs обновить §12/A7 ссылками на фактические curves/policies.
   Если новой допустимой точки нет — прямо «нет»; существующий old frozen
   эмпирический profile не стирается и не переименовывается.

**Сейчас activation заблокирована:** recovery49169117855 terminal FAILURE,
legal-source7z failure и повторный strict Unicode QC FAIL shard6, единственный
разрешённый retry исчерпан. Полная wave6 не завершена, новая кривая не запущена.
Gold-consistency — отдельный automated proxy, human-human agreement и proven
annotation ceiling остаются null. Human legal/semantic review не проводился.

**VAL** требует complete eligible SpanF1 winner>.372@actual tokenFPR≤.40
**и новой прямой команды пользователя**. Product/successor consent не является
такой командой. **Held закрыт.**
