<!-- SPDX-License-Identifier: MIT; original report/aggregate metadata: LICENSE-V7. -->
# V7 — короткие циклы данных и DL

## Фактические результаты

| Цикл / гипотеза | Синтетика TRAIN: создано | Синтетика: реально обучено, unique | Gold: реально использовано в DL | OOF SpanF1 | OOF tokenFPR | Статус |
|---|---:|---:|---:|---:|---:|---|
| Исходная генерация `small-ce-001` | **10 008** | 0 | 0 | — | — | CI SUCCESS; это данные, не качество модели |
| Расширение объёма для следующего сравнения | **20 016 всего** | 0 | 0 | — | — | CI SUCCESS; прежние10 008 + новые10 008, не дважды посчитанные20k |
| RuModernBERT-small, CE → gold/replay → threshold, исходный длинный fit | 10 008 доступно | ожидается aggregate | ожидается aggregate | **ещё нет** | **ещё нет** | Прямой CI47697645977 выполняется |
| CE, короткий prefix32synthetic/8gold updates на fold | 10 008-pool | **256** pretrain; **275** с replay | **45–48 unique/fold** | **0.002435** | **0.068824** | CI47698467058 SUCCESS; полное5-fold OOF, неполное обучение; **качество FAIL** |
| Тот же короткий DL + фиксированный lexical/DL50:50 | те же данные | те же256/275 | те же45–48/fold | **0.029412** | **0.354688** | Тот же CI; fresh lexical/IDF на A330–331пар/fold; **качество FAIL** |

`tokenFPR` — FP/(FP+TN) по контрактной токенизации, **не pairFPR**.
Ни ноль вместо неизвестного качества, ни infrastructure PASS в этой таблице
не являются результатом DL. Слабые и частичные результаты сохраняются.

### Первое фактическое OOF: короткое обучение,551пар/213spans

[CI47698467058, attempt1, SUCCESS](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47698467058)
на source `441d5096f08431a78e700746aa7747fd9080bee9` завершён по API
**2026-12-06T20:48:36Z**. OOF aggregate создан20:48:29.991349UTC.
Это первое измерение V7-задачи после принятой инфраструктуры, не новый
независимый test. Все5outer-folds завершились, evaluated551pairs/213spans;
ни один слабый fold не отброшен. **Оба arm не достигли SpanF1≥.50**;
PASS в CI означает сохранение результата, не прохождение quality contract.

| Гипотеза | OOF SpanF1 [conditional95%CI] | OOF tokenFPR [conditional95%CI] | pairFPR, другой metric |
|---|---:|---:|---:|
| Small CE, subword-threshold decoder | **.002435** [.000000;.006305] | **.068824** [.055960;.082401] | .384831 |
| Тот же DL + fixed lexical50:50 | **.029412** [.019795;.040585] | **.354688** [.301602;.406190] | .407303 |

Source-component bootstrap:20 000draws; интервалы **условны на данных fits и
выбранных C thresholds**, не учитывают full retraining/model-selection.
Для blend point tokenFPR ниже.40, но верхняя conditionalCI выше.40;
это не повод объявлять winner. Для DL низкий FPR сопровождается почти
нулевым span recall; FPR без качества не является успехом.

Реально использованный объём:

- Synthetic pretrain: **32committed updates,256unique/256presentations**,
  **29 680answer tokens**,256forward +256gradient-replay windows;
  measured training271.110376416s. Заданный полный schedule1251updates не
  закончен.10 008в pool использованы для fit-local class weighting, **не**
  для10k forward/backward. Pretrain не использовал gold labels.
- На update16реально выполнены accepted checkpoint save/load, restored
  cursor16и та же binding/signature; затем committed update32. Полное
  сохранение model/AdamW/scheduler/RNG/cursor; не сброс fit после checkpoint.
  Encoder blocks0/11и token head имеют изменившиеся probe hashes,
  все encoder/head параметры trainable. Это genuine encoder fit, не GBM
  поверх frozen features.
- Synthetic unique за весь цикл с gold replay: **275**, а не сумма pool10k
  с20k. Различие256→275 — новые replay pairs в gold fits.
- Gold551 — **reference/evaluation pool**, не551DL-пара в каждом fit.
  Fit-local A содержит330/331pair; весь A прочитан для class weighting и
  fresh lexical/IDF, но encoder forward/backward в этом prefix охватывает:

| Outer fold | A/C/T pairs | DL unique gold = gold presentations | Replay presentations | Optimizer updates | Полный mixed schedule |
|---|---:|---:|---:|---:|---|
|0|330/110/111|46|18|8|нет|
|1|331/110/110|48|16|8|нет|
|2|331/110/110|48|16|8|нет|
|3|331/110/110|45|19|8|нет|
|4|330/111/110|46|18|8|нет|

Unique gold разных folds здесь **не суммируется**: fit memberships
пересекаются по схемеA/C/T. Полное5-fold *evaluation* не превращает
недообученные модели в complete-training результат.

Контрактные raw confusion counts (без подмены pairFPR):

| Arm | Span TP/FP/FN | Token TP/FP/FN/TN |
|---|---:|---:|
| CE tokens | **2/1428/211** | **553/925/6843/12515** |
| CE + lexical50:50 | **37/2266/176** | **3890/4767/3506/8673** |

У token arm C-калибровка выбрала all-empty endpoint для folds0/3/4;
остальные thresholds.54/.44. Blend C thresholds по fold0..4:
.53/.59/.50/.49/.47. Выбор шёл только на C при tokenFPR≤.35,
не на outer T. Большое число коротких FP-spans и слабый span recall
мотивируют отдельную measured decoder/span-pooling гипотезу; это пока
**не доказанная причина** и не результат ещё не выполненного CRF/focal fit.

Исходные aggregates сохранены без изменения чисел:
[OOF](v7-evidence/learning-small-ce-prefix-001/OOF.json),
[pretrain](v7-evidence/learning-small-ce-prefix-001/pretrain.json),
[fold0](v7-evidence/learning-small-ce-prefix-001/outer-0.json),
[fold1](v7-evidence/learning-small-ce-prefix-001/outer-1.json),
[fold2](v7-evidence/learning-small-ce-prefix-001/outer-2.json),
[fold3](v7-evidence/learning-small-ce-prefix-001/outer-3.json),
[fold4](v7-evidence/learning-small-ce-prefix-001/outer-4.json),
[receipt с SHA/authenticated bot frames/jobs/artifacts](../../data/v7_learning_small_ce_prefix_001_receipt.json).

Raw seven-count matrices, row order, bootstrap weights, predictions и access
journal остаются в CI artifact **`v7-small-ce-prefix-001-OOF` ID16008826697**
(5 234 029B, ZIP SHA
`dc12d077bbb20548b6163dc0f8e6a27850008c9d9aa6300fb180be8eea85a1f1`).
Fit inputs/scores/checkpoints находятся в пяти `outer-*` и `pretrain`
artifacts, перечисленных в receipt. Размер training ZIP с optimizer states
**не** является размером inference assets и не доказывает speed/size gate.
Локально получены только aggregate/API metadata; task corpus/model/raw
matrices не скачивались и numerical execution здесь не выполнялся.

**Продолжение:** исходный длинный10k-pool CE cycle47697645977 остаётся
`in_progress` по последней API-проверке; consumption/OOF ещё не опубликованы,
не подставляются нули. Его не отменяют ради более удобного short результата.
20k-vs10k, focal-vsCE и decoder/CRF/span-pooling остаются отдельными
**неизмеренными** гипотезами. Lexical blend теперь имеет собственную честную
OOF-строку выше. Это не устойчивая small-рецептура: base/speed/VAL ещё не
запускаются. Семантическая проверка обоих96-row packets не завершена и не
объявляется выполненной вследствие успешного training CI.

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
проверка не являются выполненным обучением.48часов были дедлайном, а не ожиданием; ошибочная задержка отменена.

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

## Прямой запуск, отмена ошибочного таймера

**Исправление интерпретации:** +48часов — deadline «не позже», не время
ожидания. Отложенный процесс `v7-first-training-48h-aa90d6e9` остановлен
(`stop_process`: stopped), скрипт в ignored workspace отключён, metadata
помечена `cancelled_by_user_before_dispatch`. **Отложенных dispatch нет.**
Таймеров/cron/новых инфраструктурных этапов не добавляется.

Уже выполнены прямые manual-CI dispatch, attempt1:

- [47697645977](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47697645977),
  source `28415a7ee5626c0d69ff1f6d17c0ab654a8f8bb8`,
  создан по CI API2026-12-06T20:26:25Z: исходный longer small/CE cycle.
- [47698467058](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47698467058),
  source `441d5096f08431a78e700746aa7747fd9080bee9`,
  создан по CI API2026-12-06T20:34:23Z: отдельный short CE prefix — до32
  synthetic optimizer updates и до8gold/replay updates на outer fold.
  Это максимум256synthetic presentations и64mixed presentations/fold,
  **не** заявление обучения на всём10k. Реальные unique/presentations уже
  получены из committed fit report и OOF aggregate (таблица выше). Whole10k входит в исходный pool,
  full schedule и fit-local class weighting, но forward/backward охватывают
  только честно указанный prefix.

Длинный run не отменяется ради более удобной цифры. Оба результата, в том
числе слабые/нулевые, сохраняются как разные compute budgets. Short fit не
выдаётся за checkpoint длинного fit и не заменяет его evidence.

В task driver441d509 готовые `save_checkpoint`/`load_checkpoint` используются
на реальном committed boundary: новый optimizer/scheduler lifecycle, загрузка
полного model/AdamW/scheduler/RNG/cursor через authenticated manifest и
`weights_only=True`, затем следующий batch. Никакого нового engine/protocol.
Это same-runner continuation; переносимость между произвольными CICPU не
заявляется. В коротком цикле boundary16synthetic /4gold updates; факт
успешного восстановления synthetic pretrain уже подтверждён в
`checkpoint_continuations` (update16→32, aggregate выше). Fold job SUCCESS
подтверждает прохождение fit, но stripped fold-public aggregate не содержит
его resume journal; для самих gold fits checkpoint evidence остаётся в
raw fold artifacts. Отдельной загрузки/проверки этих journal локально не было.

Статус/identity прямых dispatch: [metadata](../../data/v7_learning_direct_runs.json).
OOF-таблица и counts выше заполнены только из фактического CI aggregate;
`running` длинного run не означает ни качество, ни даже подтверждённое
количество commits.
Первое полное5fold OOF из частично обученных fits не будет названо partial
OOF: incomplete *training* и missing *evaluation folds* — разные ограничения.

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
