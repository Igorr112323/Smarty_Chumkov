# V7 integrity001 · exact MIL derivative и диагноз int8

**Отдельная новая engineering registration. Не task fit и не повтор pilot002.**
Основание: [аутентифицированный terminal002](../reports/v7-engineering-002.md).
Plan: `data/v7_integrity_plan.json`; first-attempt manual CI, текущая ветка.

## Терминальная история, controller lifecycle

Все002/windows executions закончены до этой регистрации. Initial/current планы
002/windows и их reports/receipts сохраняются **без repin**. Их source inventory
относится к exact commit `c4ab23513bffb69b7750f87be5535b3f453f3f57`, не к будущему
HEAD. Проверка старого live-tree guard после смены controller ожидаемо откажет;
это не повод переписать старые SHA или повторить численные runs.

Уже зарегистрированный filename `.github/workflows/v7-pilot-log-diagnostic.yml`
используется теперь только для `V7 integrity / {fixtures,quantization} /
v7-integrity-001`. Старые controller stages удалены из нового entry; нет
неоднозначного default, `[skip ci]` push не запускает auto jobs. Исходники
log-only и002 controller доступны на своих immutable Git commits. Это явная
операционная смена entry после terminal результатов, не amendment науки002.
Не меняются preparation001 workflow/plan или ongoing старый stage1.

## Fixtures: authored only

`tests/test_v7_streaming_mil.py` сравнивает no-grad selection + replay с полным
`aggregate_support_bags` computation graph, а не с удобным другим objective:

- все context × answer windows forward, original Unicode IDs/offsets/owners;
- `min(delta)`, где delta=`z_hallucination-z_support`; first-index tie, то есть
  max support. Whole-document label один раз на original answer token;
- CE γ0 и focalγ2, positive weighting, externally normalized effective-batch
  gradient scales; ignored labels не уменьшают context coverage;
- одинаковые loss, every parameter gradient, optimizer step, global dropout RNG;
- tiny **random** native ModernBERT, first/last/head nonzero gradients;
- stateful/non-replaying forward, mixed precision, frozen/eval learners,
  incomplete/reordered bags отвергаются. CPUfp32 only, GPU не подразумевается.

Streaming function не делает optimizer step и не меняет `.grad` reset policy.
В случае ошибки trainer обязан выбросить partial gradients и FAIL fit, не
переходить к следующему cursor. При one-pair normalized weighted loss gold
weight сократился бы; поэтому gold/replay weights должны нормироваться по
**всему effective batch** до отдельных backward calls.

Память ограничивается activation graph одного replay window, но план/owned
emissions/RNG states всё ещё занимают место; это не O(1) относительно длины
ответа/числа окон. Throughput/peak RAM на pretrained data здесь не заявляются.
Task window budgets, resume/full-epoch ledger и training plan ещё не sealed.

Фактический JUnit публикуется при любом исходе; expected/source counts не results.
Fixtures не скачивают corpus, tokenizer или pretrained graph. Unit isolation
и child-open guard прежние. Только новые integrity tests, не попытка повторно
валидировать изменённый live source старого controller.

## Quantization stage: однократно, без backward

Только после отдельного зелёного fixtures run, затем fixtures в том же workflow
ещё раз защищают execution. Единственный manual `quantization` dispatch
передаёт exact plan SHA; guard считает только точный новый title/registration,
сохраняет старые diagnostic/fixtures/windows/pilot runs историей.

Два slots используют **уже существующие** artifacts run47683498608 attempt1,
headc4ab235: small16002162052/base16002595182, неизменные artifact names/digests/
sizes. Live API проверяет run/event/head/attempt/conclusion и artifact identity.
`gh run download` получает только выбранный corpus-free artifact. Из него
потребляются ровно три проверенных по actualSHA/bytes файла: fp32 ONNX, stored
QInt8 ONNX и config. Это не повтор optimizer workload или fp32 exporter;
никаких task/model snapshots/новых HF downloads. Parent pilot weights не
становятся допустимой task initialization даже после этого диагноза.

Фиксированные candidates, без расширения/перебора после просмотра:

1. Сохранённый parent `QInt8`, без reconversion.
2. Тот же fp32 → `QInt8`, per-channel MatMul, `reduce_range=True`.
3. Тот же fp32 → `QUInt8`, per-channel MatMul, full range.

Те же seed20261203 и shapes1×64,2×128,1×256. Все3cases/варианта, один warmup +
три forward-only timings; двухпоточный ORT, affinity2CPU, same native fabricated
ID function. Никаких sequence-label/gold/semantic claims из этих labels.
Reports сохраняют отдельно active answer, context/special, padding и all-position
max/mean probability/logit deviations и argmax disagreements **NOT accuracy**.
Empty padding stratum показывается count0/null, не скрывается.

Реальные integer operator/initializer counts, graph hashes/bytes, exact offline
reload, hardware ISA flags, raw fabricated inputs/logits NPZ и новые converted
graphs сохраняются в CI90days. Public transport — только authenticated aggregates,
не weight/data download. Python-open guard — defense in depth, **не OS sandbox**.
`all_pass` значит execution complete/finite/int8/reload всех candidates; это
не обещание маленьких deltas или их исправления. Failure публикуется и остаётся
failure; новый numerical restart этой регистрации запрещён.

По этому этапу **не выбирается** production candidate и не делается task gain
или contract latency claim. На настоящем curriculum/OOF всё равно измеряется
quantized-quality delta; если fixed comparison не устраняет ошибку — следующий
диагноз layerwise/excluded nodes/QAT оформляется отдельно, не маскируется.

## Неподвижные ограничения

Нет corpus input, large generation, task fit/OOF/calibration/VAL/held, speed
acceptance, runtime promotion, release или permission probes. TargetSpanF1≥.50
при tokenFPR≤.40, рабочий outer≤.35; веса≤530000000B вместе с остальными
необходимыми inference weights; model-mode gates1k≤.03s/cold50k≤1s/2M≤60s.
Research completion receipt и dataset admission по-прежнему отсутствуют, guard
large preparation не обходится. Не утверждается, что цели уже достигнуты.
