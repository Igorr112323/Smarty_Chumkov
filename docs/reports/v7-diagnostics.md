<!-- SPDX-License-Identifier: MIT; original diagnostic/report scope: LICENSE-V7. -->
# V7 — обязательная диагностика до следующей training wave

> **Обновление: prerequisite gate закрыт реальными результатами.** Все6profiles завершили полное5-fold OOF, диагностика1008dev/FP/unrestricted/blends завершена SUCCESS. [Полный актуальный отчёт и выбор domain-gap ветки](v7-wave1-full-and-diagnosis.md). Ниже сохранена история предыдущих snapshots; формулировки «queued / частично / ещё нет scores» относятся к тому моменту, не к текущему статусу.


**CI отправлен ровно один раз:**
[47718824366](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47718824366),
attempt1, source `3ced59ec96c561e207e8c6b1e42f3249d0e9e9fc`. Последнее API
наблюдение: `diagnostic-tests` job146301382542 **SUCCESS**;
шесть evaluation jobs (1008dev +5gold folds) **queued**, ждут runners;
это **не измеренный результат**. [Dispatch/status metadata](../../data/v7_learning_diagnostic_001_status.json)
не является completion receipt.

Существующие шесть `wave1-*` runs продолжаются без перезапуска. Новая волна
обучения, включая full20k pretrain, **не запускается до получения диагностики
1–2**. Это не таймер и не лимит «один запуск в сутки».

## Что именно измеряется

### 1. Тот же CE737 на всех original1008 synthetic-dev парах

- Source: run47697645977 / artifact16013445383; exact safetensors SHA
  `e7ed9827b402fdd870a5c23e0a9d19494d3bd471a6f518d87d22223253bab65e`.
  Это **737updates /5896unique**, не полный10k epoch и не final pretrain.
- Original generation47694268772: аутентификация run/artifact, затем чтение
  **только `synthetic_dev.jsonl`**, его точных pinned bytes/SHA; все1008пар,
  84whole worlds. TRAIN sibling не извлекается. Development не переименовывается
  в gold/VAL/held и не участвует в обновлении параметров.
- Отдельные неизменяемые operating points: raw threshold.5 и word-mean.5.
  Дополнительно 2-fold whole-world cross-calibration порога для maxSpanF1:
  каждая оцениваемая пара и весь её world исключены из calibration её порога.
  Это development diagnostic, **не независимый новый тест после выбора модели**.
- Сохранены gold-label→BPE→span roundtrip **ORACLE, не модель**, количества
  positive/negative/ignored BPE labels и длины gold/TP/FP. Roundtrip показывает
  потолок данной token-quantization, а не качество обучения.
- SpanF1≥.5 на synthetic-dev согласуется с synthetic→gold gap, но не является
  доказательством единственной причины. Низкий результат требует проверить
  оптимизацию/undertraining, labels/offsets и calibration; баг не объявляется
  по одному низкому F1. **До измерения диагноза нет.**

### 2. Gold FP/fragmentation и C-only decoding без FPR eligibility

Без переобучения переиспользуются original long run's saved encoder/lexical
emissions **C+T**, original predictions и A membership всех5folds. Проверяются
run/artifact metadata **и SHA полного transport ZIP до parsing scores**;
checkpoint/model tensors из fold ZIP не извлекаются. Baseline predictions и
все counts должны точно воспроизвести архивные fold/OOF aggregates.

Для каждого score source одновременно измеряются:

1. raw subword decoder;
2. полный подготовленный joint grid: subword/word-mean ×minimum1/2/3 ×merge0/1;
3. явно принудительный **word-mean +minimum2 +merge1** как отдельная гипотеза,
   даже если C предпочитает другой вариант в joint grid.

У каждой семьи **два разных C-only objectives**:

- `max_span_f1`: максимум C SpanF1 **вообще без tokenFPR eligibility limit**;
- `fpr_budget`: максимум C SpanF1 среди C tokenFPR≤.35.

После фиксации политики — только T prediction/evaluation. Фактический T FPR
показывается рядом с F1: unrestricted objective не смягчает контракт
**SpanF1≥.50 / tokenFPR≤.40**. Min-length измеряется после merge; one-token
candidate сохраняется в joint grid для настоящих коротких ошибок. Нет
выдуманного type routing: binary head не предсказывает типы ошибок.

Histogram bins:0,1,2,3–5,6–10,11+. Раздельно all/TP/FP, по exact contractual
predicted-order greedy matching с IoU≥.5. Четыре оси: Unicode characters,
word tokens touched, contract covered tokens и BPE pieces touched. В частности,
кусок внутри слова может касаться1word, но покрывать0contract tokens — эти
величины **не смешиваются**. Доминирование1–2-token FP до результата не заявлено.

### 3. Lexical-heavy blends и честный stacking

Фиксированные **lexical:DL 50:50,80:20,90:10,95:5**, DL-only и lexical
projection-only измеряются на тех же сохранённых emissions. Эти веса заданы
до T, не подбираются по объединённым outer labels. Все исходы сохраняются.
Новая lexical token projection **не выдается за исторический GBM winner**.

В исходных artifacts нет A-inner predictions. Поэтому ни pooling других outer
folds, ни обучение meta на in-sample A/C/T emissions не являются nested OOF.
Ретроспективная диагностика **не утверждает, что stacking обучен**. Для
адаптированного DL+lexical stacking нужны3inner base fits внутри каждого A с
одинаковыми exclusions для encoder/lexical/IDF, meta fit только на A-inner-OOF,
refit bases только на A, отдельный C decoder и исключённый T. До исполнения
таких nodes `learned_stacking_performed=false`, а не подставное OOF число.

**Исполнение stacking теперь реализовано, но не запускалось:**
`spanver/v7_stacking.py` + `tools/v7_learning.py:nested_stacking()`.
Три действительно свежих encoder и lexical/IDF fit на A-inner подмножествах;
каждый начинается с того же synthetic-only checkpoint и исключает свой target,
outer C/T и source closure. Только их A-inner-OOF logits обучают фиксированно
регуляризованный logistic meta-head с pair-normalized token weights; C/T
features — от отдельного refit-A. Ни pooling других outer fits, ни A-in-sample
base features не принимаются validator. Lexical — обязательный отдельный input;
бесполезный DL не получает принудительный50%вес. Коэффициенты logits **не**
выдаются за convex blend проценты; сам learned head остаётся в CI artifact.

Опциональные `wave1-…-inner-oof-stack` recipes обозначены как **CE737 adaptation
comparison, не final pretrain**. Они fail-closed до успешного завершения
exact diagnostic run и receipt с обоими полными aggregates1008dev/551gold.
Существующие6recipes без suffix не меняют fit/arms и не исполняют inner nodes.
Этот же nested engine пригоден для следующих full20k initialized fits; новые
сравнительные либо final-quality training runs сейчас **не отправлены**.
Ни execution на реальном gold, ни качество честного stacking этим кодом не объявлены измеренными.
Отдельный code-only CI[test47719951971](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47719951971)
на source `ca569a38f17ac925829795612a72dd2e75f61aeb` отправлен только для authored
fixtures/random tiny encoders, включая3реальных tiny inner encoder fits;
его последний status **in_progress**. Это не новый campaign fit и не training wave.

## Сохраняемый GBM≈.37 reference

Точный anchor найден в уже архивированном `stage1-evidence/tradeoff.json`,
`disjoint_policy_outer_points["0.35"]`, **historical stack_gbm**, не слабая новая
projection и не другой winner operating point. Run47667187734 / source
`5d10226f31277a8a24accbc428b9833b56d462ff`; report и receipt связываются SHA.

| Гипотеза | DL/V7 SpanF1 | GBM historical SpanF1 | DL/V7 tokenFPR | GBM historical tokenFPR | V7 Span TP/FP/FN | V7 Token TP/FP/FN/TN |
|---|---:|---:|---:|---:|---|---|
| Original long CE tokens | .027386 | **.371560** | .340997 | **.376339** |33/2164/180|4026/4583/3370/8857|
| Original long CE +lexical50:50 | .051068 | **.371560** | .358408 | **.376339** |49/1657/164|4277/4817/3119/8623|
| CE737 synthetic-dev1008 / gold diagnostic arms | **ещё не измерено** | .371560† | **ещё не измерено** | .376339† |—|—|

Historical GBM counts: **span81/142/132; token4298/5058/3098/8382**. Тот же
ordered gold551 reference, но **другая fold/procedure**, и семейство GBM уже было
выбрано по outer labels. Поэтому adjacent anchor не является paired
same-protocol superiority test. †Для synthetic-dev это только напоминание о
gold anchor, не сопоставимый dataset score. Исходная модель/политика не заменены.

## CI и проверяемость

Manual stage `diagnose` в `v7-pilot-log-diagnostic.yml`: authored tests →
6независимых lanes (synthetic-dev +5gold diagnostics) → complete5fold gold OOF.
Нет нового synthetic/gold fit, generation, таймера, VAL/held или promotion.
Full raw C grids, seven-count matrices, source order, policies, emissions,
predictions, access journals и отдельные histograms остаются в CI artifacts.
В issue/report публикуются **только authenticated aggregates**.20k bootstrap
resamples условны на frozen fits и C policies; это не retraining/selection CI.
Неуспех/неполные folds не превращаются в PASS и не открывают следующий gate.

Локально допустимы только authored tiny-string/probability tests и static
checks; никакие реальные corpora/weights/prediction matrices не скачиваются.
Локальная регрессия после добавления stacking: **58passed,3deselected**
(два random-ModernBERT fit tests и новый tiny nested-driver test требуют torch CI environment;
они не заменены mock-числами). Использованы точные lexical/CI dependency pins.
В отправленном source3ced59e diagnostic stage предусмотрены45authored tests;
authored-regression job диагностического CI уже SUCCESS.
Новое stacking wiring добавлено позже, diagnostic source не подменён и run
не перезапущен. На последней API проверке **новых mandatory diagnostic scores ещё нет**.
Отдельно уже поступили8fold reports текущей wave1 и их [partial OOF counts](v7-wave1-partial.md).
Они не заменяют1008synthetic-dev, FP length histograms и unrestricted calibration.

## Следующая training wave — после результата, не вместо него

Один общий **полный20 016 TRAIN pretrain на2–3полных epochs**; exact checkpoint
переиспользуется совместимыми профилями, не обучается заново шесть раз. Затем
лучшие измеренные gold profiles текущей wave1 и подтверждённые decoder/FP
исправления. CE737 остаётся gold-adaptation comparison initializer,
**не final pretraining**. Выбор2либо3epochs, порядок next-wave runs и настройки
не объявляются измеренным выигрышем до OOF. Lexical остаётся в final ensemble;
при слабом DL его честно выученный/проверенный вес может быть малым.
