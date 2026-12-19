<!-- SPDX-License-Identifier: MIT; original report/aggregate metadata: LICENSE-V7. -->
# V7 — короткие циклы данных и DL

> **Обновление: prerequisite gate закрыт реальными результатами.** Все6profiles завершили полное5-fold OOF, диагностика1008dev/FP/unrestricted/blends завершена SUCCESS. [Полный актуальный отчёт и выбор domain-gap ветки](v7-wave1-full-and-diagnosis.md). Ниже сохранена история предыдущих snapshots; формулировки «queued / частично / ещё нет scores» относятся к тому моменту, не к текущему статусу.


## Фактические результаты

**Новая численная часть wave1:** получено8authenticated fold reports;
[12строк partial OOF hypothesis→F1→FPR→counts](v7-wave1-partial.md).
CE×2/3epochs:4/5folds/440пар; CE×4/4epochs:2/5/220; focal×2/4epochs:2/5/221.
Полных новых5-fold OOF пока0. Subsets профилей различаются — победитель не выбран.
Это arithmetic на CI aggregate counts, не локальный прогон данных/моделей.


**Новое обязательное условие следующей wave:** сначала frozen CE737 на всех1008
synthetic-dev парах и FP/length + C-only **unrestricted maxSpanF1** диагностика.
Текущие шесть gold profiles продолжаются без перезапуска. Полный20k pretrain
на2–3epochs — только после этого результата, один общий artifact.
[Точный diagnostic protocol, lexical-heavy80/90/95% и статус stacking](v7-diagnostics.md).
Diagnostic CI[47718824366](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47718824366)
отправлен один раз на source3ced59e; authored-regression job **SUCCESS**,
1008dev +5gold evaluation jobs queued, новых mandatory diagnostic scores пока нет. Честный3inner-per-A stacking реализован отдельным
opt-in, не исполнялся и защищён completion gate; исходные6profiles не изменены.

GBM reference закреплён по [архивному report](stage1-evidence/tradeoff.json),
`disjoint_policy_outer_points["0.35"]`: **SpanF1.371560 / tokenFPR.376339**,
span81/142/132, token4298/5058/3098/8382. Это historical **stack_gbm** на том же
ordered gold551, но с другой fold/procedure и chosen-family uncertainty;
reference рядом **не означает paired causal comparison**. Новый lexical
projection его не подменяет. Historical model/policy остаются нетронутыми.

**Первое реальное число кампании получено:** длинный CE47697645977,
все5folds,551pairs/213spans. Toy ниже — только проверка конвейера, **не оценка
парадигмы**. Новое указание пользователя снимает ожидание длинного run и
лимит «одна итерация в день»: теперь параллельные волны по3–6профилей.

| Цикл / гипотеза | Синтетика TRAIN: создано | Синтетика: реально обучено, unique | Gold: реально использовано в DL | OOF SpanF1 | GBM historical F1 | OOF tokenFPR | GBM historical FPR | Статус |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Исходная генерация `small-ce-001` | **10 008** | 0 | 0 | — | .371560† | — | .376339† | CI SUCCESS; это данные, не качество модели |
| Расширение объёма для следующего сравнения | **20 016 всего** | 0 | 0 | — | .371560† | — | .376339† | CI SUCCESS; прежние10 008 + новые10 008, не дважды посчитанные20k |
| Длинный CE tokens, первое реальное OOF | 10 008-pool | **5896** pretrain; **5945** с replay | **330–331unique/fold** | **0.027386** | **.371560** | **0.340997** | **.376339** | CI47697645977 SUCCESS; Span TP/FP/FN **33/2164/180** |
| Длинный CE + lexical50:50 | тот же10k-pool | те же5896/5945 | те же330–331/fold | **0.051068** | **.371560** | **0.358408** | **.376339** | Тот же CI; Span TP/FP/FN **49/1657/164** |
| **TOY — не оценка парадигмы**: CE, prefix32synthetic/8gold updates на fold | 10 008-pool | **256** pretrain; **275** с replay | **45–48 unique/fold** | **0.002435** | **.371560** | **0.068824** | **.376339** | CI47698467058 SUCCESS; полное5-fold OOF,256-pair fit; **конвейерное число, не вывод о парадигме** |
| **TOY — не оценка парадигмы**: тот же DL + lexical/DL50:50 | те же данные | те же256/275 | те же45–48/fold | **0.029412** | **.371560** | **0.354688** | **.376339** | Тот же CI; fresh lexical/IDF на A330–331пар/fold; **конвейерное число, не вывод о парадигме** |

†Генерация не имеет model score; GBM показан только как historical gold anchor.

`tokenFPR` — FP/(FP+TN) по контрактной токенизации, **не pairFPR**.
Ни ноль вместо неизвестного качества, ни infrastructure PASS в этой таблице
не являются результатом DL. Слабые и частичные результаты сохраняются.

### Длинный CE — факт OOF, без интерпретации «рано/поздно»

[Run47697645977](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47697645977),
attempt1, source `28415a7ee5626c0d69ff1f6d17c0ab654a8f8bb8`, SUCCESS.
По API создан2026-12-06T20:26:25Z, завершён23:03:58Z: **2h37m33s**;
ETA сейчас0 — запуск закончен, горизонт больше суток не подтвердился.
Законченный numerical track не обрезается и не перезапускается.
ZIP job logs в этой среде вернулEOF; значения ниже получены не из
выдуманного live-log, а из authenticated CI fit/OOF aggregates и API metadata.

| Гипотеза | SpanF1 [conditional95%CI] | GBM historical F1 | tokenFPR [conditional95%CI] | GBM historical FPR | Span TP/FP/FN | Token TP/FP/FN/TN |
|---|---:|---:|---:|---:|---:|---:|
| CE tokens | **.027386** [.016575;.039707] | **.371560** | **.340997** [.291947;.388492] | **.376339** | **33/2164/180** | **4026/4583/3370/8857** |
| CE + fixed lexical50:50 | **.051068** [.034969;.069705] | **.371560** | **.358408** [.304365;.410900] | **.376339** | **49/1657/164** | **4277/4817/3119/8623** |

Отдельный pairFPR: tokens.407303, blend.348315; это **не** tokenFPR.
Полное5-fold OOF,551pairs/213spans. Synthetic pretrain: **737updates,
5896unique/presentations**, training7204.998307099s, complete_schedule=false.
Полный10k-epoch этим не объявляется. Cycle synthetic union с replay5945.

| Fold | A/C/T | Gold unique | Gold presentations | Replay presentations | Updates | Complete gold/replay schedule |
|---|---|---:|---:|---:|---:|---|
|0|330/110/111|330|848|292|144|нет|
|1|331/110/110|331|993|360|171|да|
|2|331/110/110|331|990|360|170|нет|
|3|331/110/110|331|993|360|171|да|
|4|330/111/110|330|867|305|148|нет|

[OOF aggregate](v7-evidence/learning-small-ce-001/OOF.json),
[synthetic pretrain](v7-evidence/learning-small-ce-001/pretrain.json),
[receipt:7authenticated aggregates, jobs, raw artifact IDs/SHA](../../data/v7_learning_small_ce_001_receipt.json).
Raw matrices/weights/predictions остаются в CI OOF artifact16014526990.
CI условны на fits/C-calibration,20k source-component bootstrap draws;
VAL/held закрыты, speed/assets gates этим не измерены.

### Параллельная wave1: общий synthetic CE737, шесть gold-профилей

Следующий API snapshot:20outer jobs in_progress,3queued,7terminal SUCCESS;
при этом8numeric fold reports уже опубликованы (один report до terminal upload
status). На готовых folds gold schedules **действительно полные3/4epochs**,
не предположение из настройки. [Все12partial arms и8fit count rows](v7-wave1-partial.md);
raw T/C matrices остаются в CI. Ни один текущий профиль не перезапускался.


Принято новое указание: **нет последовательного ожидания и лимита1/day**.
Существующий synthetic-only artifact **16013445383**,
`v7-small-ce-001-pretrain`, run47697645977, используется один раз обученным,
без шести новых synthetic fits. [Source reference](../../data/v7_learning_shared_pretrain_001.json)
связывает run/SHA/attempt/artifact digest, canonical report и точный model SHA
`e7ed9827b402fdd870a5c23e0a9d19494d3bd471a6f518d87d22223253bab65e`.
Gold labels при synthetic fit не использовались; весь gold551 был исключён
из синтетики по source isolation. Каждый consumer повторно проверяет точный
registry/source и скачивает модель **только в CI**.

Первая волна — **6из12factorial cells**, не заявление полного12-cell grid:

| Профиль | Gold loss | Gold weight | Declared epochs | Direct CI run, attempt1 |
|---|---|---:|---:|---|
| `wave1-ce-w2-e3` |CE|×2|3|[47715996293](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47715996293)|
| `wave1-ce-w2-e4` |CE|×2|4|[47715996347](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47715996347)|
| `wave1-ce-w2-e5` |CE|×2|5|[47715996454](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47715996454)|
| `wave1-ce-w4-e4` |CE|×4|4|[47715996786](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47715996786)|
| `wave1-focal-w2-e4` |focalγ2|×2|4|[47715996248](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47715996248)|
| `wave1-focal-w4-e4` |focalγ2|×4|4|[47715996519](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47715996519)|

Все6dispatch приняты API **2026-12-06T23:24:10Z**, один и тот же source
`17bf6e9b6483cbed808fa888ff7619017d0a0704`. **Все6reuse jobs завершились
SUCCESS**, включая существующий authored task-regression step. Authenticated
reuse aggregates каждого профиля подтверждают **0новых synthetic-updates**,
общие737updates/5896unique из source artifact. Это не шесть новых pretrain.

На следующем наблюдении: **30outer jobs, из них20in_progress /10queued**.
В13jobs уже активен A-only gold/replay fit + C calibration/T prediction step;
ещё5устанавливали dependencies,2скачивали shared artifact. Это API-наблюдение,
не утверждение о завершённых batches или о гарантированной платформенной квоте.
Два профиля временно queued из-за доступности runners, не из-за зависимости
от длинного CE. Никакого искусственного ожидания между профилями нет.
[Run/job metadata +6authenticated reuse reports](../../data/v7_learning_parallel_wave_001.json).
OOF и actual gold counts новых профилей пока неизвестны, не подставлены нули.


Это four-cell CE/focal×weight contrast на4epochs плюс CE×2curve3/4/5epochs.
**Focal здесь — только gold/replay loss**, не новый focal-synthetic pretrain.
Каждый профиль — отдельный manual CI run, до5изолированных outer jobs,
у каждого свои A/C/T, access journal, свежий gold optimizer и C-policy.
Артефакт общего pretrain — не перенос AdamW/RNG между разными CPU для resume.
Существующие проверки checkpoint/resume gold fit не отменены.

Полные gold epochs без8-update/time-prefix cap; batch8, окна1024/full coverage
не уменьшались: завершённый длинный cycle уже занял часы, а не сутки.
Lexical обязателен; raw/calibrated DL и blend дают по4OOF-arm на профиль.
Никаких новых infrastructure/admission stages. Регрессии встроены в прежний
pretrain step; для wave1 этот step проверяет общий артефакт, **не переобучает** его.
Скорость волны ограничивается фактическими доступными Actions runners;
queued не выдаётся за работающий CPU. Все6runIDs уже записаны выше;
наблюдаемая job concurrency и SpanF1/tokenFPR/counts дополняются по факту.
Ритм — каждая завершённая волна→таблица, дневной отчёт→новые численные строки.
20k-pool comparison требует другого pretrain и не маскируется этими10k lanes.
Semantic review обоих96-row packets по-прежнему не завершён; утверждения
«clean/zero-noise» из готовности структурного QC не следуют.

### TOY OOF — конвейер, не оценка парадигмы:551пар/213spans

[CI47698467058, attempt1, SUCCESS](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47698467058)
на source `441d5096f08431a78e700746aa7747fd9080bee9` завершён по API
**2026-12-06T20:48:36Z**. OOF aggregate создан20:48:29.991349UTC.
Это **toy-проверка конвейера на256обучающих synthetic-парах, НЕ оценка
парадигмы и НЕ первое реальное число кампании**, не новый независимый test. Все5outer-folds завершились, evaluated551pairs/213spans;
ни один слабый fold не отброшен. **Оба arm не достигли SpanF1≥.50**;
PASS в CI означает сохранение результата, не прохождение quality contract.

| Гипотеза | OOF SpanF1 [conditional95%CI] | GBM historical F1 | OOF tokenFPR [conditional95%CI] | GBM historical FPR | pairFPR, другой metric |
|---|---:|---:|---:|---:|---:|
| **TOY, не парадигма** — Small CE, subword-threshold decoder | **.002435** [.000000;.006305] | .371560 | **.068824** [.055960;.082401] | .376339 | .384831 |
| **TOY, не парадигма** — тот же DL + fixed lexical50:50 | **.029412** [.019795;.040585] | .371560 | **.354688** [.301602;.406190] | .376339 | .407303 |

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
| **TOY, не парадигма** — CE tokens | **2/1428/211** | **553/925/6843/12515** |
| **TOY, не парадигма** — CE + lexical50:50 | **37/2266/176** | **3890/4767/3506/8673** |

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

**Обновление:** длинный cycle47697645977 завершён; его фактические
OOF/counts приведены выше. Toy не заменяет этот baseline.
20k-vs10k, focal-vsCE и decoder/CRF/span-pooling остаются отдельными
**неизмеренными** гипотезами. Lexical blend теперь имеет собственную честную
OOF-строку выше. Toy не оценивает парадигму; устойчивый small recipe пока не выбран,
base/speed/VAL не запускаются. Семантическая проверка обоих96-row packets не завершена и не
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

## История подготовки386bac8 — ограничение «без запусков» отменено для wave1

Следующий раздел описывает прежнюю подготовку на386bac8, а не актуальное
ограничение: пользователь теперь разрешил конкурентные wave1 dispatch.
Длинный47697645977 уже завершён и остаётся первым реальным числом кампании;
его исходный SHA28415a7и evidence не меняются. Cron/таймер не создан.
При появлении aggregate длинного цикла добавляется фактическая строка
**гипотеза → OOF SpanF1 → tokenFPR → counts**, без интерпретаций «рано/поздно».
Counts включают spanTP/FP/FN, tokenTP/FP/FN/TN, OOF n/fold coverage,
actual synthetic unique/presentations/updates и gold/replay counts по fold.
Generated pool и реально обученный объём по-прежнему разные колонки.

### Ручные профили следующих измерений

Определения: [recipes](../../tools/v7_learning_recipes.py), исполнение —
прежний [task driver](../../tools/v7_learning.py) и тот же manual-only workflow.
Это варианты для будущего явного выбора, **не расписание и не автозапуск**.
Все строки ниже **подготовлены кодом, ещё не измерены**:

| Профиль / гипотеза | Synthetic TRAIN pool | Loss | Gold epochs / relative weight | OOF SpanF1 / tokenFPR / counts |
|---|---:|---|---|---|
| `small-ce-10k-gold4e-w2` — matched control |10 008|CE,γ0|4 /×2 +replay|— /— /не запускался|
| `small-ce-20k-gold4e-w2` — объём против matched10k |20 016|CE,γ0|4 /×2 +replay|— /— /не запускался|
| `small-focal-10k-gold4e-w2` — focal против matchedCE |10 008|focal,γ2|4 /×2 +replay|— /— /не запускался|
| `small-ce-10k-gold4e-w4` — gold×4 против×2 |10 008|CE,γ0|4 /×4 +replay|— /— /не запускался|
| `small-ce-10k-gold3e-w2` — epoch ablation |10 008|CE,γ0|3 /×2 +replay|— /— /не запускался|
| `small-ce-10k-gold5e-w2` — epoch ablation |10 008|CE,γ0|5 /×2 +replay|— /— /не запускался|

Matched10k control — **ещё одна численная DL-итерация, не infrastructure этап**:
сравнивать20k/4epochs/×2 с длинным10k/3epochs/×8 как «чистый эффект объёма»
нельзя. После длинного сначала будет эта общая точка сравнения; затем20k,
focal и×4 меняют ровно соответствующий knob. Optional3/5-epoch ablations
готовы отдельно, а не смешаны с эффектом объёма/loss/веса.

- У подготовленных профилей **нет32/8update caps** и внутренних wall-time
  prefix stops: synthetic1полная declared epoch, gold3/4/5полных declared
  mixed epochs. Существующие CI job ceilings дают до360min pretrain и330min
  outer job; это не измеренное время и не обещание завершения. При timeout
  или ошибке нельзя объявлять full epoch/нулевое качество: сохраняется только
  реально завершённое evidence. Accepted checkpoint save/load остаётся
  прежним; новой инфраструктуры, нового допуска или исследования перед fit нет.
- Class weighting — fit-local positive/negative answer-token mass, clip1..20.
  Для focal этот же rule,γ2вместо0, а не замена модели frozen features.
  Focal и class weights не выдаются за гарантированную probability calibration.
- **Gold count:** ≈440–441 — outer-train до выделения C. В принятой A/C/T
  схеме **A330–331, C110–111, T110–111**; в encoder/lexical/IDF fit входит
  только A. C не возвращается в обучение после калибровки. Прежний proposed
  inner DAG не объявляется исполненным.440DL-fit пар с независимым C этим
  кодом не заявляются. На A330–331 +120replay-pairs запланировано
  171/228/285effective-batch updates для3/4/5эпох, **не восемь**;
  это план, не измеренные counts. Actual unique/presentations/completed epochs
  публикуются отдельно по каждому fold, а не предполагаются по конфигу.
- Replay сохраняет прежние10label-blind synthetic worlds; его относительный
  вес1. Gold×2/×4 применяется в mixed effective batches, не как множитель,
  сокращающийся внутри отдельного gold-only normalized loss.
- 20k читается из уже существующего artifact16006932890, exact member
  `synthetic_train_20016.jsonl`, pinned receipt/SHA. Исходные10k и dev не
  пересоздаются, их evidence не переписывается. Подготовка не открывала raw
  corpus/models локально и не скачивала новый payload.

### DL-decoder: min-length / merge / pooling, выбор только на C

[Новый оригинальный decoder](../../spanver/v7_decoding.py) подключён к task
fold, но ещё **не запускался** на task predictions. Raw decoder сохранён как
отдельная контрольная строка. На одних и тех же обученных emissions каждый
prepared profile измеряет четыре arm: raw DL; raw fixed lexical50:50;
C-calibrated decoder DL; такой же decoder с fixed lexical50:50.
Дополнительных encoder fits ради декодера нет.

C-grid заранее ограничен12configurations:

- pooling: исходные subwords либо character-weighted word mean по
  контрактным `\S+`-токенам; перекрывающиеся byte-fallback offsets сначала
  объединяются max, координаты не нормализуются;
- min span length: **1/2/3контрактных токена** после merge. Вариант1обязателен:
  короткая числовая/именная ошибка не должна исчезнуть по жёсткому правилу;
- gap merge:0либо максимум1отрицательный промежуточный token. Дополнительный
  merge не пересекает sentence/line barriers; включённый gap считается в FPR,
  а не исчезает из evaluator. Базовые уже смежные positive runs не меняются.

Общий threshold0..1с шагом.01; вместе с12configs и одним all-empty endpoint
**1213C-политик**. Joint choice: maxCSpanF1 при CtokenFPR≤.35,
далее minFPR, явный empty при нулевой ничьей, порядок заранее заданных
configs и более высокий threshold. После выбора policy заморожена для T.
Raw seven-count C-matrices и index-aligned policy-grid сохраняются в CI;
outer OOF matrices/CI остаются прежними. Ничто не подбирается по outer labels.

**Per-type thresholds пока не симулируются:** у нынешнего two-logit encoder
есть только P(error), не P(type). Тип goldC/T не используется для маршрута
предсказания. Реальная type-head потребует отдельной fit-local обученной
гипотезы; CRF также не выдаётся за реализованный/обученный этим postprocessing.
FP-fragmentation toy мотивирует эту проверку, но не определяет её итог.

**Lexical обязателен в финальном ансамбле.** Fresh lexical/IDF fit только на A;
никаких bundled learned weights. Pure DL arms остаются диагностикой, а не
правом выбрать финальную систему без lexical. Обучаемый meta/stacker здесь
не появился; calibrated fixed50:50 не называется learned stacking.

### Ритм и состояние проверки

Прежний ритм «одна итерация в день» **отменён новым указанием**; теперь
конкурентные волны по3–6профилей с отдельными OOF-строками;
таблица фактов растёт, слабые числа/частичные покрытия остаются. Это рабочий
ритм кампании, не автоматический scheduler. В386bac8запусков не было; новая wave1 запускается прямыми manual dispatch,
не таймером и не из отложенного фонового скрипта.
CI/provenance/raw matrices сохраняются. VAL один раз по фазе после freeze,
held закрыт; base после устойчивого small, speed после winner.

На386bac8добавлены authored-only regression tests для decoder, C-grid,
exact20k member, A/C/T, contrasts, epochs и CE/focal driver. На том срезе
тесты **ещё не запускались**: поручение было подготовить код без запусков.
Теперь эти task tests исполняются в wave1 CI; локального numerical запуска
не было, итог тестов не утверждается до получения CI evidence. Сделаны только Python AST/YAML/source
и report/metadata проверки; прежний toy CI PASS не распространяется на новые
правки. Проверка этих task tests встроена в существующий pretrain step
будущей разрешённой итерации, нового CI/admission stage нет.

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

Первый **длинный** CE OOF — первое реальное число кампании и baseline для
следующей строки «гипотеза→результат», не финальный winner. Toy — только
конвейерная проверка, не оценка парадигмы. Далее отдельно измеряются CE/focal, decoder/head и объём данных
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
числа длинного run взяты из его terminal authenticated aggregate,
не из одного статуса Actions.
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
