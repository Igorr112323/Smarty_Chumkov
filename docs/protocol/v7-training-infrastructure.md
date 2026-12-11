# V7 · TRAIN inputs и exact continuation: инженерная регистрация001

**Только authored fixtures. Не training/admission/OOF/VAL authority.**
Эта регистрация продолжает V7 после terminal integrity001. Тот numerical source —
`1683d263c3d57172a9ce45976353242eb078b3d5`; обе его immutable plans имеют SHA
`2f1b8e7f393cecaaea5ce6d25fe6ecfe800858dfe3f05e48612e2cfddc084207`.
Fixtures47685760430 и sole quantization47686089126 завершены; их результаты,
включая большие base int8 discrepancies, не пересматриваются.

Технически используется уже зарегистрированное GitHub имя controller
`.github/workflows/v7-pilot-log-diagnostic.yml`. Его новая source-bound версия
имеет только manual `fixtures`. Старый controller остаётся доступным по1683d26;
**ни один старый scientific files map не repin**. Сравнивать надо registration,
source, display title и attempt, не только общее имя workflow.

## 1. Допустимое выполнение

`data/v7_training_infrastructure_plan.json` закрепляет полный inventory нового
кода и authored tests, pinned dependencies и terminal parent receipts.

- Только exact-source manual CI активной ветки, attempt1, явно указанный SHA
  нового плана. Нет push/PR/schedule trigger и стадий с task data.
- Только маленькие авторские JSON packets, source graphs и случайно
  инициализированные tiny learners, включая native ModernBERT/eager.
- Никакого pretrained download, gold551 payload, bulk generation, task fitting,
  actual OOF, calibration, speed acceptance, final VAL/held или promotion.
- Python IO guards блокируют repository corpora/models и payloads других runs;
  child interpreters наследуют existing unit-data guard. Это случайная защита,
  **не OS sandbox**. `/proc/cpuinfo` — только system metadata для resume scope.
- Actual JUnit публикуется даже при FAIL. Green counts после провалившегося
  предыдущего шага не превращают run в PASS. Сохраняются diagnostics/artifact90days.
  Локально модельные/корпусные тесты не выполняются.

## 2. Новый TRAIN-only input code — пока закрыт

`spanver/v7_inputs.py` не делает файлового/сетевого/model IO. Он проверяет:

1. exact raw SHA+bytes **до JSON parsing**, затем schema/role/original
   membership/order/metadata/reference digest, counts, inclusive Unicode geometry;
2. нет clipping, relabeling, dedup/reordering/repair даже для одинаковых inputs;
3. source/document/raw+normalized/explicit donor+ancestor closure; неизвестный
   parent и цикл — FAIL. Неполная историческая donor provenance не придумывается;
4. opaque protected fingerprints без открытия защищённых текстов/меток;
5. proposed label-blind5outer×3inner DAG: whole-source outer; C — следующий
   global outer fold, A — остальные три. Три fresh inner base fits и refit-A
   для каждого outer; lexical и encoder имеют **одинаковые** exclusions.
   Meta fit только на A inner OOF; policy fit только на C. C не добавляется
   обратно после calibrating. Это20encoder+20lexical+5meta gold nodes,
   **плюс** отдельно учитываемые synthetic pretraining/final fits/refits.
6. `isolate_fit` замыкает ancestry на fit **и target/calibration** стороне.
   Auxiliary bridge исключается из fit, не передвигает frozen gold targets.

Это **предлагаемая** реализация разбиения. Реальные identities/hash/feasibility
надо получить в отдельном CI preflight и sealed-плане до task fitting. Сам graph
прямо сообщает `model_fitting_authorized_by_graph:false`. Он не гарантирует,
что реальные551строк дадут достаточно независимых components/двух классов.

`tools/v7_train_inputs.py` — не corpus CLI. Реальный вызов требует **отдельного,
пока отсутствующего** `data/v7_train_input_admission_plan.json`, завершённого
research receipt и отдельной first-attempt CI authority. Этот код не даёт
будущему trainer скрыто унаследовать no-fit read grant.

Единственный источник canonical gold:
`47636261727@9f9bf647c0a74290b06246b9034d86f071cab37d`, artifact15981936605,
`v6-QC-original-canonical-TRAIN-plaintext`, GitHub digest
`sha256:0185a4f21734680204df2f8773677ca3788fe06a85970c6ea92015883835e640`.
Открывается **только** `registry/gold-qc.json`:3215123bytes,551pairs,213spans,
SHA`346d4bfa93d94db9c3731670c522e11347ffb627a9413a3fa300e365466286d9`,
reference`3f4a86cea1f8c32cd8cb3a1d528a56707abfdb099e45d12d0e85e812117736b8`.
Live source/run/artifact/attempt/event/digest проверяются перед будущим download
и повторно перед read; symlink/hardlink отклоняются до hash. Durable access
intent+fsync обязателен **до первого SHA read**, затем authorized/failed phase.
Соседние TRAIN packets, mixed registry, VAL/held не десериализуются.
Используются durable journal primitives, **не** общий legacy `source_manifest`,
который заодно хеширует поставляемые learned weight files. Новый read пишет
только заранее проверенные code/approval pins, читает gold через один checked
file descriptor и разбирает те же in-memory bytes. Он не оставляет глобальный
`SPANVER_LOGGED_DATASETS` grant, который мог бы переиспользовать legacy loader.

Никакой реальный artifact этим инженерным workflow не загружается. Успех tiny
byte/metadata adversaries не означает, что actual gold preflight выполнен.

## 3. Optimizer lifecycle, полный effective batch и curriculum cursor

`spanver/v7_fit_engine.py` связывает уже проверенный streaming-MIL backward с
настоящими AdamW updates; он не имеет task-data/fit entry point.

- Только полностью trainable CPUfp32 stateless forward; deterministic algorithms
  включены без warn-only. Не поддерживаются CUDA, AMP, stateful forward,
  DataLoader workers/prefetch и внешние Generator objects.
- Каждый phase/epoch имеет заранее явные уникальные TRAIN identities, origin,
  положительный конечный weight. SHA-order не использует labels/predictions
  или global RNG. Все epochs/pairs включены, последний неполный batch не теряется.
- Каждый pair обрабатывает полный context×answer Cartesian product, без window
  cap. Effective-batch weight divisor вычисляется **до** individual backwards.
  Одинаковый высокий weight в gold-only batch сокращается; реальный относительный
  gold weight требует явно mixed gold/replay membership/schedule, а не красивой
  записи `weight=4` в отчёте.
- Все trainable parameters должны иметь finite gradients; затем один clipping,
  AdamW step, scheduler step, проверка, zero_grad(None), durable commit.
- Поддержаны только явные non-fused/non-foreach AdamW и полностью сохраняемые
  built-in LinearLR/ConstantLR либо их flat SequentialLR. Lambda scheduler без
  сериализуемого callable config не допускается. Ни LR/epochs/replay ratio,
  ни реальные модели/данные этой регистрацией не выбраны.
- Cursor — **следующий целый effective batch**, не следующий pair/window после
  частичного backward. Intent журналируется до численной работы. Любой exception,
  NaN/Inf, replay mismatch, optimizer/scheduler partial failure или неудачный
  commit journal навсегда poison текущий object. Нельзя step/save/continue его.
  Параметры после неудачного optimizer НЕ обещаются rollback-нутыми.
- Возобновление: новый process/object → восстановить **последний отдельно
  аутентифицированный committed checkpoint** → повторить незавершённый batch
  с тем же RNG. Уже потраченный незавершённый compute остаётся в старом raw
  journal. Никакого автоматического retry, выбора «лучшего» checkpoint или
  маскировки второго fit под resume.

## 4. Checkpoint inventory и ограничения exactness

`tools/v7_checkpoint.py` сохраняет в новый неизменяемый directory:

- CPU model state, все AdamW moments/steps/parameter-group **order**;
- весь scheduler state, global torchCPU/Python/numpyMT19937 RNG;
- complete schedule SHA, next-batch cursor, committed pair/source/window/token
  counts, hash-chain head;
- SHA bindings numerical plan/source inventory/model/tokenizer/data admission/
  fit membership/graph node и runtime fingerprint.

Файл состояния сначала flush/fsync; manifest записывается последним через
atomic rename+directory fsync. Частичная запись сохраняется для диагностики,
но без committed manifest не загружается. Directory не переиспользуется.
Manifest SHA приходит из **аутентифицированного** parent CI artifact/receipt;
соседний самостоятельно заявленный SHA не доказывает provenance. Автопоиска
`latest`/best-checkpoint, download или permission grant здесь нет.

SHA+size и regular/no-alias path проверяются **до deserialization**, для hash и
`torch.load` используется тот же opened inode. Только
`torch.load(map_location='cpu', weights_only=True)`, без unsafe fallback или
allowlisting. RNG восстанавливается **последним**, после создания и загрузки
модели/optimizer/scheduler. Optimizer group order/config, moment shapes/steps,
scheduler progress и counters обязаны соответствовать exact schedule prefix.

Runtime fingerprint включает Python/torch/numpy/build, homogeneous affinity
CPU vendor/family/model/stepping/ISA, libc, threads/interop/determinism/default
dtype/MatMul/MKLDNN. Несовпадение — FAIL, не «близкое» продолжение. Разные
GitHub runners могут не пройти этот guard. Даже равный fingerprint **не обещает
универсальной cross-platform bitwise reproducibility**: PyTorch2.6 явно её
не гарантирует. Авторская проверка в другом interpreter на том же CI runner
не равна ещё не выполненному cross-job long-fit/pretrained доказательству.

Полные synchronous snapshots клонируют веса/moments: дополнительная память и
I/O реальны, не O(1). Есть bound4GB на один state file, не обещание, что реальный
base curriculum поместится/успеет. Fit ledger считает actual windows/model tokens,
не выдаёт nominal3000steps за measured run. Task memory/throughput, int8 quality,
реальный ансамбль≤530MB и все speed gates остаются открытыми задачами.

## 5. После fixtures

Нужно честно завершить исследование, затем отдельно выполнить зарегистрированную
24k+2.4k preparation, prediction-free semantic review96/admission, TRAIN-only
partition/throughput preflight, sealed full numerical curriculum+fit DAG.
Только после этого — synthetic→high-weight-gold→calibration, nestedOOF, freeze,
реальные model-mode speed gates и одна final VAL по основному V7 protocol.
Held без поздней явной команды пользователя не открывается. #25 permissions
hold, no merge/runtime promotion/release и прежние научные ограничения сохранены.
