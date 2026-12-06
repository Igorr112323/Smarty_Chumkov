<!-- SPDX-License-Identifier: MIT; original report/aggregate metadata: LICENSE-V7. -->
# V7 — короткие циклы данных и DL

## Фактические результаты

| Цикл / гипотеза | Синтетика TRAIN: создано | Синтетика: реально обучено, unique | Gold: реально использовано в DL | OOF SpanF1 | OOF tokenFPR | Статус |
|---|---:|---:|---:|---:|---:|---|
| Исходная генерация `small-ce-001` | **10 008** | 0 | 0 | — | — | CI SUCCESS; это данные, не качество модели |
| Расширение объёма для следующего сравнения | **20 016 всего** | 0 | 0 | — | — | CI SUCCESS; прежние10 008 + новые10 008, не дважды посчитанные20k |
| RuModernBERT-small, CE → gold/replay → threshold | 10 008 доступно | **0 пока** | **0 пока** | **ещё нет** | **ещё нет** | Код первого цикла подготовлен; обучение ещё не запускалось |
| Тот же DL + фиксированный lexical/DL 50:50 | те же данные | **0 пока** | **0 пока** | **ещё нет** | **ещё нет** | Отдельная OOF-строка после первого цикла; не обученный stacker |

`tokenFPR` — FP/(FP+TN) по контрактной токенизации, **не pairFPR**.
Ни ноль вместо неизвестного качества, ни infrastructure PASS в этой таблице
не являются результатом DL. Слабые и частичные результаты сохраняются.

### Генерация действительно выполнена

- [CI 47694268772, attempt1, SUCCESS](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47694268772),
  source `5a4796c8db9530443b20c3f0a7f48c2c27ec63af`.
- По job API шаг генерации: **2026-12-06 19:54:39–19:54:50 UTC**.
  Генератор измерил10.8335873s. Это временные метки самого CI.
- TRAIN **10 008**, отдельный synthetic-dev **1 008**; вместе918fact worlds,
  **6 885 spans**. Шесть arms: number, entity, contradiction, omission,
  invention, multi-error; на каждый arm есть same-answer/context-counterfactual
  supported control. Все12вариантов мира остаются в одной роли.
- Прошли structural/constructed-truth/Unicode-coordinate и source-isolation QC.
  Это **не** доказательство универсального semantic zero noise.
- Blind semantic-review packet: **96пар** в исходном CI artifact; проверка
  семантики ещё **не завершена**, research completion не заявляется и обучение
  от них больше не зависит. Synthetic-dev не является VAL.
- Исходные тексты/labels/model assets локально не загружались: получены только
  bot-authenticated SHA-framed aggregate и GitHub run/job/artifact metadata.

Доказательства: [агрегат](v7-evidence/learning-generation-10k.json),
[receipt](../../data/v7_learning_generation_receipt.json). Raw synthetic JSONL,
QC и review packet остаются в CI artifact `v7-synthetic-10k` (ID16006024152,
ZIP digest `abeb54b0a0d3c774d16430216e5d38f2e50465e70fefed50a2afb1eeefbc62ab`).
Генерация не повторяется при fit.

### Цель20k+ достигнута в генерации, но ещё не в обучении

[CI47696233637, attempt1, SUCCESS](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47696233637),
source `31197be21e852ef33e77406aac23c00af80f9cb2`: добавлены834новых
source worlds / **10 008TRAIN-пар**. Итого **20 016TRAIN-пар**, прежние
**1 008synthetic-dev** неизменны;1752worlds и13 140spans вместе с dev.
Исходный10 008-row byte prefix подтверждён SHA, а не пересоздан с иным split.
Original/dev/extension прошли общий QC и разделение источников.
Для новых данных создан ещё96-row blind packet; semantic review не завершён.

[Агрегат20k](v7-evidence/learning-generation-20k.json),
[receipt20k](../../data/v7_learning_extension_receipt.json).
Raw artifact `v7-synthetic-20k`, ID16006932890; TRAIN member120868367B,
SHA `898b503714df84f3a2ee2cfd7afb745dcb86e4fafa2ac2885d73c9c2cf9a5fba`.
Данные остались в CI. Исходные V7 synthetic TRAIN/dev были прочитаны **в CI**
для расширения; поле исходного aggregate `existing_corpora_opened=false`
означает отсутствие обращений к **non-V7** корпусам, не отсутствие чтения
первой синтетики. Это уточнение сохранено в receipt без изменения оригинала.

Первый CE-рецепт по-прежнему использует исходный10k-pool: последующее20k
обучение должно дать отдельную строку влияния объёма. Ни расширение, ни его
проверка не сбрасывают48-hour clock и не изображают уже выполненное обучение.

## Первый измеряемый рецепт

Пользователь принял прежнюю инфраструктуру и отменил ожидание полной
research/semantic-admission готовности. Нового admission/guard/protocol этапа
нет. Переиспользуются native token model, full-coverage windows/support-MIL,
fit engine, commit-boundary checkpoint и контрактный evaluator.

1. Только `deepvk/RuModernBERT-small` @
   `cdfe49388e1f5261c69e4b1c8c41fa9e60b9ebef`; genuine full-encoder token CE,
   CPU fp32/eager, ни frozen features→GBM, ни старые task/pilot weights.
2. Synthetic pretraining: весь retained pool10 008пар,1epoch, effective batch8;
   фиксированный бюджет обучения2часа. Если epoch не помещается, берётся
   **фактический committed prefix**, не «полный10k-fit». Unique/presentations,
   первый batch-intent UTC, windows, optimizer updates, raw token/label inputs,
   journal и checkpoint сохраняются. Никакого выбора checkpoint по gold/VAL.
3. Gold reference остаётся исходным **551pairs/213spans** из approved TRAIN
   artifact15981936605/run47636261727. Из ZIP читается только
   `registry/gold-qc.json`; его SHA/size/order/span contract не меняются.
   Старый reader использован напрямую с актуальной причиной доступа; obsolete
   research/admission controller не вызывается. VAL/held и соседние TRAIN
   packets не парсятся.
4. Label-blind5whole-source outer folds. Для каждого T: следующий fold=C,
   остальные3=A. Encoder и lexical/IDF обучаются **только на A**. В DL-фазе
   gold weight8 и replay10полных synthetic worlds (120пар),3mixed epochs,
   до30min на fold с честным prefix accounting. Class weight — только из fit.
5. Два заранее заданных arm: native token scores и **фиксированная** equal
   lexical/token смесь. Fresh lexical HGB/IDF fit-local; bundled learned
   lexical weights не открываются. Нет in-sample обученного meta-head.
   Прежний proposed5×3DAG сохраняется в raw artifact, но inner nodes в этом
   первом baseline **не исполняются и не выдаются за исполненные**. Обучаемый
   stacker потребует настоящих inner OOF на следующей измеряемой итерации.
6. Для каждого arm порог выбирается только на C при tokenFPR≤.35, включая
   явный all-empty endpoint. T не участвует в fit/weighting/calibration.
   Итог — raw seven-count matrices, все контрактные confusion matrices,
   отдельный pairFPR, source-component bootstrap CI (20 000draws).
   CI условны на уже обученных fits/выбранных C policies, не full refit bootstrap.
7. Если один fold технически не завершён, completed folds не теряются, но
   результат явно помечается **partial OOF** с реальными n и fold coverage,
   а не551-pair five-fold результатом. Техническая ошибка не становится F1=0
   и не затирается благоприятным повтором.

Первый OOF — baseline для следующей строки «гипотеза→результат», не финальный
winner. Далее отдельно измеряются CE/focal, decoder/head и объём данных
(цель20k+), без одновременной бесконтрольной смены всех knobs. Base — только
после устойчивого small recipe; speed — после выбора winner. Требования
**SpanF1≥.50 / tokenFPR≤.40**, inference assets≤530000000B и прежние
model-mode timers не ослаблены.

## Время запуска и закрытые данные

Пользователь указал первый старт **через48часов после старта генерации**.
Отсчёт от опубликованного CI step-start даёт:
**2026-12-08 19:54:39 UTC**. Это целевой dispatch time, не гарантия точного
optimizer-start: очередь Actions, установка зависимостей и provision занимают
дополнительное время. Фактический первый batch-intent будет в fit journal.

Train dispatch **ещё не выполнен**, первый optimizer batch ещё не был запущен.
Отложенный процесс **реально поставлен и наблюдался running**:
`v7-first-training-48h-aa90d6e9` (PID852931). Он ждёт указанный абсолютный UTC
и один раз вызывает manual workflow на текущей ветке с `stage=train`;
автоматических повторных dispatch нет. Состояние:
`out/v7-learning/delayed-start.json` (ignored, только metadata).

**Ограничение:** процесс работает только пока жива эта Arena-среда. Это не
внешний отказоустойчивый scheduler и не обещание гарантированного запуска
после пересоздания sandbox. Default-branch cron/permissions не менялись.
При утрате процесса ровно тот же запуск доступен вручную после целевого срока:

```sh
gh workflow run v7-pilot-log-diagnostic.yml --ref arena/a09b0669-smarty-chumkov -f stage=train
```

[CI47695943507](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47695943507)
на source `2d635ccb75776a446d677a241ff955e5c4148c62` проверил новый task driver
на tiny authored bytes/random ModernBERT и прежний byte reader: SUCCESS.
Это проверка кода, **не** запуск на gold551/pretrained data и не OOF-метрика.
Последующие изменения —20k-extension и вывод реальной OOF-таблицы в Actions
summary; fit/loss/window/calibration recipe не менялся. При завершении train
таблица фактических объёмов/SpanF1/tokenFPR появится также в OOF job summary.

VAL остаётся закрытым до выбора и freeze лучшей OOF-конфигурации, затем один
финальный VAL(point+CI) за фазу. Held требует отдельного дальнейшего указания.
Никакого merge, runtime promotion, release или изменения permissions hold #25.

## Права и происхождение

- Новая orchestration/test/workflow реализация, этот отчёт и aggregate metadata
  — оригинальная работа проекта, **MIT, `LICENSE-V7`**; сторонний код/текст в
  новые файлы не копировался. Это не пере-лицензирование старого репозитория.
- Pretrained model — отдельный **Apache-2.0 model-card grant** на pinned
  revision; exact inventory берётся из прежнего audited model spec. Лицензия
  нашего runner не заменяет лицензию модели, torch/transformers и их notices.
- Синтетика — прежний оригинальный fact-world generator, не сторонний corpus.
  Gold используется только в ранее разрешённом TRAIN scope. Ни MIT runner,
  ни model grant **не** дают нового разрешения на распространение gold или
  каких-либо третьесторонних текстов; raw datasets/weights в Git не добавляются.
