# V7 · зарегистрированный corpus-free engineering pilot

**Не task training, не OOF/VAL, не контрактный speed gate.** Отдельная authority
от `v7-preparation-001` и старого двухкандидатного stage1. Исследовательская фаза
V7 ещё in progress; этот пилот измеряет реальные CPU/export свойства до обещания
больших эпох и не обходит research/semantic-admission barrier для корпуса.

## Единственный scope `v7-pilot-001`

- Authored fixtures: только маленький random ModernBERT, временные inputs,
  guards, tiny ONNX/int8 и transport tampering; без pretrained/corpus retrieval.
- Один последующий manual CI dispatch `pilot`, attempt1, exact source/plan SHA;
  два фиксированных jobs `small` и `base`, `fail-fast: false`. Негативные
  outcomes сохраняются, ни seed search, ни favorable повторов.
- Начальные weights **только pretrained**, никакие task-fitted stage1/V6 files.
  Immutable SHA и paired tokenizer/model file hashes берутся из уже проверенного
  metadata-аудита `47670742618`, **не** из его trained/exported weights:
  - small `cdfe49388e1f5261c69e4b1c8c41fa9e60b9ebef`;
  - base `8aee6f818db9070b635a549580dc64dcfa03e39a`.
- Apache-2.0 card metadata проверяется на этих revisions; remote code запрещён,
  native Transformers 4.53.3, safetensors, ни missing encoder tensor, ни random
  fallback. Tokenizer и weights должны совпасть с зафиксированными SHA вместе.

Machine plan: `data/v7_engineering_pilot_plan.json`. Старый numerical plan и
preparation plan/initial plan не переписываются. Pilot-updated random-ID weights
**никогда не используются** как initialization будущего task fit.

## Что действительно измеряется

1. Linux affinity ровно на **двух** доступных CPU, Torch intra2/interop1;
   float32, deterministic algorithms, native eager, `reference_compile=False`.
   Фактические platform/affinity/версии сохраняются; это не portable latency.
2. Новый 2-logit token head + **все** trainable encoder parameters. Только
   процедурно созданные fixed token IDs; prefix/special/padding labels−100,
   чередующиеся answer targets. Это нагрузка и градиенты, не semantic corpus.
3. Buckets `(batch,length)` = `(1,128),(2,128),(1,512),(2,512),(1,1024)`.
   На каждом один warmup и **все три** измеренных optimizer steps. AdamW
   `lr1e-5, wd.01, foreach=False`, answer-only pair-normalized CE, clip1.
   Отдельно forward+loss, backward, clipping+optimizer, full-step wall time.
   Всего **20 actual optimizer steps**, включая пять warmups.
4. Доказываются finite nonzero gradients первого/последнего encoder blocks и
   head; probes их параметров меняются. `requires_grad=True` без backward
   недостаточно. Loss на random IDs **не** показатель качества.
5. Native encoder/head экспортируется в ONNX opset17, dynamic batch/sequence.
   Проверяется checker; реальная dynamic QInt8 per-channel MatMul quantization,
   наличие `MatMulInteger` и `DynamicQuantizeLinear`, не имя файла «int8».
6. Проверка Torch→ONNX fp32 на shapes `(1,64),(2,128),(1,256)`, включая padding,
   `atol1e-4, rtol1e-3`. Int8 logit/probability delta на этих inputs записывается,
   **не выдаётся** за сохранение task quality. Отдельная offline ORT session
   обязана побитово повторить int8 outputs по всем этим shapes.
7. Реальные standalone int8 file bytes сравниваются с530000000; fp32 и все
   output files имеют SHA/size. Lexical ensemble ещё не собран: общий бюджет
   **не сертифицирован**. Peak RSS — Linux process high-water KiB с загрузкой,
   allocator/cache и предшествующими стадиями, не delta отдельного bucket.

## Что намеренно не следует из пилота

- Три repeats — engineering observations, не latency CI/production SLA.
- ORT forward-only и session-load время не содержит полную tokenization,
  retrieval, окна/decoder, cold hashing/первый model request. Нельзя называть его
  прохождением `1k≤.03s; cold50k≤1s; 2M≤60s` или вычитать из этих timers.
- Пересчёт количества **microbatches** будущих2×24k должен учитывать реальные
  токенные длины/окна/gradient accumulation. Здесь нет корпуса и его histogram;
  нельзя обещать эпохи по одному удобному bucket. На следующем шаге budget
  вычисляется из фактического admitted synthetic TRAIN и fit ledger.
- Пилот не измеряет gold551 SpanF1, tokenFPR, transfer, calibration, ensemble
  selection, независимые task refits или конечную accuracy после quantization.
- Ошибка ONNX/CPU/memory — технический диагноз с raw trace, **не F1=0** и не
  основание объявить DL/ресурсы исчерпанными. Следующая compatibility гипотеза
  регистрируется отдельно; этот run не затирается/не превращается в green.

## IO и evidence

Python audit hook запрещает repository corpora, task checkpoints и чужие `out/`;
его назначение — regression/accidental-access protection, **не OS sandbox**.
После exact pretrained provisioning модель/экспорт работают с network denial.
Нет legacy `load_registry()`, task-data downloader, inference на gold, VAL/held
или #25 actions. Dependencies устанавливаются до model job только после guard.

`intent.json`, полные step timings/backward и terminal report сохраняются.
Raw artifact содержит reports и реальные ONNX exports (90 дней); pretrained
snapshot служит проверенным immutable upstream, повторно не публикуется.
Только aggregate reports передаются через SHA-framed bot/run/head transport;
локально не скачиваются snapshots, exports или task данные. Fixtures публикуют
реальный JUnit, включая errors/skips/failures. Технический negative сохраняется.

Ни merge, runtime promotion, release, доступ к protected data, bulk generation,
training admission, ни снятие research barrier этим пилотом не разрешены.
