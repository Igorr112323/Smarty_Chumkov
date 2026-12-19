# V7 · corpus-free technical continuation v7-pilot-002

**Новая отдельная регистрация, не перезапуск v7-pilot-001.**
Исходные plan/source, run47680642922@ce69315 attempt1 и оба negative aggregate
сохранены неизменными. [Parent receipt](../../data/v7_engineering_pilot_receipt.json)
закрывает старую регистрацию: у обоих model jobs failed command, но нет terminal
report, backward или export proof. Нельзя из job failure заключить F1=0,
невозможность DL, выполненные20updates или измеренное CPU время.

## Что известно и чего мы не знаем

Прямое чтение source logs в текущем workspace перенаправляется на недоступные
storage hosts. Существующий diagnostic-only CI47681191724 также failed;
его доработанный transport47681645514@1459bfa сохранил authenticated
[CalledProcessError диагностического чтения logs](../reports/v7-evidence/engineering-pilot-log-transport-failure.json).
Он **не** объясняет исходную ошибку. Исходный traceback пока не получен;
конкретную root cause не приписываем задним числом.

Source review нашёл отдельный реальный дефект механики:
`HF_HOME/XDG_CACHE_HOME` задавались внутри будущей fresh model destination уже
во время `pip install`. Pip вправе создать `XDG_CACHE_HOME/pip`, после чего
`mkdir(exist_ok=False)` падает **до** исходного try/report. Authored regression
проверяет этот путь и отсутствие отчёта в frozen old entry, без модели/данных.
Это проверяемая гипотеза исходного failure, **не доказанный original traceback**.

## Только технические изменения

1. Нет HF/XDG destination env во время установки dependencies. Кеши назначаются
   после успешного создания fresh model directory внутри model entry.
2. Создание directory и дальнейшие операции входят в фазовый try/report.
   Ошибки до него дополнительно сохраняются workflow: exact command output,
   bounded corpus-free diagnostic и отрицательный report. `shell: bash` с
   pipefail не даёт `tee` замаскировать ошибку command.
3. У continuation собственные plan+initial, source hashes, first-attempt
   sole-dispatch guard, negative-parent prerequisite и authenticated transport.
   Operational entry — заранее зарегистрированный manual controller (ниже).
   Старые source/plan/receipt не переписываются; task authority не добавляется.
4. Authored tests (фактический count — из JUnit) проверяют исходные30mechanics,
   early-report regressions и неизменность scientific recipe при controller
   amendment. Before dispatch нужен реальный green CI, не syntax/hash check.

Численный recipe и immutable provisioning **ровно прежние**: seed20261203,
small/base revisions/tokenizers/Apache2/files, eager native fp32 encoder,
full backward+native binary token head,2CPU/2threads/interop1, AdamW1e-5/WD.01,
five buckets `[1,128],[2,128],[1,512],[2,512],[1,1024]`, warmup1+measured3
в каждом =20updates/slot. Gamma0, positive weight1, clip1; ONNX17, actual
QInt8 MatMul per-channel, те же three dynamic parity shapes и tolerances.
Implementation core берётся из immutable `tools/v7_engineering_pilot.py`.
Нет смены loss/model/seed/buckets после просмотра удачного/неудачного timing.

## Неизменные границы

- Генерируемые token IDs — инженерная нагрузка, не task dataset. Никакого
  открытия corpora, gold TRAIN, VAL/held, старых weights/OOF/matrices.
- Полные phase reports, все actual warmup/measured steps, failures, graphs и
  exports сохраняются CI. Aggregate-only transport не скачивает weights.
- Updated pilot weights не допускаются в task initialization. Оба slot исхода
  обязательны; fail-fast false, failures не скрываются, без favorable repeat.
- Standalone int8 bytes≤530000000 не сертифицируют ensemble budget. Реальные
  logits/probability deltas не являются task-quality-preservation measurement.
- ORT forward/session-load timings **не** контрактные cold/end-to-end gates.
  Full tokenization/retrieval/window aggregation/decoder и исходные timers
  §9/9.1 пока не измеряются; 1k≤.03s/cold50k≤1s/2M≤60s не ослаблены.
- Данные ещё не generated/admitted, research barrier не снят. Нет task fits,
  calibration/OOF/VAL/held, runtime promotion, merge/release или #25 действий.

## Прозрачная pre-execution поправка dispatch entry

Push de05869 с `[skip ci]` не создал runs и не зарегистрировал новые workflow
IDs. И GET lookup, и прямой POST dispatch нового filename вернули404,
**CI run не появился**. До authored/model execution новой регистрации
[data/v7_manual_dispatch_bootstrap_amendment.json](../../data/v7_manual_dispatch_bootstrap_amendment.json)
явно переносит entry в уже известный GitHub manual controller
`.github/workflows/v7-pilot-log-diagnostic.yml`. Его прежние log-only runs не
переименовываются/пересчитываются; новых запросов к тем logs нет.

`*_initial_plan.json` сохраняет исходные bytes/SHA. Current plan отличается
только объявленным source inventory; guard проверяет initial hash и равенство
**всех остальных полей**, включая recipe/models/authority. Первоначальный
неисполненный workflow file сохраняется как reference specification. Это
не repin после numerical result и не favorable repeat; задача данных/метрик
по-прежнему не разрешена. Run title и source path actual controller явны.

Service push использует `[skip ci]`, затем явный manual authored CI —
см. [изоляцию legacy PR triggers](v7-ci-isolation.md). Это не test waiver:
source-bound JUnit обязателен, его отрицательный исход не игнорируется.

Сначала source-bound authored fixtures. Затем **один** отдельный manual
`pilot` dispatch с exact plan SHA, только на текущей ветке. Любой технический
failure сохраняется как failure этой регистрации; нет повторного attempt
и обещания, что написанный code уже выполнил измерение.
