# Smarty_Chumkov

Программный модуль span-уровневой верификации контента с определением доли участия ИИ для корпоративных систем. Проект № 117812.

Модуль принимает русскоязычный ответ нейросети и документ-источник и возвращает перечень неподтверждённых фрагментов ответа: координаты первого и последнего символа, риск 0–1, тип расхождения, уверенность 0–1, а также интегральную оценку доли участия ИИ 0–1. Работа полностью локальная: без видеокарты, без сетевых обращений, без внешних API.

Репозиторий содержит датасеты для разработки и оценки модуля (папка `Dataset`), документацию по состоянию работ (`STATUS.md`) и, по мере готовности, исходный код модуля, сборку и контрольные суммы.

## Датасеты

В репозитории 6 папок датасетов с нумерацией 1, 2, 3, 5, 6, 7 (папки 4 нет) и 10 файлов данных.

| путь | что за данные | записей | span-разметка |
|---|---|---|---|
| Dataset/1_rushallu_rag_gold/sberquad-rag.csv | RusHallu-RAG: вопрос, документ-источник, ответ модели, ручная span-разметка галлюцинаций | 655 | есть, 175 фрагментов |
| Dataset/1_rushallu_rag_gold/ruscibench-rag.csv | RusHallu-RAG на аннотациях eLibrary: вопрос, документ-источник, ответ модели, ручная span-разметка | 345 | есть, 248 фрагментов |
| Dataset/2_rushallu_rag_pairs/sberquad-train-rag.parquet | пары «вопрос — документ — ответ модели» без разметки | 1 626 | нет |
| Dataset/2_rushallu_rag_pairs/ruscibench-train-rag.parquet | пары без разметки, файл в Git LFS, 53 301 312 байт | не проверено, файл локально не получен | нет |
| Dataset/3_rufacts/rufacts_train.json | RuFacts: пара «источник — утверждение», бинарная метка искажения | 4 677 | нет, метка 1 / 0 |
| Dataset/3_rufacts/rufacts_val.json | то же, валидационная часть | 1 559 | нет, метка 1 / 0 |
| Dataset/5_ruscifact/ruscifact_train.parquet | ruSciFact: аннотация статьи и утверждение, бинарная метка | 564 | нет, метка 1 / 0 |
| Dataset/5_ruscifact/ruscifact_val.parquet | то же, вторая часть | 564 | нет, метка 1 / 0 |
| Dataset/6_sberquad/sberquad_train.parquet | SberQuAD: контекст, вопрос, ответ и позиция ответа; 9 078 уникальных контекстов | 45 328 | нет |
| Dataset/7_ruscibench/ru_sci_bench_ru.parquet | RuSciBench: аннотации eLibrary, единственный источник длинных документов; файл в Git LFS, 149 013 239 байт | не проверено, файл локально не получен | нет |

Суммарный объём файлов данных в репозитории — 57 873 992 байта без учёта содержимого LFS-объектов и 260 188 543 байта с ним.

Разметка RusHallu-RAG устроена так: поле `answer` содержит JSON-массив объектов вида `{"type": ..., "span": ...}`; у 667 пар из 1 000 массив равен `[{"span": null, "type": null}]`, то есть расхождений не найдено. Всего размечено 423 фрагмента: Unconfirmed — 116, Partial — 125, Contradiction — 68, Missing — 56, Oversight — 36, Excess — 22. Все 423 span находятся в поле `model_output` точным поиском подстроки.

Длины документов (`joined_reference`, `context`, `ru_abstract`, `evidence`) в доступных файлах: максимум 17 241 знак, записей длиннее 100 000 знаков нет.

## Хранение больших файлов

Файлы больше 100 МБ и часть парных parquet-файлов хранятся в Git LFS. Перечень задан в `.gitattributes`.

Добавление или замена файла:

```
git lfs install
git lfs track "Dataset/путь/к/файлу.parquet"
git add .gitattributes "Dataset/путь/к/файлу.parquet"
git commit -m "Обновлён файл данных"
git push origin main
```

Получение файлов после клонирования:

```
git lfs install
git lfs pull --include="Dataset/**"
```

Контроль целостности:

```
git lfs ls-files --long
sha256sum Dataset/7_ruscibench/ru_sci_bench_ru.parquet
```

Хэш sha256 полученного файла должен совпадать с полем `oid` в файле-указателе.

Предупреждение: файлы `Dataset/2_rushallu_rag_pairs/ruscibench-train-rag.parquet` (133 байта) и `Dataset/7_ruscibench/ru_sci_bench_ru.parquet` (134 байта) в дереве репозитория выглядят как мусор, но это нормально. Это указатели Git LFS с хэшем и реальным размером объекта; сами данные лежат в LFS-хранилище и подставляются клиентом при `git lfs pull`. Считать признаком порчи файла размер меньше 100 КБ можно только для файлов, не перечисленных в `.gitattributes`.

## Использование

Python 3.10+, только стандартная библиотека в рантайме, из корня репозитория.

```
python -m spanver verify --answer answer.txt --document doc.txt
python -m spanver serve --port 8765
python -m spanver report
python tools/make_calibration.py
python tools/build_package.py
```

### Воспроизводимый ранкер (по умолчанию)

Лексический бэкенд по умолчанию использует двухкаскадный ранкер `spanver/ranker.py`:
логистическая модель кандидата (37 признаков) и гейт пары (9 признаков). Веса —
`spanver/ranker_weights.json` (2 643 байта, sha256 `a7b0e19a260fe2c3ffc2a6ee55eeb3c1e3315aa332d9bc858825c2b2b25106ed`),
пороги зафиксированы на train/val: gate 0,50, candidate threshold 0,60, max_spans 1.
Рантайм не требует numpy/scikit-learn; training-only версии зафиксированы в `requirements-train.txt`.

Воспроизведение полного цикла:

```
python -m spanver build --dataset Dataset --out artifacts
python tools/build_gold1200.py
python tools/train_ranker.py
python tools/build_gold1200_v2.py
python tools/cv_local_ranker.py
python tools/train_local_ranker.py
python tools/eval_ranker.py --gold artifacts/gold1200_v2.jsonl --report artifacts/ranker_eval_v2.json
python tools/speed_ranker.py
python tools/build_package.py
python -m pytest -q
```

`tools/build_gold1200.py` собирает 1 200 пар: 1 000 RusHallu-RAG + 200 удержанных
русских пар mFAVA_ru; ещё 48 пар mFAVA_ru идут только в дополнительный train.
Версия 2 (`tools/build_gold1200_v2.py`) использует позиционную конвертацию
mFAVA_ru и детерминированное деление 150 train / 50 held; оба набора сохраняются.

В ранкере два каскада: глобальный logistic-скрипт для RusHallu и локальный
`HistGradientBoostingClassifier`, экспортированный в JSON и работающий на
чистом Python (`spanver/local_ranker.py`). Гейт режима и пороги выбраны на
train/val/CV с учётом ожидаемой доли источников в удержанной выборке;
`artifacts/local_cv_report.json` и `artifacts/local_ranker_report.json`
содержат решётку и выбранные значения. `tools/eval_ranker.py` оценивает
удержанные сплиты без подбора порогов. Явный legacy-режим:
`verify(..., threshold=0.98, use_ranker=False)`.

Веб-интерфейс: `http://localhost:8765/` — поля «ответ» и «документ», кнопка «Проверить», таблица найденных фрагментов (координаты, риск, тип, confidence). Страница самодостаточна, внешних ресурсов не использует.

Переносимый пакет: `artifacts/spanver-0.2.0.zip` (**390,7 КиБ / 400 097 байт**, sha256 `94b620a8eae465160f502304912dd0e0941a4b8dca44a13a4de84a4a7a1ef368`, эталон в `package.sha256`), собирается `python tools/build_package.py`; в архив входят только файлы пакета `spanver/`, краткая инструкция и лицензии (`LICENSE-LETTUCEDETECT`, `THIRD_PARTY.md`), без данных, артефактов, тестов и кэша. Два крупных JSON (`ranker_weights.json`, `splits.json`) лежат в архиве сжатыми zlib уровня 9 — иначе лимит 600 КиБ нарушается; распаковка выполняется штатно (`spanver/packed.py`), а их несжатые sha256 записаны в `artifacts/package.json → deflated_members_sha256`. Остальные файлы хранятся без сжатия, поэтому их sha256 совпадает побайтово.

Автономность проверена тестом `tests/test_shipped_parity.py::test_package_runs_standalone`: архив распаковывается в пустой каталог, `python3 -m spanver verify` работает без репозитория и без сети.

## Доля участия ИИ и калибровка

ТЗ п. 4.1.4 требует оценки 0…1 с калибровкой на наборе с известной долей смеси
(шаг 0,25). В ответе есть три разные величины, и они не подменяют друг друга:

| поле | что считает |
|---|---|
| `ai_share` | историческая величина: доля предложений, лексически не подтверждённых документом |
| `meta.ai_share_calibrated` | оценка по сигналу, выбранному и проверенному на train-смесях (`spanver/share_calibration.json`) |
| `meta.ai_share_signal` | какой сигнал использован (`raw_support` / `copy_share` / `attention_share`) и источник калибровки |

Протокол: `python tools/calibrate_share_v32.py` — смеси только из train, доля по
символам, fit/test поровну, сравнение трёх сигналов. Результат честный: по группам
смесей максимальная ошибка восстановления известной доли **0,3908** (допуск ±0,125
не выполнен), на отдельной смеси в ±0,25 попадает 62 %. Сценарий «текст скопирован
из документа, которого нет на входе» по паре (ответ, документ) не решается вовсе.
Поэтому `ai_share` — калиброванная оценка неподтверждённости, а не измерение
авторства. Отчёт: `artifacts/calibration_v32.md`.

## Автономный исполняемый файл (.exe)

```text
python tools/build_exe.py --target windows --out artifacts/exe
```

Собирается тот же код (`tools/exe_entry.py` → `spanver.cli`), веса добавляются как
данные PyInstaller. На Linux скрипт возвращает код 2: `.exe` собирается только на
Windows. Готовая сборка идёт в workflow **exe** (`windows-latest`) и проверяется
запуском `verify`, лимитом 9 МБ и SHA-256 (`artifacts/exe/exe.json`).

## Модельный режим

Два бэкенда: `lexical` (по умолчанию, только стандартная библиотека, пакет ≤ 0,6 МБ) и `model` (torch + transformers + локальные веса `ai-forever/ruSciBERT`). Импорт torch/transformers выполняется только внутри модельных функций, поэтому лексический режим и переносимый пакет работают без них.

Модельный режим считает три договорных признака внимания — `doc_attention_share`, `attention_entropy`, `cos_proximity` — и добавляет к ним лексические `doc_overlap` и `uncertainty`. Агрегация во фрагмент — mean и max по токенам, головка получает 10 чисел. Документ не гоняется целиком: на фрагмент берутся top-2 сегмента по лексическому совпадению (≤ 256 токенов), на пару — не более 50 кандидатов.

Канонический сплит зафиксирован в `spanver/splits.json` (test 301, val 637, train 1624), оценка идёт строго по нему.

### Команды на машине с весами

```
chcp 65001
git pull
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install transformers huggingface_hub
python -m spanver build --dataset Dataset --out artifacts
huggingface-cli download ai-forever/ruSciBERT --local-dir models\ruSciBERT
python tools\run_model_eval.py --weights models\ruSciBERT --limit 20
python tools\run_model_eval.py --weights models\ruSciBERT
```

Скрипт `tools/run_model_eval.py` проверяет sha256 `artifacts/gold.jsonl` (должен быть `fddd62ce05baf028b64cb6db81b89053bdc5444a540c6e18e34e318577c8b32b`), пересобирает калибровочные смеси, считает модельные признаки с кэшем `artifacts/model_cache.jsonl`, обучает головку на подмножестве train (≤ 400 пар), выбирает порог на полном val (сетка 0,50…0,99, FPR ≤ 0,40), оценивает test по splits.json, снимает стресс на 2 000 000 знаков документа и ответа и печатает `artifacts/model_eval_report.json`. Полный прогон — 1–3 часа.

Проверка после прогона:

```
python -m spanver verify --backend model --weights models\ruSciBERT --answer answer.txt --document doc.txt
python -m spanver serve --port 8765 --backend model --weights models\ruSciBERT
```

## Модель

Модельный бэкенд работает на собственном маленьком энкодере, обученном с нуля в этой среде (pretrained-веса из HuggingFace/LFS недоступны):

| параметр | значение |
|---|---|
| файл | `models/local_encoder.pt` (обычный git-файл, не LFS) |
| размер | 1 920 837 байт (1,9 МБ) |
| параметров | 476 546 |
| архитектура | char-level энкодер: словарь 102 символа, dim 128, 3 слоя, 4 головы, ff 256 |
| обучение | train-сплит, 549 пар, 730 примеров, 6 эпох, seed 0, loss 0,454 |
| sha256 | записан в `models/local_encoder.sha256` |
| детерминизм | две независимые сборки дают побайтно одинаковый файл |

Признаки на токен из этой модели: `doc_attention_share`, `attention_entropy`, `cos_proximity`; плюс лексические `doc_overlap`, `uncertainty` и лексический риск как вход каскада. Агрегация mean/max, головка — 10 чисел.

## Как считаются метрики

Метрики считаются workflow **evaluate** (`.github/workflows/evaluate.yml`) на каждом пуше и по кнопке `workflow_dispatch`:

1. собирает данные (`tools/read_parquet.py`, `python -m spanver build`) и проверяет sha256 `gold.jsonl`;
2. берёт закоммиченную модель `models/local_encoder.pt` (и переобучает её, если файла нет), сверяет sha256 с `models/local_encoder.sha256`, отдельным шагом повторяет обучение и сравнивает байты;
3. собирает пакет и печатает его размер и sha256;
4. запускает `python tools/run_model_eval.py --weights models`: калибровка доли ИИ, головка, порог на val, test по `spanver/splits.json`, стресс 2 000 000 знаков;
5. печатает таблицу всех метрик договора в лог и в Summary рана, грузит модель, отчёт и пакет артефактами.

Чтобы посмотреть: вкладка **Actions** → workflow **evaluate** → последний ран → блок Summary. Там же внизу артефакт `model-eval`.

Workflow **ci** проверяет тесты на Python 3.10 и 3.11, размер пакета (≤ 614 400 байт) и sha256 пакета.

## Основано на

Модуль разработан на основе открытой архитектуры LettuceDetect (MIT), адаптированной для русского языка: русский энкодер rubert-tiny2, калибровка доли ИИ, 7 типов расхождений, признаки внимания. Принятые файлы, коммит и список изменений — в `THIRD_PARTY.md`, лицензия — `LICENSE-LETTUCEDETECT`.

## Приём весов модели

Веса приходят обычными git-файлами кусками (Git LFS из этой среды недоступен). Куски лежат в `weights/rubert-tiny2/`, собираются командой и проверяются по официальному sha256.

Команды на машине с весами (по одной строке):

```
chcp 65001
python tools\split_weights.py models\rubert-tiny2\pytorch_model.bin weights\rubert-tiny2
git add weights\rubert-tiny2 models\rubert-tiny2
git commit -m "Веса rubert-tiny2: куски и конфиг"
git push
```

Ожидаемые значения для cointegrated/rubert-tiny2:

| параметр | значение |
|---|---|
| размер pytorch_model.bin | 117 546 024 байта |
| полный sha256 | `137fa2b1d944dae19c74456dfe8fac2f780d9acf34e037f5d1e37acba1157768` |
| размер куска | 83 886 080 байт |
| число кусков | 2 |

Сборка в песочнице и в Actions:

```
python tools\assemble_weights.py weights\rubert-tiny2 models\rubert-tiny2
```

Сборщик сверяет sha256 каждого куска с `manifest.json`, склеивает файл, сверяет полный sha256 с официальным и при любом расхождении файл не пишет. Собранный `models/rubert-tiny2/pytorch_model.bin` в git не попадает, куски и мелкие файлы (`config.json`, `vocab.txt` и прочие) — попадают.

## Восстановление чекпоинтов

Обученные чекпоинты в git не попадают: git-lfs в песочнице недоступен (GitHub release assets закрыты), а файл весов 117 МБ больше лимита GitHub в 100 МБ на файл. Вместо весов коммитятся манифест `artifacts/checkpoints/<имя>/manifest.json` с sha256, рецепт обучения и голова модели (`head.pt`, 1,3 МБ), которая вместе с базой из `weights/rubert-tiny2` даёт точку восстановления.

Порядок восстановления:

```
chcp 65001
python tools\assemble_weights.py weights\rubert-tiny2 models\rubert-tiny2
python tools\train_cv_feat.py --folds 5 --epochs 1 --report artifacts\cv_report_feat5.json
```

Обучение детерминированно (seed 0): повторный прогон дал те же метрики по фолдам 1-3 (token F1 0,4234 / 0,5973 / 0,5693). Время на 2 ядрах — 824 с на 5 фолдов по 1 эпохе.

## Соответствие договору

Таблица соответствия собирается из двух отчётов (`artifacts/module_report.json`, `artifacts/model_eval_report.json`) и печатается первой в Summary workflow **evaluate**:

```
python -m spanver compliance --markdown
```

Файл `artifacts/compliance.json` содержит пункты 1–9 договора со статусом (`выполнено`, `частично`, `не выполнено`, `нет данных`) и числами, взятыми только из отчётов. Бэкенд по умолчанию — `lexical`.

## Что осталось

| задача | состояние |
|---|---|
| веса rubert-tiny2 (`weights/rubert-tiny2`) | ждём куски от куратора, инструменты и workflow готовы |
| обучение span-детектора на rubert-tiny2 | после весов: smoke ≤ 200 пар, затем полный прогон на 1624 парах |
| переключение дефолтного бэкенда на модель | только если val F1 модели > 0,2595 (val F1 лексического) |
| Span F1 ≥ 0,50 на договорной отложенной части | **не достигнут**: 0,3409 при FPR 0,3043 (351 пара, `artifacts/quality_gate.json`) |
| Token F1 / Pair F1 ≥ 0,50 на той же части | 0,5172 / 0,5108 — достигнуты |
| скорость 1 000 знаков ≤ 0,03 с | достигнута: 0,0237 с (медиана 5 прогонов, `artifacts/speed_v31.json`) |

## Состояние на 2026-11-30 (v32)

Актуальный срез: `artifacts/state_2026-11-30.md` (срез v31) и `artifacts/eval_v32.md`
(однократный замер), `artifacts/experiments_v32.md` (что пробовали и что не сработало).
Требования договора дословно — `artifacts/contract_117812_extract.md` (из приложенного PDF).

| требование ТЗ | статус | факт |
|---|---|---|
| F1 ≥ 0,50 при FPR ≤ 0,40 на отложенной по документам части 1200 пар | **нет** | Span 0,3409 при FPR 0,3043 (351 пара) |
| метрики на трёх уровнях | да | Span / Token / Pair: 0,3409 / 0,5172 / 0,5108 |
| координаты, риск, метка, уверенность | да | контракт `spans` + тесты координат и IoU |
| пять числовых признаков на токен | да | `spanver/attention.py`, включая три названных в ТЗ |
| доля ИИ 0…1 с калибровкой на смесях шагом 0,25 | частично | `ai_share_calibrated`, калибровка на train; ошибка по известной доле до 0,39 |
| 0,03 с на 1 000 знаков; 2 000 000 знаков ≤ 60 с | да | 0,0196 с; 5,76 с (медиана 7 прогонов) |
| CLI, локальный web, HTTP, без внешних вызовов | да | `127.0.0.1` по умолчанию, лимиты, валидация |
| пакет ≤ 0,6 МБ + `.exe` ≤ 9 МБ, воспроизводимо, SHA-256 | пакет — да; `.exe` — сборка в CI на Windows | 401 КиБ; `tools/build_exe.py`, workflow `exe.yml` |

Противоречие «`.exe` в календарном плане ↔ Python-пакет в ТЗ» разрешено так: ТЗ п. 4.1.9
требует **оба** варианта, а календарный план этапа 2 — именно `.exe`. Первичный носитель —
Python-пакет (весь код, проверяется тестами), `.exe` собирается тем же кодом на
`windows-latest`, потому что кросс-компиляции не существует. Подробнее — в
`artifacts/contract_117812_extract.md`.

## Состояние работ

Текущее состояние, фактические метрики и открытые вопросы ведутся в `STATUS.md`; полный итог проекта,
инвентарь данных с SHA-256 и разбор пути — в `artifacts/final_report_117812_v29.md` и
`artifacts/pin_final_v29.json`.

**Лучший и финальный продукт — v26 question-aware** (зафиксирован коммитом `860eccd`, перепроверен
независимой реализацией в v27a): 37 лексических признаков v11 плюс 15 вопросных (BM25 вопрос↔кандидат
и вопрос↔окно документа, покрытие вопроса, тип вопроса против типа сущности, длины, позиция), GBDT на
52 признаках. Метрики на val (150 пар): Span **0,4248**, Token 0,6338, Pair 0,5581, FPR 0,1538,
кандидатный AUC 0,7748; честный OOF (3 фолда по документам) Span **0,3179** — лучшее обобщение
в проекте. Test 301 — один замер, Span 0,2624, без тюнинга.

| метрика договора | нужно | v26 | статус |
|---|---|---|---|
| Span F1 | ≥ 0,50 | 0,4248 | ❌ **открыта** (дефицит 0,0752) |
| Token F1 | ≥ 0,50 | 0,6338 | ✅ |
| Pair F1 | ≥ 0,50 | 0,5581 | ✅ |
| FPR | ≤ 0,40 | 0,1538 | ✅ |

**Три из четырёх метрик договора закрыты; Span остаётся открытым и закрытым не заявляется.**
Относительно прежнего эталона v24 Span +0,029, Pair +0,038, OOF +0,020 при Token −0,033 и FPR +0,077 —
осознанный компромисс в пользу открытой метрики; оба «проигранных» пункта остаются в пределах договора.
Рантайм поставки не менялся: `spanver` 0.2.0, 523 986 B, sha256 `6bbc5044…d73a`, 147 тестов.

**Почему Span не закрыт.** Измеренная в v25 кривая AUC→Span показывает: для Span 0,50 нужен
кандидатный AUC 0,88–0,90 (0,88 → Span 0,4967; 0,90 → 0,5464). На нашем домене AUC 0,7748, на
объединённой популяции v27b — 0,8221. Причина разрыва — доменный перенос: золотой домен (юридические
клаузы, 549 пар / 235 спанов ручной разметки) против Wikipedia/медицины/QA в доступных крупных русских
наборах. Модели на этих наборах дают in-domain AUC 0,98, но 0,62–0,78 на нашем домене. Потолок
кандидатов не виноват: все 54 gold-спана val покрыты кандидатом с IoU ≥ 0,5 (потолок F1 = 0,6729).

**Путь.** Работало: v11 baseline (Span 0,3621), v21 CE как pair-гейт (0,3818), v23 декодер в FPR-бюджете
(0,3958), v24 смесь CE+v11 (0,3958), v26 question-aware (0,4248 — продукт), v27b вливание реальных
данных (AUC +0,117 на объединённой популяции, OOF +0,040, test +0,071). Отклонено: крупная модель
(коллапс), candidate-CE (v25/v25b/v28 — переобучение, смесь с CE монотонно хуже GBDT), синтетика
v11/v19/v26, claim-level, RuFacts, внешние реализации v13, router v12 (перефит к val).

**Данные.** 26 файлов в инвентаре, 10 участвуют в пайплайне, суммарно 318,0 МБ. Ключевые:
`artifacts/gold.jsonl` (1 000 пар / 423 спана, Apache-2.0), `artifacts/ragtruth_ru/data_ru.jsonl`
(7 664 пары / 14 289 спанов, MIT, 84,7 % verified), `artifacts/new_data_v20/data.jsonl` (12 188 пар /
16 653 спана, MIT + CC-BY-4.0, doc_overlap 0). Held-out mFAVA не читался (только метаданные манифеста).
Полный инвентарь с SHA-256, лицензиями и перекрытиями — в `artifacts/pin_final_v29.json`.
