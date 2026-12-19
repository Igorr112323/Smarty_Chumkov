# V7 · terminal corpus-free engineering 002 — не task acceptance

Аутентифицированные runs, все attempt1, exact source
`c4ab23513bffb69b7750f87be5535b3f453f3f57`:

| Scope | Run | Outcome |
|---|---|---|
|Continuation authored mechanics|[47683167135](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47683167135)|**33 PASS**, 0fail/error/skip|
|Full-coverage Unicode/window mechanics|[47683170224](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47683170224)|**55 PASS**, 0fail/error/skip|
|Sole technical small/base pilot002|[47683498608](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47683498608)|**SUCCESS**, оба slots execution_complete/all_pass|

Receipts: [fixtures](../../data/v7_engineering_002_fixtures_receipt.json),
[windows](../../data/v7_window_mechanics_fixtures_receipt.json),
[pilot](../../data/v7_engineering_002_pilot_receipt.json).
Raw graphs/individual warmup/measured steps сохранены в90-day CI artifacts;
локально получены только framed aggregate JSON и API metadata.

## Что действительно измерено

Ровно2CPU affinity slots,2torch threads/interop1, fp32/eager/full encoder.
20actual optimizer steps на slot (включая отдельные warmups), invented IDs,
не task pairs. Первые/последние encoder blocks и native token head имеют
finite/nonzero gradients и изменённые parameter probes.

Среднее **полного optimizer step** по трём measured repetitions, секунды:

| Batch × length | small | base |
|---|---:|---:|
|1×128|.416466|1.816604|
|2×128|.579052|2.819960|
|1×512|1.036932|5.237790|
|2×512|1.791613|9.843948|
|1×1024|2.353751|12.566208|

Это не throughput полного dataset epoch: реальные pair lengths, all-context ×
all-answer windows, accumulation, IO, replay/backward и checkpoint costs ещё
не измерены на допущенных данных. Не подменяем3000effective-batch optimizer
steps3000microbatches. RSS — process high-water, не delta на bucket:
small3470400KiB; base8421556KiB. Runtime weight budget не является RAM limit.

| Export check | small | base |
|---|---:|---:|
|Actual dynamic-int8 ONNX bytes|93073586|266706215|
|Native→fp32 ONNX parity|PASS|PASS|
|Separate offline int8 session exact reload|PASS|PASS|
|Max absolute **all-position** probability delta int8 vsfp32|.324492455|.536708832|

Оба отдельных int8 graph меньше530000000B. Это **не** сумма необходимого
ensemble bundle и не сертификат trained quality. Большие probability deltas
нельзя скрыть за полем `all_pass`: оно означало только зарегистрированные
технические checks. В этом pilot int8 accuracy tolerance не было. Измерение
включало context/special/padding positions; оно не устанавливает такую же
ошибку на активных answer tokens и тем более падение gold SpanF1.

ORT forward-only timings в raw reports не включают весь tokenization/windowing/
retrieval/decoding/cold lifecycle. Никакой контрактный speed gate не выполнялся.

## Следующие проверяемые гипотезы

1. **Exact bounded-memory MIL**. Сохранение всех оконных activation graphs
   сразу может умножить RAM base. First no-grad forward всех окон выбирает
   первый минимальный hallucination log-odds на original answer token;
   RNG-exact replay выигравших окон восстанавливает тот же derivative. Цена:
   дополнительные forwards, а не выдуманное снижение compute. Проверять loss,
   каждый gradient, parameter step и dropout RNG против полного графа на
   authored/tiny-native examples. GPU и stateful forward пока не поддержаны.
2. **Int8 discrepancy diagnostic**. На **тех же уже сохранённых** pilot graphs,
   без повторного training/export, отдельно измерить active answer/context/pad;
   storedQInt8, QInt8+reduce_range, QUInt8. Это фиксированная engineering comparison,
   не поиск gold/VAL качества и не автоматический выбор runtime. Возможные
   причины: normal quantization error, activation outliers, kernel saturation;
   ни одна не доказана только текущими maxima. Записать ISA flags и все failures.

Регистрация этой следующей работы: [v7-integrity](../protocol/v7-integrity.md).

## Неизменная история и незакрытые барьеры

Pilot001 `47680642922@ce69315` остаётся **FAILED**; успешный002 не меняет его
outcome и не доказывает первоначальную root cause. Log diagnostic
`47681645514@1459bfa` установил только свой log-fetch transport failure.
Повторных log retrieval или pilot001 reruns не было.

`[skip ci]` + явные manual stages устранили наблюдавшиеся побочные PR runs
в **ограниченном** audit window c4ab235; [receipt](../../data/v7_manual_controller_PR_scope_receipt.json).
Это не all-history/no-exposure сертификат: предыдущий раскрытый PR exposure
сохраняется в своём audit и исключён из V7 evidence.

Завершены только механические prerequisites. Большая24k+2.4k генерация,
96-row semantic admission, curriculum, TRAIN-only gold loader, nested OOF,
contract speed и единственная final VAL ещё не выполнены. Targets не снижены;
held не открыт, runtime/release не продвинуты. Исследование существенного объёма
продолжается; длительность «полдня» этим отчётом не сертифицируется.
