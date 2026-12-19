# V7 integrity001 · terminal engineering evidence

**Ни task-качество, ни контрактная скорость этим отчётом не закрыты.**
Цели SpanF1≥.50/tokenFPR≤.40, рабочий outer≤.35, model-mode
1k≤.03s/cold50k≤1s/2M≤60s и реальные weights≤530000000B не изменены.

## 1. Источник и механика

- Authored CI: [47685760430](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47685760430),
  **53PASS/0fail/error/skip**, attempt1, source
  `1683d263c3d57172a9ce45976353242eb078b3d5`.
- Отдельный sole comparison:
  [47686089126](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47686089126),
  attempt1 **SUCCESS**, оба small/base slots execution_complete.
- Plan SHA: `2f1b8e7f393cecaaea5ce6d25fe6ecfe800858dfe3f05e48612e2cfddc084207`.
- Receipts: [authored](../../data/v7_integrity_fixtures_receipt.json),
  [comparison](../../data/v7_integrity_quantization_receipt.json).
  Initial/current plans одинаковы, научный protocol после запуска не repinned.

`spanver/v7_streaming_mil.py` на authored и tiny **random** native ModernBERT
прошёл сравнение с полным computation graph: pair-normalized CE/focal loss,
every-parameter gradients, optimizer parameter step, global dropout RNG,
first-context tie и externally normalized high-weight effective batch.
Все context×answer windows обрабатываются на первом forward; CPUfp32 stateless
replay лишь уменьшает одновременно удерживаемые activation graphs. Реальное
pretrained task memory/epoch throughput не измерено. CUDA/autocast/stateful
forward не поддерживаются скрытым fallback. При replay mismatch нельзя
optimizer-step partial gradients или продолжать fit с новым cursor.

Объект сравнения — сохранённые graphs **47683498608@c4ab235**, не новые fits.
Fp32 exporter и20optimizer steps на slot не повторялись. Parent artifacts,
потреблённые graphs/config подтверждены live metadata и exact actualSHA/bytes.
Никакого нового HF snapshot, corpus input, gold/VAL/held или task-model fit.

## 2. Что выяснилось об int8

Во всех cases ниже число активных answer positions соответственно
**30 /122 /126**. В stock summary действительно была ошибка **на ответе**;
её нельзя объяснить только ignored context или padding.

Максимальное абсолютное отклонение probability **на active answer tokens**,
int8 против сохранённого fp32:

| slot / format |1×64|2×128|1×256|
|---|---:|---:|---:|
|small / storedQInt8|.204928|.324492|.173381|
|small / QInt8 reduce_range|.036910|.078943|.075349|
|small / QUInt8 full_range|.038672|.123213|.065671|
|base / storedQInt8|.198449|.201821|.505754|
|base / QInt8 reduce_range|.163395|.161421|.442166|
|base / QUInt8 full_range|.154725|.269714|.392834|

Это **fabricated inputs**, не sentence/token accuracy, SpanF1, calibration или
quality-preservation bound. У small argmax disagreement0 в этих трёх cases,
что не отменяет .08/.12 probability shifts и ничего не говорит о task recall.
У base в126answer positions shape1×256 disagreements: stored4/reduced2/unsigned1;
это сравнение с fp32 output, **не** число правильных ответов относительно gold.

| Реальный artifact/check |small|base|
|---|---:|---:|
|StoredQInt8 bytes|93073586|266706215|
|ReducedQInt8 bytes|93073586|266706215|
|QUInt8 bytes|93092077|266773797|
|MatMulInteger per format|49|89|
|Dynamic activation quantization + separate exact offline reload|PASS|PASS|

Размер файла одинаков у stored/reduced не означает одинаковые tensors:
их SHA различаются, параметры quantization действительно изменены. Это лишь
отдельные graphs, не необходимая сумма ensemble inference weights. Source-bound
raw reports содержат полные cases, context/special/padding strata, logit deltas,
means, operator/initializer types, timings и graph hashes:
[small](v7-evidence/integrity-001-quantization-small.json),
[base](v7-evidence/integrity-001-quantization-base.json).

### Hardware sensitivity и ограничения диагноза

Small runner сообщил AVX/AVX2, без VNNI в записанном subset flags; base runner —
AVX2/AVX512f/AVX512bw/**AVX512_VNNI**. Original002 full ISA flags не сохранялись.
Поэтому нельзя приписать всю разницу runs исключительно saturation или делать
strict cross-hardware timing claim. Stored base all-position maximum здесь
`.505754`, а в002 было`.536709`; граф/input source не изменялись, машины могли
отличаться. Контролируемое сравнение **внутри slot** использует одну машину.

Документированная ORT U8S8 saturation — мотивированная гипотеза. Улучшение
small от reduce_range с ней совместимо, но не доказывает single root cause.
У base большие deltas сохраняются и с unsigned, и на runner с VNNI; normal
quantization/activation-outlier sensitivity нельзя исключить. Ни один формат
не объявлен окончательным runtime и не назван исправившим качество.

Вся фиксированная comparison завершена, повтор/расширение candidates ради
красивого synthetic maximum не разрешены. Следующие проверки quantized quality
пойдут на допущенных task OOF данных по sealed recipe; при измеренном провале —
отдельно мотивированные layerwise/excluded-node/QAT hypotheses, не VAL tuning.

## 3. Evidence, изоляция и следующее действие

Новые converted graphs, raw fabricated IDs/logit matrices NPZ, reports и logs
сохранены90days в CI artifacts16002609671small/16003083356base. Локально получены
**только** public aggregates/API metadata, weights/raw matrices не скачивались.
Bounded exact-head PR audit наблюдал0unsolicited PR runs; [receipt](../../data/v7_integrity_PR_scope_receipt.json).
Это не отменяет раскрытый прежний legacy exposure и не доказывает all-history
cleanliness. Старый stage1 OOF не отменялся, не rerun и не repinned.

Дальше основная работа — **данные и реальное обучение**, а не новые случайные
optimizer pilots:

1. Закончить существенную research phase с честным time/provenance record;
   запрошенные «полдня» пока не сертифицированы. Исследование продолжено
   DeBERTaV3/GlobalPointer/дистилляцией и официальными compute policies.
2. Единственная source-bound generation24000TRAIN+2400synthetic-dev по
   действующему плану; строгий QC всех claims/offsets/isolation, слепой96-row
   semantic review и отдельный admission **до** первого pretrain. Пока не выполнено.
3. TRAIN-only exact gold551 loader, data-aware all-window accounting, exact
   optimizer/scheduler/RNG/cursor checkpoint continuation и sealed curriculum/
   nested exclusion DAG. Всё model/corpus/numerical execution — только CI.
4. Synthetic→high-weight fit-local gold→independent calibration; lexical strength
   сохраняется только с честным inner OOF. Затем full frozen model-mode speed,
   OOF selection/freeze и одна finalVAL на iteration; held — лишь по позднейшей
   явной команде пользователя.

Engineering success не является выполнением этих четырёх шагов. Bulk/admission,
curriculum, nestedOOF и finalVAL сейчас отсутствуют. Runtime promotion/merge/
release и #25 permission probing не выполнялись.
