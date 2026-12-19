# V7 · большой TRAIN и настоящий token/span encoder

**Активная стратегическая работа. Не выполненная приёмка.**
Исследование: [источники и решения](../research/v7-deep-learning.md).
Этот документ фиксирует границы и последовательность; численный training plan
ещё не sealed. Единственная текущая машинная регистрация V7 разрешает authored
fixtures и описывает будущую подготовку данных, **не** обучение/OOF/VAL.

## Неподвижные цели

- Все контрактные метрики остаются целями, в частности SpanF1≥.50 при
  `token_level.fpr≤.40`; рабочий outer margin V7 — ≤.35.
- 1k≤.03s, cold50k≤1s, все2M≤60s в настоящем **model-mode** с неизменёнными
  timers/scenarios §9/9.1 и исходными дополнительными gates.
- Реально поставляемые необходимые inference weights≤530000000 decimal bytes;
  не оценка по nominal params и не подмена лимитом RAM.
- Никакого снижения целей и заключения «ресурсы исчерпаны» вместо следующего
  гипотеза→измерение→диагноз цикла.

## 0. Research barrier

Требование существенного интернет-исследования («полдня») сохраняется.
Текущий обзор имеет статус **in progress**, не ложный time-spent certificate.
Нужны primary sources по RAGTruth/FActScore/AlignScore/MiniCheck,
ModernBERT/DeBERTa token classification, boundary/span objectives, focal/CRF,
а также отдельные licenses model/data/code и законные compute options.
Необязательные lead-датасеты не становятся разрешёнными training inputs.

Новый `data/v7_research_completion.json` можно создать только после фактического
завершения, с проверяемым checklist и честным описанием времени/ограничений.
Его отсутствие блокирует CLI большой генерации; даже его наличие не разрешает
training без dataset admission и отдельного numerical plan.

## 1. Registered preparation, not training

Authority: `data/v7_data_preparation_plan.json`, schema
`v7-data-preparation-plan-v1`. Workflow `.github/workflows/v7-data-preparation.yml`:

- `fixtures`: только временные authored examples и tiny random token model;
  pretrained/corpus download нет; отдельно публикуется фактический JUnit.
- `prepare`: first-attempt manual CI текущей ветки, один dispatch для данной
  registration. 2000 train worlds×12=24000 TRAIN; отдельно200×12=2400
  synthetic-development. Никаких старых corpora/VAL/held, model provisioning,
  fitting/calibration/benchmark. Opaque protected fingerprints — только
  identity exclusion, не labels.

Generator создаётся с нуля из собственных fictional fact records. Spans
append-only inclusive Unicode codepoints, `text==answer[start:end+1]`.
Все answer claims обязаны иметь вычисленное support status относительно
**своего subject и field**. Same answer + different context counterfactuals
проверяются как обязательные пары, не как случайная дополнительная augmentation.

Простой пропуск supported fact не положительная span-аннотация. В `omission`
arm разрешено только зарегистрированное удаление отрицания с ошибочной
**существующей** фразой; нулевые spans запрещены. `unknown` не превращается
в false. Any bounds/text/semantics/duplicate/isolation error — остановка,
не repair/clip/silent drop и не уменьшение count.

### Before-training sample admission

CI сохраняет **prediction-free blind packet** из96строк, stratified по
8domains×6arms×2support variants, и отдельный key. Выбор по SHA, не по удобству.
Проверяющий сначала оценивает document+answer без key, затем сопоставляются
support, все ошибочные фразы и границы. Source-bound review фиксирует ошибки,
uncertainty, тип reviewer и их решение. Same-assistant review не называется
человеческой/независимой accuracy или κ. Нулевые обнаруженные ошибки на sample
не доказывают zero semantic noise всего natural language distribution.
Любая систематическая ошибка renderer/семантики требует новой версии генератора
и нового зарегистрированного prep, старые raw outputs сохраняются.

`dataset-admission.json` пока **не существует**. Никакой trainer не должен
принимать только green structural QC вместо этого допуска.

## 2. Первый curriculum: small engineering → base final

Основной конечный learner — RuModernBERT-base token/span classifier, не frozen
features→GBM и не last-block CLS verifier. Дообучается encoder; context/question/
special/padding tokens masked−100, answer tokens binary CE/focal. Реальные
parameter/gradient changes и offline exported artifact проверяются fixtures
и source-bound CI. Small нужен для короткого диагностического цикла.

Первый CE recipe, proposed до throughput pilot:

1. 2 полных synthetic TRAIN epochs, effective batch16, 3000 optimizer steps
   **если** каждый pair даёт одно окно. Все реальные microbatches/windows/tokens
   считаются, caps на1024windows из старого stage1 здесь не переносятся.
2. 3 gold adaptation epochs по доступной fit-local части gold551, high-weight
   gold и заранее фиксированный synthetic replay; calibration/outer gold
   исключаются до любого sampler/statistics/fit.
3. Export dynamic-int8/ONNX и проверка real operator coverage, actual bytes,
   strict offline reload и quantized-quality delta на разрешённых OOF данных.
4. Calibration probability/decoding по непересекающемуся calibration set.

LRs, replay ratio, windows, epochs schedule, optimizer state/resume и exact
fit counts запечатываются отдельным numerical plan **до task-data training**
после corpus-free измерения compute. Текущий текст не даёт права незаметно
менять параметры уже начатого run. Focal/boundary/CRF вводятся по измеренному
OOF bottleneck с новой preregistration, не перебором по final VAL.

## 3. Honest nested ensemble

Сохраняется сильный lexical learner, но его inner training нельзя заменить
старыми scores, видевшими labels соответствующих folds. Source/document/
ancestor-connected components строятся до split, все контрфакты одного world
в одной группе. Метаданные генератора не могут попасть в features.

Предпочтительная схема первого sole-recipe цикла:5outer folds; внутри outer
TRAIN выделяется отдельная calibration C; по remaining A делается3inner OOF
encoder+lexical; meta fit только на inner OOF; refit обоих base learners
только на A; одинаковые base/meta дают C и outer predictions. Policy fit на C,
outer не выбирает cuts. Это20gold encoder fits **плюс** synthetic pretraining,
lexical/meta fits, finalfit и независимые refits — всё в fit ledger.
Точный DAG/partition identities ещё предстоит sealed-регистрации.

Никакой гарантии FPR из token-i.i.d. формулы для зависимых tokens одного
документа. Component CIs, все counts/violations, raw matrices и diagnostics
сохраняются; margin≤.35 — проверяемая outer цель, не договорённость переписать
realized FPR. Неудобные folds не удаляются. Если выбираются несколько recipes,
их выбор переносится внутрь inner loop либо selection optimism раскрывается.

## 4. Execution and evidence

Всё corpus/model/numerical выполнение — **manual CI** с exact head, attempt1,
явным scope, raw artifacts и receipts. Локально — source inspection/редактирование/
syntax; tiny authored fixtures выполняются отдельным CI, не на корпусе.
`training_registry.load_registry()` открывает TRAIN+VAL и для V7 development
не подходит. Новый TRAIN loader должен проверить конкретный утверждённый
canonical gold551 artifact, hashes, lineage и защищённые fingerprints, не
десериализуя VAL/held и не регенерируя старый registry.

Для GPU исследуем только законные реально доступные варианты. Free Colab
не self-hosted runner; Kaggle/Colab account/quota не подтверждены; AWS Studio Lab
закрыт для новых пользователей. Изучение сайта не устанавливает GPU access
и не отменяет CI-only политику. Не пересылаем gold на стороннюю площадку
без отдельно согласованного provenance/security/compute scope.

## 5. Freeze, speed, final VAL, следующий цикл

OOF selection → freeze всего inventory/config/decoder/calibration → реальные
model-mode speed gates → **одна финальная VAL (point+CI) на V7 iteration**.
Это не tuning loop и не разрешение снова открыть V6 VAL.

- VAL≥.45: подготовить held protocol. **Не выполнять held**, пока пользователь
  позднее явно не даст команду.
- VAL<.45: engineering diagnosis data/compute/loss/decoding/transfer, затем
  новый зарегистрированный DL цикл с сохранением отрицательного результата.

Никакого merge/runtime promotion/product release не разрешено. #25 остаётся
«ждёт permissions»: без403retry, tag/assets/publication или permission probing.

## Независимый исторический stage1

Существующий `47671179178@3f5bba46fa42d81ba65abc6c8d2b508138921f6b`
продолжается по прежней authority (candidate CE, six+six fits/refits).
Его нельзя перезапустить/repin под V7, назвать token-curriculum V7 или
использовать успешный job как доказательство aggregate F1. Старый local
finalizer остановлен, автоматический reporting dispatch не возобновляется.
Архивирование terminal evidence не является новым numerical experiment.
