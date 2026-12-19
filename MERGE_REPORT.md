# Smarty_Chumkov · Опись слияния в main

**Итог 0.2.3.** [Единственный замер на 351 отложенной паре](docs/reports/release37/README.md) дал SpanF1 0,2386, TokenF1 0,4166, AnswerF1 0,6163. FPR ответов 0,4541. Требования по качеству, скорости на всех коротких входах и реестру не закрыты. [Проверка сохранённых счётчиков](docs/reports/release37/REPRODUCE.md) выполняется без доступа к набору. Далее приведены более ранние результаты.

[Новые измерения и выпуск 0.2.2](docs/reports/release36/README.md) приведены отдельно. Ниже сохранена историческая опись слияния.

В `main` включена ветка `arena/a09b0669-smarty-chumkov`. [Коммит слияния f6d4b9d2](https://github.com/Igorr112323/Smarty_Chumkov/commit/f6d4b9d2e53e2e090f7eb5c4b2d50ff79ee18f11) сохраняет историю обеих веток. Конфликтов не было. Дерево файлов [совпадает с исходной вершиной arena](https://github.com/Igorr112323/Smarty_Chumkov/compare/800ae8dee7f849fe936656cabfc2877b3eece76b...f6d4b9d2e53e2e090f7eb5c4b2d50ff79ee18f11). После слияния отдельным коммитом добавлена только эта опись. Новых экспериментов, изменений кода, весов и данных при закрытии не было.

**Главный результат.** SpanF1 составил **0,5000** на исторических пяти фолдах. Тот же вариант при смене калибровки дал **0,4678**. У варианта `inside`, сохранившего все верные выделения серии 25, получено **0,4893 / 0,4762**. Повторное достижение порога 0,50 не подтверждено. Оценка на held не проводилась.

## 1. Что было и что стало

В описи разделены две точки отсчёта. Старый [main b3b97f41](https://github.com/Igorr112323/Smarty_Chumkov/tree/b3b97f418e701d1f9d0d1936b5af7ed2779bc6d8) содержал 622 файла. К началу работ в [рабочей ветке 9332f6c3](https://github.com/Igorr112323/Smarty_Chumkov/tree/9332f6c3bd75d9d6ca9753873fcba393c30d61d1) уже было 2 575 файлов, в том числе отчёты P11–P58. За [следующие 144 коммита](https://github.com/Igorr112323/Smarty_Chumkov/compare/9332f6c3bd75d9d6ca9753873fcba393c30d61d1...800ae8dee7f849fe936656cabfc2877b3eece76b) добавлено **640** файлов и изменено **8**, удалений нет. В [итоговой ветке 800ae8de](https://github.com/Igorr112323/Smarty_Chumkov/tree/800ae8dee7f849fe936656cabfc2877b3eece76b) 3 215 файлов, вместе с `MERGE_REPORT.md` в main — 3 216.

| Существовало до работ | Добавлено или изменено в ходе работ |
|---|---|
| [`spanver/`](spanver/) · 109 файлов. Входы `cli.py`, `api.py`, проверка в `module.py`, модель в `model_score.py`, обновление в `update.py` | 92 новых модуля, среди них `spanver/compact_claims.py`, `spanver/cross23_snap.py`, `spanver/shape25_policy.py`, `spanver/veto28_policy.py`, `spanver/probe32_policy.py` и `spanver/tail33_policy.py`. Изменён `spanver/ensemble.py`. Всего 201 файл |
| [`tools/`](tools/) · 451 файл, включая `tools/build_package.py`, `tools/freeze_data.py` и `tools/assemble_weights.py` | 311 новых файлов с подготовкой данных, оценкой и запуском моделей. В частности, `tools/prepare_delivery.py`, `tools/compact_predict.py`, `tools/cross23_predict.py`, `tools/cross23_replay.py`, `tools/probe32_measure.py`, `tools/tail33_measure.py`. Изменён `tools/ci_policy.py`. Всего 762 файла |
| [`tests/`](tests/) · 221 файл | Добавлены `tests/test_extent.py`, `tests/test_measurement_delivery.py`, `tests/test_veto28.py`, `tests/test_probe32.py`, `tests/test_tail33.py`. Изменены `tests/test_model_head_binding.py`, `tests/test_model_runtime_cache.py`, `tests/test_unit_data_guard.py`. Всего 226 файлов |
| [`Dataset/`](Dataset/) · 20 файлов с RusHallu, RuFacts, RuSciFact, SberQuAD, RuSciBench, RAGTruth и mFAVA. [`artifacts/`](artifacts/) · 320 файлов, включая `gold.jsonl`, `gold1200.jsonl`, `gold1200_v2.jsonl`, `gold1200_v3.jsonl`, `gold_v3.jsonl` | Обе папки сохранены. Для дополнительных данных добавлены `tools/mass_source.py`, `tools/mass_annotate.py`, `tools/mass_qc.py`, `tools/mass_restore.py`, `tools/cross23_data.py`, [описание 2 200 новых пар](docs/reports/measurement-117812/19-data.md) и [реестр источников](docs/reports/measurement-117812/20-sources.md). Тексты этих 2 200 пар находятся в локальном `outputs/Smarty-2200.zip` |
| [`data/`](data/) · 268 файлов с манифестами, протоколами и служебными данными. В корне — `.gitattributes` и другие настройки | Изменены `data/ci_metrics_inputs.json`, `data/ci_test_ownership.json` и `.gitattributes`. В `.github/` за этот этап изменений нет |
| [`models/`](models/) · 7 файлов. [`weights/`](weights/) · 8 файлов. Уже существовали `models/local_encoder.pt`, токенизатор и две части весов RuBERT | Эти каталоги сохранены. Добавлены `tools/compact_claims.json`, `tools/claim-models.json.gz` и настройки исследовательских моделей. Крупные внешние веса хранятся локально |
| [`docs/`](docs/) · 1 054 файла. Ранние результаты в [P11](docs/reports/p11-teacher-results.md) и [P58](docs/reports/p58-final.md) | Добавлено 215 файлов в [`docs/reports/measurement-117812/`](docs/reports/measurement-117812/), включая протоколы, отчёты, исходные счётчики, координаты и CSV. Всего 1 269 файлов |
| Существовали `artifacts/spanver-0.2.0.zip` и `package.sha256` | Отдельная поставка в [`delivery117812/`](delivery117812/) · 17 новых файлов, в том числе [новый ZIP](delivery117812/artifacts/spanver-0.2.0.zip), [его контрольная сумма](delivery117812/package.sha256), изменённые версии CLI и API, тесты и сборочные скрипты |

**Относительно прежнего main.** Из 622 путей 575 сохранились в прежнем виде, у 42 изменилось содержимое, ещё 5 файлов перенесены из `.github/workflows/` в [`docs/legacy_workflows/`](docs/legacy_workflows/) с теми же Git-объектами. Это `cand_v25_base.yml`, `ce_v22_frozen.yml`, `ce_v22_parity.yml`, `ce_v22_rubert_base.yml` и `translate_ragtruth.yml`. Среди 2 598 новых для main путей эти пять уже учтены. Опись добавлена сверх этого числа. Полный перечень файлов приведён в конце.

## 2. Итоговые метрики

Источник чисел — сохранённые результаты соответствующих конфигураций. Для фрагментов использованы 551 пара, 533 группы документов, 213 размеченных фрагментов и пять фолдов. T обозначает исходную проверку, C — повторную с обменом ролями калибровочной и контрольной частей. В обеих проверках используются те же документы.

| Показатель | Достигнуто | Статус и подтверждение |
|---|---|---|
| SpanF1 ≥ 0,50 при IoU ≥ 0,50 | `snap/robust-rank-soft` · T **0,5000**, C **0,4678**. TP / FP / FN равны 118 / 141 / 95 и 109 / 144 / 104 | ✅ Исторический T. Устойчивость подтверждена частично. [Серия 23](docs/reports/measurement-117812/23-results.md) |
| Сохранение TP при повторной калибровке | `inside` · T **0,4893**, C **0,4762**. TP / FP / FN равны 114 / 139 / 99 и 110 / 139 / 103. В обеих проверках снято по 3 FP без потерь TP | Лучший результат по условию сохранения TP в сериях 28–33. Оба значения ниже 0,50. [Итог](docs/reports/measurement-117812/33-results.md) |
| TokenF1 ≥ 0,50 | Около 0,51–0,55 в отдельных опытах. 0,5103 у серии 23 на T и 0,5526 у P11. На C в серии 23 получено 0,4983. У `inside` 0,4636 / 0,4593 | ✅ В части конфигураций. [P11](docs/reports/measurement-117812/02-audit.md), [серия 23](docs/reports/measurement-117812/23-results.md), [серия 32](docs/reports/measurement-117812/32-scores.json) |
| AnswerF1 ≥ 0,50 | Около 0,64–0,65 на T. У серии 23 — 0,6476 / 0,6205. У `inside` — 0,6473 / 0,6261 | ✅ В обеих калибровках. [Матрицы](docs/reports/measurement-117812/33-summary.csv) |
| FPR ≤ 0,40, для токенов также ≤ 0,35 | Серия 23, T / C. Токены 0,3323 / 0,3125. Ответы 0,3146 / 0,3202. Фиксированная сетка фрагментов 0,001685 / 0,001123 | ✅ На измеренных уровнях. Для произвольных интервалов TN не определён. [Определения и счётчики](docs/reports/measurement-117812/23-results.md) |
| Калибровка доли участия ИИ, шкала 0–1 | 20 контрольных смесей, по 4 на каждой доле. При 0 / 0,25 / 0,50 / 0,75 / 1 средние оценки совпали с заданными, MAE = 0 | ✅ Для доли некопированных предложений. Авторство ИИ не установлено. [Смеси](docs/reports/measurement-117812/06-full5.md), [ограничение](docs/reports/measurement-117812/05-final.md) |
| Поставка Windows ≤ 9 МБ или Python ≤ 0,6 МБ | Локальный EXE 7 176 961 байт, **7,18 МБ**. Python ZIP 370 168 байт, **0,37 МБ** | ✅ [Проверка поставки](docs/reports/measurement-117812/03-delivery.md). В CI отдельная сборка EXE на 7 330 807 байт |
| Веса отдельно, ориентир около 530 МБ | Локальный комплект модели серии 23 вместе с кодом и ресурсами занимает **478 565 031 байт**, около 478,6 МБ. Это размер каталога `outputs/Smarty-23/model/` без общей среды Python | ✅ Комплект этой версии укладывается в ориентир. Размер относится ко всему каталогу, включая веса |
| Компактный режим ≤ 0,03 с | Документ и ответ по 1 000 знаков, прогретый CPU. Медиана 0,012265 с, максимум **0,018839 с**, 28 из 28 вызовов | ✅ После загрузки. [Профиль скорости](docs/reports/measurement-117812/13-evaluation.md) |

Счётчики суммируются до расчёта метрик. `F1 = 2TP / (2TP + FP + FN)`, `FPR = FP / (FP + TN)`. Интервалы сопоставляются один к одному. Для исходного результата серии 23 получаем `236 / (213 + 259) = 0,5000`.

## 3. Известные ограничения

- **Устойчивость.** Диапазон 0,4762–0,5000 описывает два разных варианта и разбиения. Нижняя точка — повтор `inside`, верхняя — исторический T серии 23. У самой серии 23 на C результат 0,4678. Семейство с 0,5000 выделено по итоговому сравнению. `inside` был диагностическим вариантом. Основной выбор серии 32 по val дал 0,4708 / 0,4595.
- **Отложенная часть.** Для этих конфигураций проверка на held не проводилась. Для неё требуется отдельное решение. Повторные калибровки на известных документах не заменяют независимую проверку.
- **Качество.** TokenF1 части конфигураций ниже 0,50. На T серии 23 вне фиксированной сетки находились 242 из 259 выделений. Поэтому FPR сетки не описывает все ложные фрагменты. Результаты разных моделей не складываются в одну конфигурацию со всеми пройденными показателями.
- **Скорость.** Исходный модельный режим на коротких текстах давал [0,055 с](docs/reports/measurement-117812/06-full5.md) при лимите 0,030 с. Холодный старт компактной модели в [серии 13](docs/reports/measurement-117812/13-evaluation.md) занял 0,097597 с. Замер прогретой компактной модели не переносится на исследовательский ансамбль, EXE и другие режимы.
- **Доля ИИ.** В тесте на перефразирование [MAE достигла 1](docs/reports/measurement-117812/05-final.md). Нужна отдельная проверка на смесях с известным авторством для утверждений о происхождении текста.

## 4. Где что лежит и как запустить

| Объект | Путь и назначение |
|---|---|
| Отчёты | [Требования](docs/reports/measurement-117812/01-requirements.md) · [аудит](docs/reports/measurement-117812/02-audit.md) · [поставка](docs/reports/measurement-117812/03-delivery.md) · [первый пятифолдовый замер](docs/reports/measurement-117812/06-full5.md) · [источники](docs/reports/measurement-117812/20-sources.md) · [0,5000](docs/reports/measurement-117812/23-results.md) · [повторная калибровка](docs/reports/measurement-117812/25-results.md) · [вето](docs/reports/measurement-117812/31-results.md) · [итог](docs/reports/measurement-117812/33-results.md) |
| Исходные результаты | [Фолды серии 23](docs/reports/measurement-117812/23-key-folds.csv), [326 строк серий 28–33](docs/reports/measurement-117812/33-summary.csv), [координаты inside](docs/reports/measurement-117812/32-inside-coords.json) |
| Готовый Python-пакет | [`delivery117812/artifacts/spanver-0.2.0.zip`](delivery117812/artifacts/spanver-0.2.0.zip) и [инструкция](delivery117812/README.md). Локальная копия — `outputs/spanver-0.2.0.zip`. В корне `artifacts/` сохранён более ранний архив с тем же именем |
| Windows EXE | Локально `outputs/spanver.exe`, копия сборки `work/lab/out/exe/spanver.exe`. В [процессе GitHub Actions](.github/workflows/exe.yml) путь `out/exe/spanver.exe`, имя артефакта `windows-exe`. [Сборка в CI](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/50332572617). В дереве Git готового EXE нет |
| Компактная модель | [`tools/compact_predict.py`](tools/compact_predict.py) загружает [`tools/compact_claims.json`](tools/compact_claims.json) |
| Веса в Git | [`weights/rubert-tiny2/`](weights/rubert-tiny2/) содержит `manifest.json`, `part-000.bin`, `part-001.bin`. В [`models/`](models/) находятся `local_encoder.pt` и токенизатор. Для сборки частей предусмотрен [`tools/assemble_weights.py`](tools/assemble_weights.py) |
| Клиент серии 23 | Локально `outputs/Smarty-23/model/README.md` и `outputs/Smarty-23/model/`. Внутри лежат `models/rubert-tiny2/pytorch_model.bin`, `out/ground/model_quantized.onnx`, `out/nli20/model.safetensors` и параметры в `tools/`. Исходный [клиент](tools/cross23_predict.py) доступен в Git. Полный комплект крупных весов хранится отдельно |
| Повтор исследований | Локальные инструкции `outputs/Smarty-23/replay/README.md`, `outputs/Smarty-28-31/replay/README.md`, `outputs/Smarty-32-33/replay/README.md`. Повтор использует сохранённые прогнозы на строках, исключённых из обучения соответствующей модели |

Пути `outputs/` и `work/` указаны от корня локальной рабочей папки, отдельно от клона GitHub. Для входа нужны два файла UTF-8. При запуске из исходников команды выполняются из корня репозитория.

```powershell
python -m delivery117812 verify --document document.txt --answer answer.txt --json
python -m delivery117812 serve
```

Для скачанного ZIP с Python 3.10+ команды выполняются в папке распаковки.

```powershell
python -m spanver verify --document document.txt --answer answer.txt --json
python -m spanver serve
```

В Windows из папки с EXE достаточно выполнить `.\spanver.exe serve`. В браузере открыть [http://127.0.0.1:8765/](http://127.0.0.1:8765/). HTTP принимает `POST /verify` с полями JSON `document` и `answer`. Проверка доступности — `GET /health`.

Для компактной модели из корня исходников с установленными зависимостями выполнить `python -m tools.compact_predict --document-file document.txt --answer-file answer.txt`. Для исследовательского клиента из отдельной папки `outputs/Smarty-23/model/` после настройки окружения по её README выполнить `python -m tools.cross23_predict --plan snap/robust-rank-soft --document-file document.txt --answer-file answer.txt`. Качество исторических пяти фолдов относится к процедуре обучения серии 23. Клиент для новых текстов и автономная программа поставки используют свои веса.

## 5. Полная опись путей

Слева указаны все файлы до начала работ в `arena`, справа — добавленные или изменённые за 144 коммита. Прочерк справа означает, что файл сохранился без изменений. Метка **main** слева отмечает путь, существовавший ещё в прежней основной ветке. Метка **main Δ** означает, что к началу работ содержимое по этому пути уже отличалось от прежнего main. Отдельный файл `MERGE_REPORT.md` появился после слияния и в эти таблицы не входит.

Чтобы исключить усечение списка в GitHub, изменения сверены по трём последовательным сравнениям Git. [9332f6c3 → ecbd438a](https://github.com/Igorr112323/Smarty_Chumkov/compare/9332f6c3bd75d9d6ca9753873fcba393c30d61d1...ecbd438afcc60a5f52dc3b27f7293b420be1e55a) · [ecbd438a → 49104e11](https://github.com/Igorr112323/Smarty_Chumkov/compare/ecbd438afcc60a5f52dc3b27f7293b420be1e55a...49104e11b8d0a94438af81759ae7b00e737a1e43) · [49104e11 → 800ae8de](https://github.com/Igorr112323/Smarty_Chumkov/compare/49104e11b8d0a94438af81759ae7b00e737a1e43...800ae8dee7f849fe936656cabfc2877b3eece76b). Повторные изменения одного пути учтены один раз.

<details>
<summary>Корень репозитория — было 31, добавлено 0, изменено 1</summary>

| Существовало до | Добавлено или изменено |
|---|---|
| `.gitattributes` **main Δ** | Изменён `.gitattributes` |
| `.gitignore` **main Δ** | — |
| `LICENSE-LETTUCEDETECT` **main** | — |
| `LICENSE-V7` | — |
| `README.md` **main Δ** | — |
| `STATUS.md` **main Δ** | — |
| `THIRD_PARTY.md` **main** | — |
| `conftest.py` **main** | — |
| `new_data_v20 (1).zip` **main** | — |
| `package.sha256` **main Δ** | — |
| `pytest.ini` **main Δ** | — |
| `requirements-annotation-ui.txt` | — |
| `requirements-auto-v6.txt` | — |
| `requirements-ci-full.txt` | — |
| `requirements-ci-governance.txt` | — |
| `requirements-ci-product.txt` | — |
| `requirements-ci.txt` | — |
| `requirements-encoder-swap.txt` | — |
| `requirements-paired.txt` | — |
| `requirements-stage1-modern.txt` | — |
| `requirements-train-encoder.txt` | — |
| `requirements-train-head.txt` | — |
| `requirements-train-lexical.txt` | — |
| `requirements-train.txt` **main** | — |
| `requirements-v7-engineering.txt` | — |
| `requirements-v7-product-sweep.txt` | — |
| `requirements-v7-wave5.txt` | — |
| `requirements-v7-wave6-finish.txt` | — |
| `requirements-v7-wave6.txt` | — |
| `requirements-v7-wave7-selection.txt` | — |
| `ru_clause_gen_v19.zip` **main** | — |

</details>

<details>
<summary>spanver/ — было 109, добавлено 92, изменено 1</summary>

| Существовало до | Добавлено или изменено |
|---|---|
| `spanver/__init__.py` **main** | — |
| `spanver/__main__.py` **main** | — |
| — | `spanver/aligned_facts.py` |
| — | `spanver/anchor26_policy.py` |
| `spanver/answer_json.py` **main** | — |
| `spanver/answer_risk.py` | — |
| `spanver/api.py` **main Δ** | — |
| `spanver/assertions.py` | — |
| `spanver/batched_features.py` | — |
| `spanver/boundaries.py` | — |
| `spanver/boundary_config.json` | — |
| `spanver/build.py` **main** | — |
| `spanver/candidates.py` **main** | — |
| — | `spanver/cause_choose.py` |
| — | `spanver/cause_compete.py` |
| — | `spanver/cause_gain.py` |
| — | `spanver/cause_rank.py` |
| — | `spanver/cause_rescue.py` |
| — | `spanver/claim_consensus.py` |
| — | `spanver/claim_decision.py` |
| `spanver/claim_evidence.py` | — |
| — | `spanver/claim_inference.py` |
| — | `spanver/claim_policy.py` |
| `spanver/claims.py` | — |
| — | `spanver/clean29_policy.py` |
| `spanver/cli.py` **main Δ** | — |
| — | `spanver/compact_claims.py` |
| `spanver/compiled_encoder.py` | — |
| `spanver/compliance.py` **main** | — |
| — | `spanver/cross23_align.py` |
| — | `spanver/cross23_cond.py` |
| — | `spanver/cross23_consensus.py` |
| — | `spanver/cross23_cost.py` |
| — | `spanver/cross23_focus.py` |
| — | `spanver/cross23_guard.py` |
| — | `spanver/cross23_join.py` |
| — | `spanver/cross23_jury.py` |
| — | `spanver/cross23_place.py` |
| — | `spanver/cross23_policy.py` |
| — | `spanver/cross23_snap.py` |
| — | `spanver/cross23_span.py` |
| — | `spanver/cross23_view.py` |
| — | `spanver/decision_refine.py` |
| `spanver/decode.py` **main** | — |
| `spanver/decoder_config.json` | — |
| `spanver/detector.py` **main** | — |
| `spanver/encoder_adapter.py` | — |
| `spanver/ensemble.py` | Изменён `spanver/ensemble.py` |
| `spanver/entity_support.py` | — |
| `spanver/eval_report.py` **main** | — |
| `spanver/evaluate.py` **main Δ** | — |
| `spanver/exact_forests.py` | — |
| — | `spanver/expert_choice.py` |
| `spanver/factmap.py` | — |
| `spanver/factmap_v2.py` | — |
| `spanver/fast_features.py` | — |
| `spanver/fresh_ranker.py` | — |
| — | `spanver/ground_score.py` |
| `spanver/io_csv.py` **main** | — |
| `spanver/io_parquet.py` **main** | — |
| — | `spanver/island_rank.py` |
| `spanver/levers_runtime_v6.py` | — |
| `spanver/lexfeat.py` **main** | — |
| `spanver/lexical_v6.py` | — |
| `spanver/local_model.py` **main Δ** | — |
| `spanver/local_ranker.py` **main** | — |
| `spanver/locate.py` **main** | — |
| `spanver/logic_support.py` | — |
| `spanver/lt/__init__.py` **main** | — |
| `spanver/lt/base.py` **main** | — |
| `spanver/lt/compat.py` **main** | — |
| `spanver/lt/evaluator.py` **main** | — |
| `spanver/lt/trainer.py` **main** | — |
| `spanver/lt/transformer.py` **main** | — |
| — | `spanver/mass_policy.py` |
| — | `spanver/measurement.py` |
| `spanver/model_features.py` **main Δ** | — |
| `spanver/model_head.json` | — |
| `spanver/model_runtime.py` | — |
| `spanver/model_score.py` **main Δ** | — |
| `spanver/module.py` **main Δ** | — |
| `spanver/multispan.py` | — |
| `spanver/multispan_config.json` | — |
| `spanver/pair_verifier.py` | — |
| `spanver/pairs.py` **main** | — |
| — | `spanver/pivot_base.py` |
| — | `spanver/pivot_blend.py` |
| — | `spanver/pivot_conf.py` |
| — | `spanver/pivot_cost.py` |
| — | `spanver/pivot_fact.py` |
| — | `spanver/pivot_features.py` |
| — | `spanver/pivot_frame.py` |
| — | `spanver/pivot_geometry.py` |
| — | `spanver/pivot_local.py` |
| — | `spanver/pivot_pool.py` |
| — | `spanver/pivot_rescue.py` |
| — | `spanver/pivot_retain.py` |
| — | `spanver/pivot_runtime.py` |
| — | `spanver/pivot_score.py` |
| — | `spanver/pivot_syntax.py` |
| — | `spanver/pivot_target.py` |
| — | `spanver/pivot_trim.py` |
| — | `spanver/pivot_veto.py` |
| — | `spanver/prec_context.py` |
| — | `spanver/prec_evidence.py` |
| — | `spanver/prec_joint.py` |
| — | `spanver/prec_latent.py` |
| — | `spanver/prec_meta.py` |
| — | `spanver/prec_policy.py` |
| — | `spanver/prec_strata.py` |
| — | `spanver/prec_vector.py` |
| `spanver/precision.py` | — |
| `spanver/precision_config.json` | — |
| — | `spanver/probe32_policy.py` |
| — | `spanver/proof30_policy.py` |
| — | `spanver/proof30_signal.py` |
| `spanver/protocol_candidates.py` | — |
| `spanver/qc.py` **main** | — |
| `spanver/quantized_encoder.py` | — |
| `spanver/question_features.py` **main** | — |
| — | `spanver/quorum31_policy.py` |
| `spanver/ragtruth.py` **main** | — |
| `spanver/ranker.py` **main Δ** | — |
| `spanver/ranker_weights.json` **main Δ** | — |
| `spanver/ranker_weights_v26.zlib` **main** | — |
| — | `spanver/recovery.py` |
| `spanver/report.py` **main** | — |
| `spanver/russian_stem.py` | — |
| `spanver/selective_refinement.py` | — |
| — | `spanver/semantic_gap.py` |
| — | `spanver/shape25_policy.py` |
| — | `spanver/shape25_surface.py` |
| `spanver/share_calibration.json` | — |
| `spanver/share_calibration.py` | — |
| `spanver/snap.py` **main** | — |
| `spanver/span_confidence.json` | — |
| `spanver/span_confidence.py` | — |
| `spanver/span_detector.py` **main** | — |
| `spanver/split.py` **main** | — |
| `spanver/splits.json` **main** | — |
| `spanver/splits.py` **main** | — |
| `spanver/stage_train.py` **main** | — |
| — | `spanver/steady24_blend.py` |
| — | `spanver/steady24_context.py` |
| — | `spanver/steady24_coverage.py` |
| — | `spanver/steady24_endpoints.py` |
| — | `spanver/steady24_features.py` |
| — | `spanver/steady24_patch.py` |
| — | `spanver/steady24_pipeline.py` |
| — | `spanver/steady24_policy.py` |
| — | `spanver/steady24_residual.py` |
| — | `spanver/steady24_stack.py` |
| — | `spanver/steady24_vote.py` |
| — | `spanver/support_windows.py` |
| — | `spanver/swap_budget.py` |
| — | `spanver/swap_committee.py` |
| — | `spanver/swap_cover.py` |
| — | `spanver/swap_curve.py` |
| — | `spanver/swap_exchange.py` |
| — | `spanver/swap_guard.py` |
| — | `spanver/swap_joint.py` |
| — | `spanver/swap_policy.py` |
| — | `spanver/swap_units.py` |
| — | `spanver/tail33_policy.py` |
| `spanver/token_ranges.py` | — |
| — | `spanver/topic_focus.py` |
| `spanver/tree_model.py` **main** | — |
| `spanver/type_thresholds.json` | — |
| `spanver/types.py` **main** | — |
| `spanver/update.py` | — |
| `spanver/v7_annotation_diagnostics.py` | — |
| `spanver/v7_boundary.py` | — |
| `spanver/v7_budget_selection.py` | — |
| `spanver/v7_candidate_stacking.py` | — |
| `spanver/v7_common_meta.py` | — |
| `spanver/v7_common_schedule.py` | — |
| `spanver/v7_decoding.py` | — |
| `spanver/v7_fit_engine.py` | — |
| `spanver/v7_gold_paraphrase.py` | — |
| `spanver/v7_goldstyle.py` | — |
| `spanver/v7_greedy_set_spec.py` | — |
| `spanver/v7_inputs.py` | — |
| `spanver/v7_legal_distortions.py` | — |
| `spanver/v7_legal_source_policy.py` | — |
| `spanver/v7_multiview_stacking.py` | — |
| `spanver/v7_product_sweep.py` | — |
| `spanver/v7_selection_repair.py` | — |
| `spanver/v7_self_input_qc.py` | — |
| `spanver/v7_self_score_qc.py` | — |
| `spanver/v7_self_training.py` | — |
| `spanver/v7_span_style.py` | — |
| `spanver/v7_stacking.py` | — |
| `spanver/v7_streaming_mil.py` | — |
| `spanver/v7_synthetic.py` | — |
| `spanver/v7_system_fusion.py` | — |
| `spanver/v7_token_labels.py` | — |
| `spanver/v7_token_model.py` | — |
| `spanver/v7_windows.py` | — |
| — | `spanver/veto28_mask.py` |
| — | `spanver/veto28_policy.py` |
| — | `spanver/vote27_policy.py` |

</details>

<details>
<summary>tools/ · 1 из 4 · ablate_v23.py … exe_smoke.py — было 121, добавлено 109, изменено 1</summary>

| Существовало до | Добавлено или изменено |
|---|---|
| `tools/ablate_v23.py` **main** | — |
| `tools/analyze_rushallu_val_v10.py` **main** | — |
| — | `tools/anchor26_lock.json` |
| — | `tools/anchor26_measure.py` |
| — | `tools/anchor26_predict.py` |
| `tools/annotate_evidence.py` | — |
| `tools/assemble_weights.py` **main** | — |
| `tools/auc_curve_v25.py` **main** | — |
| `tools/audit_annotation_style_v8.py` **main** | — |
| `tools/audit_ceiling_v9.py` **main** | — |
| `tools/audit_contract40_failure_v6.py` | — |
| `tools/audit_coordinate_signatures_v6.py` | — |
| `tools/audit_github_v13.py` **main** | — |
| `tools/audit_qc_transport_feasibility_v6.py` | — |
| `tools/audit_training_sources.py` | — |
| `tools/audit_translation_v6.py` | — |
| `tools/audit_v24.py` **main** | — |
| `tools/authored_failure_v6.py` | — |
| `tools/auto_v6_evidence.py` | — |
| `tools/auxiliary_adapters_v6.py` | — |
| `tools/auxiliary_census_v6.py` | — |
| `tools/auxiliary_experiment_plan_v6.py` | — |
| `tools/auxiliary_qc_v6.py` | — |
| `tools/benchmark_protocol.py` | — |
| `tools/bioes_v6.py` **main** | — |
| `tools/blend_v20.py` **main** | — |
| `tools/boost2_v29.py` **main** | — |
| `tools/boost_v29.py` **main** | — |
| `tools/boosting_v6_next.py` | — |
| `tools/bootstrap_v6.py` | — |
| `tools/boundary_adjust_v11.py` **main** | — |
| `tools/build_candidate_cache_v5.py` **main** | — |
| `tools/build_clause_pseudo_v11.py` **main** | — |
| `tools/build_dashboard.py` | — |
| — | `tools/build_extent.py` |
| `tools/build_gold1200.py` **main** | — |
| `tools/build_gold1200_v2.py` **main Δ** | — |
| `tools/build_gold1200_v3.py` **main Δ** | — |
| `tools/build_package.py` **main Δ** | — |
| `tools/build_ru_data_v14.py` **main** | — |
| `tools/build_rushallu_synth_v11.py` **main** | — |
| `tools/build_sber_v16.py` **main** | — |
| `tools/build_synthetic_v7.py` **main** | — |
| `tools/cached_sweep_v8.py` **main** | — |
| `tools/calibrate_ai_share.py` | — |
| `tools/calibrate_contract_share.py` | — |
| `tools/calibrate_span_confidence.py` | — |
| `tools/campaign_augmentation.py` | — |
| `tools/campaign_fnfp.py` | — |
| `tools/cand_data_v25.py` **main Δ** | — |
| `tools/cand_export_v25.py` **main** | — |
| `tools/cand_merge_v25.py` **main** | — |
| `tools/cand_model_v25.py` **main** | — |
| `tools/cand_oof_v25.py` **main** | — |
| `tools/cand_speed_v25.py` **main** | — |
| `tools/cand_train_v25.py` **main** | — |
| `tools/cand_v25_base.py` **main** | — |
| — | `tools/cause_audit.py` |
| — | `tools/cause_compete.py` |
| — | `tools/cause_dev.py` |
| — | `tools/cause_export.py` |
| — | `tools/cause_features.py` |
| — | `tools/cause_final.py` |
| — | `tools/cause_fit.py` |
| — | `tools/cause_gain.py` |
| — | `tools/cause_inner.py` |
| — | `tools/cause_lock.json` |
| — | `tools/cause_missing.py` |
| — | `tools/cause_pick.py` |
| — | `tools/cause_predict.py` |
| — | `tools/cause_release.json` |
| — | `tools/cause_rescue.py` |
| — | `tools/cause_smoke.py` |
| — | `tools/cause_verify.py` |
| `tools/ce_data_v21.py` **main** | — |
| `tools/ce_decode_v21.py` **main** | — |
| `tools/ce_eval_v21.py` **main** | — |
| `tools/ce_export_v21.py` **main** | — |
| `tools/ce_export_v22.py` **main** | — |
| `tools/ce_model_v21.py` **main** | — |
| `tools/ce_oof_apply_v24.py` **main** | — |
| `tools/ce_oof_v24.py` **main** | — |
| `tools/ce_speed_v21.py` **main** | — |
| `tools/ce_sweep_v21.py` **main** | — |
| `tools/ce_train_cpu_v21.py` **main** | — |
| `tools/ce_train_cpu_v22.py` **main** | — |
| `tools/ce_train_v21.py` **main** | — |
| `tools/ce_train_v28.py` **main** | — |
| `tools/ce_v22_frozen.py` **main** | — |
| `tools/ce_v28_eval.py` **main** | — |
| `tools/check_access_log.py` | — |
| `tools/check_candidates_v18.py` **main** | — |
| `tools/check_model_provenance.py` | — |
| `tools/check_ragtruth_ru.py` **main** | — |
| — | `tools/check_ranks.py` |
| `tools/checkpoint_manifest.py` **main** | — |
| `tools/ci_command.py` | — |
| `tools/ci_metrics_policy.py` | — |
| `tools/ci_policy.py` | Изменён `tools/ci_policy.py` |
| — | `tools/claim-models.json.gz` |
| — | `tools/claim_alignment.py` |
| — | `tools/claim_bag.py` |
| — | `tools/claim_bag_val.py` |
| — | `tools/claim_calibrate.py` |
| — | `tools/claim_control.py` |
| — | `tools/claim_evaluate.py` |
| — | `tools/claim_extract.py` |
| — | `tools/claim_fit.py` |
| `tools/claim_level_v26.py` **main** | — |
| — | `tools/claim_lock.json` |
| — | `tools/claim_policy_study.py` |
| — | `tools/claim_predict.py` |
| — | `tools/claim_release.json` |
| — | `tools/claim_release.py` |
| — | `tools/claim_speed.py` |
| — | `tools/claim_study.py` |
| — | `tools/claim_transfer.py` |
| — | `tools/clean29_fit.py` |
| — | `tools/clean29_lock.json` |
| — | `tools/clean29_measure.py` |
| — | `tools/clean29_select.py` |
| `tools/collect_ci.py` | — |
| — | `tools/compact_claims.json` |
| — | `tools/compact_predict.py` |
| — | `tools/compact_study.py` |
| `tools/compare_compiled_runtime.py` | — |
| `tools/compare_encoder_swap.py` | — |
| `tools/complete_contract40_select_v6.py` | — |
| `tools/complete_qc_preflight_v6.py` | — |
| `tools/complete_qc_targets_v6.py` | — |
| `tools/conditional_add_v5.py` **main** | — |
| `tools/contract40_completion_inputs_v6.py` | — |
| `tools/contract40_v6.py` | — |
| `tools/control_session_v5.py` | — |
| `tools/convert_labels_v3.py` **main Δ** | — |
| `tools/convert_rufacts.py` **main** | — |
| — | `tools/cross23_align_fit.py` |
| — | `tools/cross23_audit.py` |
| — | `tools/cross23_cond_fit.py` |
| — | `tools/cross23_consensus.py` |
| — | `tools/cross23_consensus_lock.json` |
| — | `tools/cross23_cost.py` |
| — | `tools/cross23_cost_lock.json` |
| — | `tools/cross23_data.py` |
| — | `tools/cross23_fit.py` |
| — | `tools/cross23_focus.py` |
| — | `tools/cross23_focus_lock.json` |
| — | `tools/cross23_full.py` |
| — | `tools/cross23_guard.py` |
| — | `tools/cross23_guard_lock.json` |
| — | `tools/cross23_join.py` |
| — | `tools/cross23_join_lock.json` |
| — | `tools/cross23_jury.py` |
| — | `tools/cross23_jury_lock.json` |
| — | `tools/cross23_local.py` |
| — | `tools/cross23_local_lock.json` |
| — | `tools/cross23_meter.py` |
| — | `tools/cross23_mirror.py` |
| — | `tools/cross23_place.py` |
| — | `tools/cross23_place_lock.json` |
| — | `tools/cross23_predict.py` |
| — | `tools/cross23_replay.py` |
| — | `tools/cross23_rotate.py` |
| — | `tools/cross23_smoke.py` |
| — | `tools/cross23_snap.py` |
| — | `tools/cross23_snap_lock.json` |
| — | `tools/cross23_snapshot.py` |
| — | `tools/cross23_uncertainty.py` |
| `tools/cv3_oof_v11.py` **main** | — |
| `tools/cv3_oof_v9.py` **main** | — |
| `tools/cv_gate_v3.py` **main** | — |
| `tools/cv_local_ranker.py` **main** | — |
| `tools/data_quality.py` | — |
| — | `tools/decision_bench.py` |
| — | `tools/decision_cache.py` |
| — | `tools/decision_consensus.py` |
| — | `tools/decision_decode.py` |
| — | `tools/decision_export.py` |
| — | `tools/decision_final.py` |
| — | `tools/decision_joint.py` |
| — | `tools/decision_lock.json` |
| — | `tools/decision_oracle.py` |
| — | `tools/decision_predict.py` |
| — | `tools/decision_refine.py` |
| — | `tools/decision_release.json` |
| — | `tools/decision_smoke.py` |
| — | `tools/decision_source.py` |
| — | `tools/decision_speed.py` |
| — | `tools/decision_stack.py` |
| — | `tools/decision_tagger.py` |
| — | `tools/decision_trace.py` |
| — | `tools/decision_transfer.py` |
| — | `tools/decision_views.py` |
| — | `tools/decision_vote.py` |
| `tools/decode_v11.py` **main** | — |
| `tools/deficit_v29.py` **main** | — |
| `tools/detector_augmentation.py` | — |
| — | `tools/dev_boundary.py` |
| — | `tools/dev_contrast.py` |
| — | `tools/dev_filter.py` |
| — | `tools/dev_layer_study.py` |
| — | `tools/dev_local.py` |
| — | `tools/dev_minimal.py` |
| — | `tools/dev_rank_study.py` |
| — | `tools/dev_stability.py` |
| — | `tools/dev_uncertainty.py` |
| — | `tools/dev_vote.py` |
| `tools/diagnose_detector.py` | — |
| `tools/diagnose_oof_pre_fit_v6.py` | — |
| `tools/diagnose_qc_preflight_v6.py` | — |
| `tools/download_data_v18.py` **main** | — |
| `tools/download_weights_v16.py` **main** | — |
| `tools/dual_decode_v11.py` **main** | — |
| `tools/embedding_rank_v5.py` **main** | — |
| `tools/embedding_score_v5.py` **main** | — |
| `tools/encoder_training.py` | — |
| `tools/encoder_weights_v22.py` **main** | — |
| `tools/ensemble.py` **main** | — |
| `tools/ensemble_split_v25.py` **main** | — |
| `tools/eval_neural_pointer_v9.py` **main** | — |
| `tools/eval_pairwise_v10.py` **main** | — |
| `tools/eval_qa_span_v6.py` **main** | — |
| `tools/eval_ranker.py` **main** | — |
| `tools/eval_v16.py` **main** | — |
| `tools/evaluate_encoder_adapter.py` | — |
| `tools/evaluate_ensemble.py` | — |
| `tools/evaluate_protocol.py` | — |
| `tools/evaluate_semantic_dev.py` | — |
| `tools/exe_entry.py` | — |
| `tools/exe_smoke.py` | — |

</details>

<details>
<summary>tools/ · 2 из 4 · experiment_silver_v6.py … prec_third_lock.json — было 124, добавлено 106, изменено 0</summary>

| Существовало до | Добавлено или изменено |
|---|---|
| `tools/experiment_silver_v6.py` | — |
| — | `tools/expert_study.py` |
| — | `tools/export_extent.py` |
| `tools/export_qc_completion_failure_trace_v6.py` | — |
| `tools/export_v26_runtime.py` **main** | — |
| — | `tools/extent_attention.json` |
| — | `tools/extent_full5.py` |
| — | `tools/extent_predict.py` |
| `tools/feat_sweep.py` **main** | — |
| `tools/fetch_ci_evidence.py` | — |
| `tools/filter_synthetic_v6_next.py` | — |
| `tools/final_campaign_evidence_v6.py` | — |
| `tools/final_campaign_v6.py` | — |
| `tools/final_numeric_v6.py` | — |
| `tools/final_report.py` **main** | — |
| `tools/finalize_v25.py` **main** | — |
| `tools/finalize_v26.py` **main** | — |
| `tools/finetune_local_hgb_v14.py` **main** | — |
| — | `tools/focus_study.py` |
| `tools/fpr_sweep_v23.py` **main** | — |
| `tools/freeze_config.py` **main** | — |
| `tools/freeze_data.py` | — |
| `tools/fresh_eval_budget_v6.py` | — |
| `tools/frozen_test.py` **main** | — |
| `tools/gen_ru_clause_v19.py` **main** | — |
| `tools/gpu_check_v21.py` **main** | — |
| — | `tools/ground_features.py` |
| `tools/hard_negative_v5.py` **main** | — |
| `tools/headline.py` **main** | — |
| `tools/historical_rebaseline_v6.py` | — |
| `tools/human_handback_observability_v6.py` | — |
| — | `tools/independent_audit.py` |
| — | `tools/island_study.py` |
| `tools/label_qc_auto_v6.py` | — |
| `tools/levers_learning_v6.py` | — |
| `tools/levers_registry_v6.py` | — |
| `tools/linear_v20.py` **main** | — |
| `tools/lm_features_v15.py` **main** | — |
| `tools/lm_stats_v16.py` **main** | — |
| `tools/lm_weights_v15.py` **main** | — |
| `tools/make_calibration.py` **main Δ** | — |
| `tools/make_candidates.py` **main** | — |
| — | `tools/mass_annotate.py` |
| — | `tools/mass_archive.py` |
| — | `tools/mass_lock_1.json` |
| — | `tools/mass_lock_2.json` |
| — | `tools/mass_lock_3.json` |
| — | `tools/mass_meter.py` |
| — | `tools/mass_options.py` |
| — | `tools/mass_predict.py` |
| — | `tools/mass_qc.py` |
| — | `tools/mass_recount.py` |
| — | `tools/mass_restore.py` |
| — | `tools/mass_review.py` |
| — | `tools/mass_signals.py` |
| — | `tools/mass_smoke.py` |
| — | `tools/mass_source.py` |
| — | `tools/mass_sources.json` |
| — | `tools/mass_study.py` |
| — | `tools/mass_train.py` |
| — | `tools/mass_training.json` |
| — | `tools/measure_delivery.py` |
| `tools/mine_hard.py` **main** | — |
| `tools/mixed_w.py` **main** | — |
| `tools/mode_cut_v5.py` **main** | — |
| `tools/mode_gate_v5.py` **main** | — |
| `tools/model_feature_cache.py` | — |
| `tools/new_human_v6.py` | — |
| `tools/new_human_v6_followup.py` | — |
| `tools/new_human_v6_transport.py` | — |
| `tools/noise_v6.py` | — |
| `tools/oof_v17.py` **main** | — |
| `tools/oof_v6.py` | — |
| `tools/operating_point.py` | — |
| `tools/operating_point_contract40_v6.py` | — |
| `tools/oracle_recall_v4.py` **main** | — |
| `tools/oracle_v24.py` **main** | — |
| `tools/p11_p13_synthetic_test.py` | — |
| `tools/p11_teacher_full5.py` | — |
| `tools/p11_teacher_smoke.py` | — |
| `tools/p11c_metadata_audit.py` | — |
| `tools/p12_p13_full5.py` | — |
| `tools/p14_p15_full5.py` | — |
| `tools/p14_p15_synthetic_test.py` | — |
| `tools/p16_p17_full5.py` | — |
| `tools/p16_p17_synthetic_test.py` | — |
| `tools/p18_instruct_full5.py` | — |
| `tools/p18_instruct_smoke.py` | — |
| `tools/p19_batched_full5.py` | — |
| `tools/p19_p20_model_smoke.py` | — |
| `tools/p19b_diagnostic.py` | — |
| `tools/p19b_grid_full5.py` | — |
| `tools/p20_sharded_full5.py` | — |
| `tools/p21_crosslingual_full5.py` | — |
| `tools/p21_encoder_smoke.py` | — |
| `tools/p21b_full5.py` | — |
| `tools/p22_gate.py` | — |
| `tools/p23_gate.py` | — |
| `tools/p24_c_gates.py` | — |
| `tools/p24_encoder_gap_c.py` | — |
| `tools/p24_snap_c.py` | — |
| `tools/p24a_full5.py` | — |
| `tools/p25_fallback.py` | — |
| `tools/p26_c_reproduce.py` | — |
| `tools/p26_inference.py` | — |
| `tools/p26_inference_c_check.py` | — |
| `tools/p26_paired.py` | — |
| `tools/p26_source_preflight.py` | — |
| `tools/p26_val_once.py` | — |
| `tools/p27_variance.py` | — |
| `tools/p28_benchmark.py` | — |
| `tools/p28_model_profile.py` | — |
| `tools/p28_package_smoke.py` | — |
| `tools/p28_public_scan.py` | — |
| `tools/p28_pytest_summary.py` | — |
| `tools/p28_regression_receipt.py` | — |
| `tools/p28_train_smoke.py` | — |
| `tools/p29_classify.py` | — |
| `tools/p30_fields.py` | — |
| `tools/p32_synthetic_share.py` | — |
| `tools/p34_recompute_saved.py` | — |
| `tools/p34_synthetic_technical.py` | — |
| `tools/p36_browser_probe.py` | — |
| `tools/p36_model_smoke.py` | — |
| `tools/p36_resources.py` | — |
| `tools/p36_windows_probe.py` | — |
| `tools/p37_cpu_disk.py` | — |
| `tools/p37_provenance.py` | — |
| `tools/p37_registry_probe.py` | — |
| `tools/p42_canary.py` | — |
| `tools/p43_fixture_model.py` | — |
| `tools/p43_held_features.py` | — |
| `tools/p44_fixture_launch.py` | — |
| `tools/p44_three_arm_fixture.py` | — |
| `tools/p46_capture_fixture.py` | — |
| `tools/p46_compare_fixture.py` | — |
| `tools/p46_launcher.py` | — |
| `tools/p46_values_hash.py` | — |
| `tools/p47_data_journal_fixture.py` | — |
| `tools/p53_factmap_full5.py` | — |
| `tools/p54_factmap_v2_full5.py` | — |
| `tools/p55_fingerprint_overlap.py` | — |
| `tools/p56_overlap_audit.py` | — |
| `tools/p57_range_train_overlap.py` | — |
| `tools/p58_hash_export.py` | — |
| `tools/p58_publish_hash_receipt.py` | — |
| `tools/package_inventory.py` | — |
| `tools/package_smoke.py` | — |
| `tools/pair_analysis_v12.py` **main** | — |
| `tools/pair_decode_v12.py` **main** | — |
| `tools/pair_oof_v12.py` **main** | — |
| `tools/pin_final_v29.py` **main** | — |
| — | `tools/pivot_blend.py` |
| — | `tools/pivot_blend_lock.json` |
| — | `tools/pivot_check.py` |
| — | `tools/pivot_conf.py` |
| — | `tools/pivot_conf_lock.json` |
| — | `tools/pivot_cost.py` |
| — | `tools/pivot_cost_lock.json` |
| — | `tools/pivot_features.py` |
| — | `tools/pivot_fit.py` |
| — | `tools/pivot_forest.py` |
| — | `tools/pivot_geometry.py` |
| — | `tools/pivot_geometry_lock.json` |
| — | `tools/pivot_hard.py` |
| — | `tools/pivot_lab.py` |
| — | `tools/pivot_local.py` |
| — | `tools/pivot_local_lock.json` |
| — | `tools/pivot_pool.py` |
| — | `tools/pivot_pool_lock.json` |
| — | `tools/pivot_positions.py` |
| — | `tools/pivot_predict.py` |
| — | `tools/pivot_prepare.py` |
| — | `tools/pivot_probes.py` |
| — | `tools/pivot_profile.py` |
| — | `tools/pivot_rank.py` |
| — | `tools/pivot_rank_lock.json` |
| — | `tools/pivot_rescue.py` |
| — | `tools/pivot_rescue_lock.json` |
| — | `tools/pivot_retain.py` |
| — | `tools/pivot_retain_lock.json` |
| — | `tools/pivot_runtime.py` |
| — | `tools/pivot_smoke.py` |
| — | `tools/pivot_style.py` |
| — | `tools/pivot_style_lock.json` |
| — | `tools/pivot_syntax.py` |
| — | `tools/pivot_syntax_lock.json` |
| — | `tools/pivot_target.py` |
| — | `tools/pivot_target_fit.py` |
| — | `tools/pivot_target_lock.json` |
| — | `tools/pivot_terra.py` |
| — | `tools/pivot_text.py` |
| — | `tools/pivot_transfer.py` |
| — | `tools/pivot_transfer_lock.json` |
| — | `tools/pivot_trim.py` |
| — | `tools/pivot_trim_lock.json` |
| — | `tools/pivot_veto.py` |
| — | `tools/pivot_veto_lock.json` |
| `tools/port_lettuce_logic_v13.py` **main** | — |
| — | `tools/prec_anah.py` |
| — | `tools/prec_digests.json` |
| — | `tools/prec_evidence.py` |
| — | `tools/prec_exclusions.json` |
| — | `tools/prec_fetch.py` |
| — | `tools/prec_fifth.py` |
| — | `tools/prec_fifth_lock.json` |
| — | `tools/prec_fit.py` |
| — | `tools/prec_fourth.py` |
| — | `tools/prec_fourth_lock.json` |
| — | `tools/prec_inputs.py` |
| — | `tools/prec_inspect.py` |
| — | `tools/prec_latent.py` |
| — | `tools/prec_lock.json` |
| — | `tools/prec_long.py` |
| — | `tools/prec_matrix.py` |
| — | `tools/prec_meta_fit.py` |
| — | `tools/prec_own.py` |
| — | `tools/prec_predict.py` |
| — | `tools/prec_raw.py` |
| — | `tools/prec_rbr.json` |
| — | `tools/prec_ruf.py` |
| — | `tools/prec_second.py` |
| — | `tools/prec_second_lock.json` |
| — | `tools/prec_sixth.py` |
| — | `tools/prec_sixth_lock.json` |
| — | `tools/prec_smoke.py` |
| — | `tools/prec_study.py` |
| — | `tools/prec_summary.py` |
| — | `tools/prec_third.py` |
| — | `tools/prec_third_lock.json` |

</details>

<details>
<summary>tools/ · 3 из 4 · prec_tydi.py … v7_selection_calibration.py — было 150, добавлено 80, изменено 0</summary>

| Существовало до | Добавлено или изменено |
|---|---|
| — | `tools/prec_tydi.py` |
| — | `tools/prec_uncertainty.py` |
| — | `tools/prepare_delivery.py` |
| `tools/prepare_human_followup_v6.py` | — |
| `tools/prepare_levers_v6.py` | — |
| `tools/prepare_v6_next.py` | — |
| — | `tools/probe32_bounds.py` |
| — | `tools/probe32_ceiling.py` |
| — | `tools/probe32_extract.py` |
| — | `tools/probe32_fit.py` |
| — | `tools/probe32_lock.json` |
| — | `tools/probe32_measure.py` |
| — | `tools/probe32_select.py` |
| `tools/probe_mfava_v6.py` | — |
| `tools/probe_translation.py` **main** | — |
| `tools/profile_runtime.py` | — |
| — | `tools/proof30_bounds.py` |
| — | `tools/proof30_extract.py` |
| — | `tools/proof30_lock.json` |
| — | `tools/proof30_measure.py` |
| — | `tools/proof30_select.py` |
| `tools/protocol_common.py` | — |
| `tools/provision_encoder_swap.py` | — |
| `tools/qc_ablation_inputs_v6.py` | — |
| `tools/qc_forward_global_actor_v6.py` | — |
| `tools/qc_ordinary_evidence_v6.py` | — |
| `tools/qc_plain_evidence_v6.py` | — |
| `tools/qc_target_audit_v6.py` | — |
| `tools/qc_train_key_transport_v6.py` | — |
| `tools/question_aware_v26.py` **main** | — |
| — | `tools/quorum31_bounds.py` |
| — | `tools/quorum31_lock.json` |
| — | `tools/quorum31_measure.py` |
| — | `tools/quorum31_select.py` |
| `tools/ranker_v24.py` **main** | — |
| `tools/ranking_analysis_v5.py` **main** | — |
| `tools/read_parquet.py` **main** | — |
| `tools/reassess_heads.py` | — |
| `tools/rebuild_qc_plaintext_v6.py` | — |
| — | `tools/recovery_study.py` |
| `tools/registry_v6_next.py` | — |
| `tools/relative_decode_v10.py` **main** | — |
| `tools/release_gate.py` | — |
| `tools/repair_compiled_runtime.py` | — |
| — | `tools/replay_extent.py` |
| `tools/report_22.py` **main** | — |
| `tools/report_v17.py` **main** | — |
| `tools/review_gold_v6.py` | — |
| `tools/router_v11.py` **main** | — |
| `tools/router_v2_v11.py` **main** | — |
| `tools/rule_trigger_v7.py` **main** | — |
| `tools/run_auto_label_qc_v6.py` | — |
| `tools/run_contract40_v6.py` | — |
| `tools/run_levers_v6.py` | — |
| `tools/run_model_eval.py` **main Δ** | — |
| `tools/run_oof_v6.py` | — |
| `tools/run_qc_ablation_v6.py` | — |
| `tools/run_qc_ordinary_v6.py` | — |
| `tools/run_v6_next.py` | — |
| `tools/score_compare_v11.py` **main** | — |
| `tools/select_multierror.py` | — |
| `tools/select_multispan.py` | — |
| `tools/selective_recall.py` | — |
| — | `tools/semantic_cache.py` |
| — | `tools/semantic_study.py` |
| — | `tools/shape25_fit.py` |
| — | `tools/shape25_lock.json` |
| — | `tools/shape25_measure.py` |
| — | `tools/shape25_predict.py` |
| — | `tools/short_latency.py` |
| `tools/span_coordinates.py` | — |
| `tools/span_features_v17.py` **main** | — |
| `tools/speed_bench.py` **main** | — |
| `tools/speed_bench_batched.py` **main** | — |
| `tools/speed_ranker.py` **main** | — |
| `tools/speed_v14.py` **main** | — |
| `tools/speed_v15.py` **main** | — |
| `tools/speed_v17.py` **main** | — |
| `tools/speed_v27.py` **main** | — |
| `tools/speed_v27b.py` **main** | — |
| `tools/speed_v28.py` **main** | — |
| `tools/split_weights.py` **main** | — |
| `tools/stack_v25.py` **main** | — |
| `tools/stage1_evidence.py` | — |
| `tools/stage1_modern_encoder.py` | — |
| `tools/stage1_report.py` | — |
| `tools/stage1_tradeoff.py` | — |
| — | `tools/steady24_aux.py` |
| — | `tools/steady24_blend.py` |
| — | `tools/steady24_coverage.py` |
| — | `tools/steady24_endpoints.py` |
| — | `tools/steady24_extract.py` |
| — | `tools/steady24_fit.py` |
| — | `tools/steady24_freeze.py` |
| — | `tools/steady24_inputs.py` |
| — | `tools/steady24_lock.json` |
| — | `tools/steady24_measure.py` |
| — | `tools/steady24_patch.py` |
| — | `tools/steady24_predict.py` |
| — | `tools/steady24_residual.py` |
| — | `tools/steady24_select.py` |
| — | `tools/steady24_stack.py` |
| `tools/summarize_data_release.py` | — |
| `tools/summarize_feature_tests.py` | — |
| `tools/summarize_reassessment.py` | — |
| `tools/summarize_semantic.py` | — |
| `tools/summary.py` **main** | — |
| — | `tools/swap_audit.py` |
| — | `tools/swap_budget.py` |
| — | `tools/swap_budget_lock.json` |
| — | `tools/swap_cache.py` |
| — | `tools/swap_check.py` |
| — | `tools/swap_committee.py` |
| — | `tools/swap_committee_lock.json` |
| — | `tools/swap_cover.py` |
| — | `tools/swap_cover_lock.json` |
| — | `tools/swap_curve.py` |
| — | `tools/swap_curve_lock.json` |
| — | `tools/swap_eval.py` |
| — | `tools/swap_exchange.py` |
| — | `tools/swap_exchange_heads.json` |
| — | `tools/swap_exchange_lock.json` |
| — | `tools/swap_first.py` |
| — | `tools/swap_first_lock.json` |
| — | `tools/swap_front.py` |
| — | `tools/swap_guard.py` |
| — | `tools/swap_guard_lock.json` |
| — | `tools/swap_joint.py` |
| — | `tools/swap_joint_lock.json` |
| — | `tools/swap_miss.py` |
| — | `tools/swap_predict.py` |
| — | `tools/swap_reserve.py` |
| — | `tools/swap_reserve_lock.json` |
| — | `tools/swap_smoke.py` |
| — | `tools/swap_sources.py` |
| — | `tools/swap_transfer.py` |
| — | `tools/swap_transfer_lock.json` |
| — | `tools/swap_units.py` |
| — | `tools/swap_units_lock.json` |
| `tools/sweep_detector.py` | — |
| `tools/sweep_hyst.py` **main** | — |
| `tools/sweep_v16.py` **main** | — |
| `tools/sweep_v27.py` **main** | — |
| `tools/sweep_v27b.py` **main** | — |
| `tools/sweep_v3.py` **main** | — |
| `tools/synth_rushallu_v26.py` **main Δ** | — |
| `tools/synthetic_front_v6.py` | — |
| — | `tools/tail33_bounds.py` |
| — | `tools/tail33_fit.py` |
| — | `tools/tail33_lock.json` |
| — | `tools/tail33_measure.py` |
| — | `tools/tail33_select.py` |
| `tools/templates/new-gold-annotator.html` | — |
| `tools/trace_semantic_misses.py` | — |
| `tools/train_campaign_head.py` | — |
| `tools/train_cv.py` **main** | — |
| `tools/train_cv_feat.py` **main** | — |
| `tools/train_detector_ranker.py` | — |
| `tools/train_encoder_adapter.py` | — |
| `tools/train_listwise_v11.py` **main** | — |
| `tools/train_local_model.py` **main Δ** | — |
| `tools/train_local_ranker.py` **main** | — |
| `tools/train_local_synth_v7.py` **main** | — |
| `tools/train_model_head.py` | — |
| `tools/train_module.py` **main Δ** | — |
| `tools/train_negatives.py` **main** | — |
| `tools/train_neural_pointer_v9.py` **main** | — |
| `tools/train_pair_classifier_v12.py` **main** | — |
| `tools/train_pair_verifier.py` | — |
| `tools/train_pairwise_v10.py` **main** | — |
| `tools/train_qa_span_v6.py` **main** | — |
| `tools/train_ragtruth_aug_v9.py` **main** | — |
| `tools/train_rank_v17.py` **main** | — |
| `tools/train_rank_v20.py` **main** | — |
| `tools/train_rank_v27.py` **main** | — |
| `tools/train_rank_v27b.py` **main** | — |
| `tools/train_ranker.py` **main Δ** | — |
| `tools/train_span_detector.py` **main** | — |
| `tools/train_span_v14.py` **main** | — |
| `tools/train_span_v15.py` **main** | — |
| `tools/train_stacker_v11.py` **main** | — |
| `tools/train_stages.py` **main** | — |
| `tools/train_v16.py` **main** | — |
| `tools/train_v16_rank.py` **main** | — |
| `tools/train_whole_gate_v10.py` **main** | — |
| `tools/training_registry.py` | — |
| `tools/translate_ragtruth.py` **main** | — |
| `tools/translate_ragtruth_actions.py` **main Δ** | — |
| `tools/trigger_narrow_v7.py` **main** | — |
| `tools/tune_boundaries.py` | — |
| `tools/tune_decode.py` **main** | — |
| `tools/tune_decode_grid.py` **main** | — |
| `tools/tune_lexical_grid.py` **main** | — |
| `tools/tune_precision.py` | — |
| `tools/tune_schemes.py` **main** | — |
| `tools/tune_token_grid.py` **main** | — |
| `tools/tune_type_thresholds.py` | — |
| `tools/type_scorers_v6_next.py` | — |
| `tools/v11_lab.py` **main Δ** | — |
| `tools/v11_ranker.py` **main** | — |
| `tools/v7_ac_collect.py` | — |
| `tools/v7_ac_evidence_reader.py` | — |
| `tools/v7_ac_saved_evidence.py` | — |
| `tools/v7_checkpoint.py` | — |
| `tools/v7_common_artifacts.py` | — |
| `tools/v7_common_collect.py` | — |
| `tools/v7_common_fit.py` | — |
| `tools/v7_common_science.py` | — |
| `tools/v7_diagnostics.py` | — |
| `tools/v7_dispatch_amendment.py` | — |
| `tools/v7_engineering_pilot.py` | — |
| `tools/v7_engineering_pilot_002.py` | — |
| `tools/v7_evidence.py` | — |
| `tools/v7_frozen_val.py` | — |
| `tools/v7_integrity.py` | — |
| `tools/v7_learning.py` | — |
| `tools/v7_learning_recipes.py` | — |
| `tools/v7_legal_prepare.py` | — |
| `tools/v7_legal_python_archive.py` | — |
| `tools/v7_legal_transport.py` | — |
| `tools/v7_next_common_wave.py` | — |
| `tools/v7_next_product_sweep.py` | — |
| `tools/v7_parallel_product_sweep.py` | — |
| `tools/v7_pilot_002_evidence.py` | — |
| `tools/v7_pilot_diagnostic.py` | — |
| `tools/v7_pilot_evidence.py` | — |
| `tools/v7_prepare_synthetic.py` | — |
| `tools/v7_quantization_diagnostic.py` | — |
| `tools/v7_runtime_continuation.py` | — |
| `tools/v7_selection_calibration.py` | — |

</details>

<details>
<summary>tools/ · 4 из 4 · v7_selection_fit.py … windows_test_support.py — было 56, добавлено 16, изменено 0</summary>

| Существовало до | Добавлено или изменено |
|---|---|
| `tools/v7_selection_fit.py` | — |
| `tools/v7_span_mechanism_diagnostic.py` | — |
| `tools/v7_train.py` | — |
| `tools/v7_train_inputs.py` | — |
| `tools/v7_training_infrastructure.py` | — |
| `tools/v7_wave2.py` | — |
| `tools/v7_wave2_handoff_diagnostic.py` | — |
| `tools/v7_wave2_journal_observation.py` | — |
| `tools/v7_wave2_log_audit.py` | — |
| `tools/v7_wave2_recipes.py` | — |
| `tools/v7_wave2_recovery.py` | — |
| `tools/v7_wave2_results.py` | — |
| `tools/v7_wave3.py` | — |
| `tools/v7_wave3_budget40.py` | — |
| `tools/v7_wave4.py` | — |
| `tools/v7_wave4_fusion.py` | — |
| `tools/v7_wave5.py` | — |
| `tools/v7_wave5_augmentation.py` | — |
| `tools/v7_wave5_close.py` | — |
| `tools/v7_wave5_collect.py` | — |
| `tools/v7_wave5_finish.py` | — |
| `tools/v7_wave5_fit.py` | — |
| `tools/v7_wave5_historical.py` | — |
| `tools/v7_wave5_last_close.py` | — |
| `tools/v7_wave5_mechanical_close.py` | — |
| `tools/v7_wave5_missing_augmentation.py` | — |
| `tools/v7_wave5_qc_recovery.py` | — |
| `tools/v7_wave5_val.py` | — |
| `tools/v7_wave6_archive_diagnostic.py` | — |
| `tools/v7_wave6_common.py` | — |
| `tools/v7_wave6_diagnostics.py` | — |
| `tools/v7_wave6_finish.py` | — |
| `tools/v7_wave6_finish_self.py` | — |
| `tools/v7_wave6_finish_successor.py` | — |
| `tools/v7_wave6_legal_metadata.py` | — |
| `tools/v7_wave6_readonly_trace.py` | — |
| `tools/v7_wave6_recovery.py` | — |
| `tools/v7_wave6_self.py` | — |
| `tools/v7_wave7_error_navigation.py` | — |
| `tools/v7_wave7_input_repairs.py` | — |
| `tools/v7_wave7_legal_resources.py` | — |
| `tools/v7_wave7_selection.py` | — |
| `tools/v7_wave7_selection_continue.py` | — |
| `tools/v7_wave7_selection_test_context.py` | — |
| `tools/v7_wave8_fixed_policy_gate.py` | — |
| `tools/v7_window_mechanics.py` | — |
| `tools/variants_v27.py` **main** | — |
| `tools/verify_contract_share.py` | — |
| `tools/verify_encoder_training.py` | — |
| `tools/verify_feature_equivalence.py` | — |
| `tools/verify_model_delivery.py` | — |
| `tools/verify_package.py` | — |
| `tools/verify_pin_v26.py` **main** | — |
| `tools/verify_share_calibration.py` | — |
| `tools/verify_training.py` | — |
| — | `tools/veto28_fit.py` |
| — | `tools/veto28_full.py` |
| — | `tools/veto28_inputs.py` |
| — | `tools/veto28_lock.json` |
| — | `tools/veto28_mask.py` |
| — | `tools/veto28_measure.py` |
| — | `tools/veto28_predict.py` |
| — | `tools/veto28_select.py` |
| — | `tools/vote27_fit.py` |
| — | `tools/vote27_lock.json` |
| — | `tools/vote27_uncertainty.py` |
| — | `tools/window_control.py` |
| — | `tools/window_data.py` |
| — | `tools/window_speed.py` |
| — | `tools/window_study.py` |
| `tools/windows_passport.py` | — |
| — | `tools/windows_test_support.py` |

</details>

<details>
<summary>tests/ — было 221, добавлено 5, изменено 3</summary>

| Существовало до | Добавлено или изменено |
|---|---|
| `tests/conftest.py` | — |
| `tests/fixtures/multierror_dev_v3.json` | — |
| `tests/fixtures/p42-public-held.jsonl` | — |
| `tests/fixtures/semantic_acceptance.json` | — |
| `tests/fixtures/semantic_dev_v1.json` | — |
| `tests/fixtures/v7-wave6/ruslawod-data.txt` | — |
| `tests/fixtures/v7-wave6/ruslawod-md5sum.txt` | — |
| `tests/isolation/sitecustomize.py` | — |
| `tests/isolation/unit_data_guard.py` | — |
| `tests/test_api.py` **main Δ** | — |
| `tests/test_assertions.py` | — |
| `tests/test_auto_label_qc_plan_v6.py` | — |
| `tests/test_auto_v6_evidence.py` | — |
| `tests/test_auxiliary_adapters_v6.py` | — |
| `tests/test_auxiliary_census_v6.py` | — |
| `tests/test_auxiliary_experiment_v6.py` | — |
| `tests/test_auxiliary_qc_v6.py` | — |
| `tests/test_auxiliary_registry_v6.py` | — |
| `tests/test_bootstrap_v6.py` | — |
| `tests/test_calibration.py` **main Δ** | — |
| `tests/test_campaign_augmentation.py` | — |
| `tests/test_candidates.py` **main** | — |
| `tests/test_checkout_resources.py` | — |
| `tests/test_ci_evidence.py` | — |
| `tests/test_ci_policy.py` | — |
| `tests/test_cli.py` **main Δ** | — |
| `tests/test_compiled_encoder.py` | — |
| `tests/test_contract40_completion_v6.py` | — |
| `tests/test_contract40_existing_audit_v6.py` | — |
| `tests/test_contract40_reporting_v6.py` | — |
| `tests/test_contract40_v6.py` | — |
| `tests/test_contract_share.py` | — |
| `tests/test_convert_rufacts.py` **main** | — |
| `tests/test_coordinate_signatures_v6.py` | — |
| `tests/test_data_freeze.py` | — |
| `tests/test_decode.py` **main** | — |
| `tests/test_detector.py` **main** | — |
| `tests/test_detector_boundaries.py` | — |
| `tests/test_detector_candidates.py` | — |
| `tests/test_detector_gate_sweep.py` | — |
| `tests/test_detector_thresholds.py` | — |
| `tests/test_encoder_adapter.py` | — |
| `tests/test_encoder_swap_training.py` | — |
| `tests/test_encoder_training.py` | — |
| `tests/test_engine_speed.py` | — |
| `tests/test_ensemble.py` | — |
| `tests/test_entity_support.py` | — |
| `tests/test_evaluate.py` **main** | — |
| `tests/test_exact_runtime_accelerators.py` | — |
| `tests/test_exe_metadata.py` | — |
| — | `tests/test_extent.py` |
| `tests/test_fast_features.py` | — |
| `tests/test_final_campaign_v6.py` | — |
| `tests/test_final_numeric_v6.py` | — |
| `tests/test_fnfp_campaign.py` | — |
| `tests/test_fresh_ranker.py` | — |
| `tests/test_human_handback_observability_v6.py` | — |
| `tests/test_label_qc_auto_v6.py` | — |
| `tests/test_levers_learning_v6.py` | — |
| `tests/test_levers_preparation_v6.py` | — |
| `tests/test_levers_receipt_v6.py` | — |
| `tests/test_levers_registry_v6.py` | — |
| `tests/test_levers_runtime_v6.py` | — |
| `tests/test_lexfeat.py` **main Δ** | — |
| `tests/test_locate.py` **main** | — |
| `tests/test_logic_support.py` | — |
| `tests/test_lt.py` **main** | — |
| — | `tests/test_measurement_delivery.py` |
| `tests/test_metrics_governance.py` | — |
| `tests/test_model_dashboard.py` | — |
| `tests/test_model_evaluation_guard.py` | — |
| `tests/test_model_features.py` **main** | — |
| `tests/test_model_head_binding.py` | Изменён `tests/test_model_head_binding.py` |
| `tests/test_model_runtime_cache.py` | Изменён `tests/test_model_runtime_cache.py` |
| `tests/test_model_score.py` **main** | — |
| `tests/test_model_token_semantics.py` | — |
| `tests/test_module.py` **main Δ** | — |
| `tests/test_multierror_selection.py` | — |
| `tests/test_multispan.py` | — |
| `tests/test_negative_results_dossier.py` | — |
| `tests/test_new_human_transport_v6.py` | — |
| `tests/test_new_human_v6.py` | — |
| `tests/test_new_human_v6_browser.py` | — |
| `tests/test_new_human_v6_entrypoint.py` | — |
| `tests/test_new_human_v6_followup.py` | — |
| `tests/test_normalize_exact.py` | — |
| `tests/test_oof_v6.py` | — |
| `tests/test_operating_point.py` | — |
| `tests/test_p36_engineering.py` | — |
| `tests/test_p43_held_features.py` | — |
| `tests/test_p52_factmap.py` | — |
| `tests/test_p54_factmap_v2.py` | — |
| `tests/test_package.py` **main Δ** | — |
| `tests/test_pair_verifier.py` | — |
| `tests/test_paired_runtime_cache.py` | — |
| `tests/test_precision.py` | — |
| `tests/test_prepare_v6_next.py` | — |
| — | `tests/test_probe32.py` |
| `tests/test_protected_access.py` | — |
| `tests/test_protocol.py` | — |
| `tests/test_qc.py` **main** | — |
| `tests/test_qc_ablation_v6.py` | — |
| `tests/test_qc_completion_failure_trace_v6.py` | — |
| `tests/test_qc_forward_global_actor_v6.py` | — |
| `tests/test_qc_ordinary_v6.py` | — |
| `tests/test_qc_plaintext_rebuild_v6.py` | — |
| `tests/test_qc_preflight_completion_v6.py` | — |
| `tests/test_qc_preflight_diagnosis_v6.py` | — |
| `tests/test_qc_target_completion_v6.py` | — |
| `tests/test_qc_train_transport_v6.py` | — |
| `tests/test_qc_transport_feasibility_v6.py` | — |
| `tests/test_quantized_encoder.py` | — |
| `tests/test_ragtruth.py` **main** | — |
| `tests/test_ranker.py` **main Δ** | — |
| `tests/test_regression_summary.py` | — |
| `tests/test_report.py` **main** | — |
| `tests/test_review_gold_v6.py` | — |
| `tests/test_ru_clause_gen_v19.py` **main Δ** | — |
| `tests/test_runtime_exact_reuse.py` | — |
| `tests/test_runtime_provenance.py` | — |
| `tests/test_runtime_repair_ci.py` | — |
| `tests/test_selective_recall_ci.py` | — |
| `tests/test_selective_refinement.py` | — |
| `tests/test_semantic_acceptance.py` | — |
| `tests/test_semantic_dev_fixture.py` | — |
| `tests/test_session_v5_control.py` | — |
| `tests/test_snap.py` **main** | — |
| `tests/test_span_confidence.py` | — |
| `tests/test_span_coordinates.py` | — |
| `tests/test_span_detector.py` **main** | — |
| `tests/test_span_sampler.py` **main** | — |
| `tests/test_split.py` **main** | — |
| `tests/test_splits.py` **main** | — |
| `tests/test_stage1_modern_encoder.py` | — |
| `tests/test_stage1_report.py` | — |
| `tests/test_stage1_tradeoff.py` | — |
| `tests/test_stage_train.py` **main** | — |
| — | `tests/test_tail33.py` |
| `tests/test_token_ranges.py` | — |
| `tests/test_training_evidence.py` | — |
| `tests/test_training_registry.py` | — |
| `tests/test_translation_bundle_v6.py` | — |
| `tests/test_types.py` **main** | — |
| `tests/test_unit_data_guard.py` | Изменён `tests/test_unit_data_guard.py` |
| `tests/test_v26_runtime.py` **main Δ** | — |
| `tests/test_v6_next_experiment_receipt.py` | — |
| `tests/test_v6_next_learning.py` | — |
| `tests/test_v6_next_noise_receipt.py` | — |
| `tests/test_v6_oof_receipts.py` | — |
| `tests/test_v7_ac_saved_evidence.py` | — |
| `tests/test_v7_budget_selection.py` | — |
| `tests/test_v7_checkpoint.py` | — |
| `tests/test_v7_clause_decoding.py` | — |
| `tests/test_v7_common_artifacts.py` | — |
| `tests/test_v7_common_collect.py` | — |
| `tests/test_v7_common_fit.py` | — |
| `tests/test_v7_common_schedule.py` | — |
| `tests/test_v7_decoding.py` | — |
| `tests/test_v7_diagnostics.py` | — |
| `tests/test_v7_engineering_pilot.py` | — |
| `tests/test_v7_engineering_pilot_002.py` | — |
| `tests/test_v7_fit_engine.py` | — |
| `tests/test_v7_goldstyle_histogram.py` | — |
| `tests/test_v7_greedy_set_spec.py` | — |
| `tests/test_v7_inputs.py` | — |
| `tests/test_v7_integrity.py` | — |
| `tests/test_v7_learning.py` | — |
| `tests/test_v7_learning_recipes.py` | — |
| `tests/test_v7_legal_distortions.py` | — |
| `tests/test_v7_legal_prepare.py` | — |
| `tests/test_v7_legal_python_archive.py` | — |
| `tests/test_v7_legal_source_policy.py` | — |
| `tests/test_v7_legal_transport.py` | — |
| `tests/test_v7_multiview_stacking.py` | — |
| `tests/test_v7_next_product_sweep.py` | — |
| `tests/test_v7_parallel_product_results.py` | — |
| `tests/test_v7_parallel_product_sweep.py` | — |
| `tests/test_v7_preparation.py` | — |
| `tests/test_v7_product_sweep.py` | — |
| `tests/test_v7_runtime_continuation.py` | — |
| `tests/test_v7_selection_repair.py` | — |
| `tests/test_v7_self_input_qc.py` | — |
| `tests/test_v7_self_score_qc.py` | — |
| `tests/test_v7_span_mechanism_diagnostic.py` | — |
| `tests/test_v7_stacking.py` | — |
| `tests/test_v7_streaming_mil.py` | — |
| `tests/test_v7_synthetic.py` | — |
| `tests/test_v7_token_labels.py` | — |
| `tests/test_v7_token_model.py` | — |
| `tests/test_v7_train_inputs.py` | — |
| `tests/test_v7_training_infrastructure.py` | — |
| `tests/test_v7_wave2.py` | — |
| `tests/test_v7_wave2_handoff_diagnostic.py` | — |
| `tests/test_v7_wave2_recovery.py` | — |
| `tests/test_v7_wave5.py` | — |
| `tests/test_v7_wave5_augmentation.py` | — |
| `tests/test_v7_wave5_boundary.py` | — |
| `tests/test_v7_wave5_close.py` | — |
| `tests/test_v7_wave5_finish.py` | — |
| `tests/test_v7_wave5_fit.py` | — |
| `tests/test_v7_wave5_last_close.py` | — |
| `tests/test_v7_wave5_last_close_bootstrap.py` | — |
| `tests/test_v7_wave5_mechanical_close.py` | — |
| `tests/test_v7_wave6_archive_diagnostic.py` | — |
| `tests/test_v7_wave6_common.py` | — |
| `tests/test_v7_wave6_diagnostics.py` | — |
| `tests/test_v7_wave6_finish.py` | — |
| `tests/test_v7_wave6_legal_metadata.py` | — |
| `tests/test_v7_wave6_readonly_trace.py` | — |
| `tests/test_v7_wave6_recovery.py` | — |
| `tests/test_v7_wave6_self_training.py` | — |
| `tests/test_v7_wave7_error_navigation.py` | — |
| `tests/test_v7_wave7_error_results.py` | — |
| `tests/test_v7_wave7_input_repairs.py` | — |
| `tests/test_v7_wave7_legal_resources.py` | — |
| `tests/test_v7_wave7_selection.py` | — |
| `tests/test_v7_wave7_selection_continue.py` | — |
| `tests/test_v7_wave7_selection_integration.py` | — |
| `tests/test_v7_wave8_fixed_policy_gate.py` | — |
| `tests/test_v7_window_scope.py` | — |
| `tests/test_v7_windows.py` | — |
| — | `tests/test_veto28.py` |
| `tests/test_weights.py` **main** | — |
| `tests/test_windows_passport.py` | — |
| `tests/tiny_model.py` **main** | — |
| `tests/v7_authored_training.py` | — |

</details>

<details>
<summary>delivery117812/ — было 0, добавлено 17, изменено 0</summary>

| Существовало до | Добавлено или изменено |
|---|---|
| — | `delivery117812/README.md` |
| — | `delivery117812/__init__.py` |
| — | `delivery117812/__main__.py` |
| — | `delivery117812/artifacts/package.json` |
| — | `delivery117812/artifacts/spanver-0.2.0.zip` |
| — | `delivery117812/package.sha256` |
| — | `delivery117812/spanver/__init__.py` |
| — | `delivery117812/spanver/api.py` |
| — | `delivery117812/spanver/cli.py` |
| — | `delivery117812/spanver/model_score.py` |
| — | `delivery117812/spanver/module.py` |
| — | `delivery117812/tests/conftest.py` |
| — | `delivery117812/tests/isolation/unit_data_guard.py` |
| — | `delivery117812/tools/build_extent.py` |
| — | `delivery117812/tools/build_package.py` |
| — | `delivery117812/tools/extent_predict.py` |
| — | `delivery117812/tools/protocol_common.py` |

</details>

<details>
<summary>Dataset/ — было 20, добавлено 0, изменено 0</summary>

| Существовало до | Добавлено или изменено |
|---|---|
| `Dataset/1_rushallu_rag_gold/ruscibench-rag.csv` **main** | — |
| `Dataset/1_rushallu_rag_gold/sberquad-rag.csv` **main** | — |
| `Dataset/2_rushallu_rag_pairs/ruscibench-train-rag.parquet` **main** | — |
| `Dataset/2_rushallu_rag_pairs/sberquad-train-rag.parquet` **main** | — |
| `Dataset/3_rufacts/rufacts_train.json` **main** | — |
| `Dataset/3_rufacts/rufacts_val.json` **main** | — |
| `Dataset/5_ruscifact/ruscifact_train.parquet` **main** | — |
| `Dataset/5_ruscifact/ruscifact_val.parquet` **main** | — |
| `Dataset/6_sberquad/sberquad_train.parquet` **main** | — |
| `Dataset/7_ruscibench/ru_sci_bench_ru.parquet` **main** | — |
| `Dataset/RAGTruth_en/README.md` **main** | — |
| `Dataset/RAGTruth_en/response.jsonl` **main** | — |
| `Dataset/RAGTruth_en/source_info.jsonl` **main** | — |
| `Dataset/RAGTruth_ru/README.md` **main** | — |
| `Dataset/RAGTruth_ru/ragtruth_ru.jsonl` **main** | — |
| `Dataset/RAGTruth_ru/ragtruth_ru_negative.jsonl` **main** | — |
| `Dataset/RuFacts/README.md` **main** | — |
| `Dataset/RuFacts/train_with_spans.json` **main** | — |
| `Dataset/RuFacts/val_with_spans.json` **main** | — |
| `Dataset/mFAVA_ru/test.json` **main** | — |

</details>

<details>
<summary>data/ · 1 из 2 · README.md … v7_manual_bootstrap_scope_receipt.json — было 230, добавлено 0, изменено 2</summary>

| Существовало до | Добавлено или изменено |
|---|---|
| `data/README.md` | — |
| `data/access-audit.json` | — |
| `data/access_evidence.json` | — |
| `data/auxiliary_experiment_v6_plan.json` | — |
| `data/auxiliary_experiment_v6_receipt.json` | — |
| `data/auxiliary_registry_v6_approval.json` | — |
| `data/auxiliary_sources_v6.json` | — |
| `data/ci_metrics_inputs.json` | Изменён `data/ci_metrics_inputs.json` |
| `data/ci_test_ownership.json` | Изменён `data/ci_test_ownership.json` |
| `data/ci_v6_sealed_evidence.json` | — |
| `data/ci_v7_test_supersession.json` | — |
| `data/decoder_selection_evidence.json` | — |
| `data/encoder_candidate_verification.json` | — |
| `data/encoder_evidence.json` | — |
| `data/freeze_evidence.json` | — |
| `data/frozen_manifest.json` | — |
| `data/levers_v6_plan.json` | — |
| `data/levers_v6_preparation_receipt.json` | — |
| `data/levers_v6_registry_approval.json` | — |
| `data/levers_v6_study_plan.json` | — |
| `data/levers_v6_study_receipt.json` | — |
| `data/lexical_candidate_verification.json` | — |
| `data/model_head_evidence.json` | — |
| `data/model_session_v5_freeze.json` | — |
| `data/model_session_v6_plan.json` | — |
| `data/p1a3_ac_evidence_plan.json` | — |
| `data/p2_ac_evidence_plan.json` | — |
| `data/protected_fingerprints.json` | — |
| `data/qc.json` | — |
| `data/share_calibration_evidence.json` | — |
| `data/stage1_modern_encoder_initial_plan.json` | — |
| `data/stage1_modern_encoder_plan.json` | — |
| `data/stage1_modern_encoder_receipt.json` | — |
| `data/stage1_modern_encoder_technical_amendment.json` | — |
| `data/stage1_modern_fixtures_receipt.json` | — |
| `data/stage1_modern_preflight_receipt.json` | — |
| `data/stage1_registration_PR_scope_audit.json` | — |
| `data/stage1_registration_technical.json` | — |
| `data/stage1_report_fixtures_receipt.json` | — |
| `data/stage1_report_p0_receipt.json` | — |
| `data/stage1_report_receipt.json` | — |
| `data/stage1_report_terminal_fixtures_receipt.json` | — |
| `data/stage1_requirements.json` | — |
| `data/stage1_tradeoff_fixtures_receipt.json` | — |
| `data/stage1_tradeoff_plan.json` | — |
| `data/stage1_tradeoff_receipt.json` | — |
| `data/training_evidence.json` | — |
| `data/v6_ai250/arbitration.json` | — |
| `data/v6_ai250/blind-input.json` | — |
| `data/v6_ai250/final.jsonl` | — |
| `data/v6_ai250/pass-A.jsonl` | — |
| `data/v6_ai250/pass-B.jsonl` | — |
| `data/v6_ai250/progress.json` | — |
| `data/v6_ai250/seal-A.json` | — |
| `data/v6_ai250/seal-B.json` | — |
| `data/v6_authored_browser_incident.json` | — |
| `data/v6_auto_label_qc_fixtures_receipt.json` | — |
| `data/v6_auto_label_qc_plan.json` | — |
| `data/v6_auto_label_qc_receipt.json` | — |
| `data/v6_auto_transport.pub.pem` | — |
| `data/v6_automatic_legacy_PR_scope_incident.json` | — |
| `data/v6_contract40_authored_receipt.json` | — |
| `data/v6_contract40_completion_authored_incident.json` | — |
| `data/v6_contract40_completion_authorization.json` | — |
| `data/v6_contract40_completion_execution.json` | — |
| `data/v6_contract40_completion_fixtures_receipt.json` | — |
| `data/v6_contract40_completion_plan.json` | — |
| `data/v6_contract40_completion_receipt.json` | — |
| `data/v6_contract40_execution_log.json` | — |
| `data/v6_contract40_failure_audit_incident.json` | — |
| `data/v6_contract40_failure_audit_plan.json` | — |
| `data/v6_contract40_failure_audit_receipt.json` | — |
| `data/v6_contract40_plan.json` | — |
| `data/v6_contract40_pre_fit_incidents.json` | — |
| `data/v6_contract40_preflight_receipt.json` | — |
| `data/v6_contract40_selection_receipt.json` | — |
| `data/v6_final_campaign/arbitrate-execution.json` | — |
| `data/v6_final_campaign/arbitrate-receipt.json` | — |
| `data/v6_final_campaign/completion-receipt.json` | — |
| `data/v6_final_campaign/export-execution.json` | — |
| `data/v6_final_campaign/export-receipt.json` | — |
| `data/v6_final_campaign/fixtures-receipt.json` | — |
| `data/v6_final_campaign/freeze-execution.json` | — |
| `data/v6_final_campaign/freeze-receipt.json` | — |
| `data/v6_final_campaign/numerical-continuation-legacy-PR-audit.json` | — |
| `data/v6_final_campaign/numerical-fixtures-execution.json` | — |
| `data/v6_final_campaign/numerical-fixtures-initial-execution.json` | — |
| `data/v6_final_campaign/numerical-fixtures-initial-receipt.json` | — |
| `data/v6_final_campaign/numerical-fixtures-receipt.json` | — |
| `data/v6_final_campaign/numerical-registration-legacy-PR-audit.json` | — |
| `data/v6_final_campaign/registration-legacy-PR-guard.json` | — |
| `data/v6_final_campaign/seal-A-execution.json` | — |
| `data/v6_final_campaign/seal-A-receipt.json` | — |
| `data/v6_final_campaign/seal-B-execution.json` | — |
| `data/v6_final_campaign/seal-B-receipt.json` | — |
| `data/v6_final_campaign/silver-execution.json` | — |
| `data/v6_final_campaign/silver-preflight-execution.json` | — |
| `data/v6_final_campaign/silver-preflight-receipt.json` | — |
| `data/v6_final_campaign/silver-receipt.json` | — |
| `data/v6_final_campaign/stack-execution.json` | — |
| `data/v6_final_campaign/stack-receipt.json` | — |
| `data/v6_final_campaign/val-execution.json` | — |
| `data/v6_final_campaign/val-receipt.json` | — |
| `data/v6_final_campaign_authorization.json` | — |
| `data/v6_final_campaign_plan.json` | — |
| `data/v6_final_numerical_initial_plan.json` | — |
| `data/v6_final_numerical_plan.json` | — |
| `data/v6_final_numerical_serialization_amendment.json` | — |
| `data/v6_historical_rebaseline_inventory.json` | — |
| `data/v6_human_entrypoint_validation_receipt.json` | — |
| `data/v6_human_proposal_receipt.json` | — |
| `data/v6_next_experiment_plan.json` | — |
| `data/v6_next_experiment_receipt.json` | — |
| `data/v6_next_noise_plan.json` | — |
| `data/v6_next_noise_receipt.json` | — |
| `data/v6_next_preparation_approval.json` | — |
| `data/v6_next_prepare_plan.json` | — |
| `data/v6_oof_confirmation_receipt.json` | — |
| `data/v6_oof_plan.json` | — |
| `data/v6_oof_pre_fit_incidents.json` | — |
| `data/v6_oof_selection_receipt.json` | — |
| `data/v6_ordinary_registration_PR_guard_receipt.json` | — |
| `data/v6_plaintext_curator_authorization.json` | — |
| `data/v6_qc_ablation_authored_incident.json` | — |
| `data/v6_qc_ablation_execution.json` | — |
| `data/v6_qc_ablation_fixtures_receipt.json` | — |
| `data/v6_qc_ablation_path_completion_fixtures_receipt.json` | — |
| `data/v6_qc_ablation_plan.json` | — |
| `data/v6_qc_ablation_preflight_completion_execution.json` | — |
| `data/v6_qc_ablation_preflight_completion_receipt.json` | — |
| `data/v6_qc_ablation_preflight_completion_transport.json` | — |
| `data/v6_qc_ablation_preflight_execution.json` | — |
| `data/v6_qc_ablation_preflight_receipt.json` | — |
| `data/v6_qc_ablation_receipt.json` | — |
| `data/v6_qc_ablation_target_fixtures_receipt.json` | — |
| `data/v6_qc_ablation_target_preflight_execution.json` | — |
| `data/v6_qc_ablation_target_preflight_receipt.json` | — |
| `data/v6_qc_completion_failure_trace_plan.json` | — |
| `data/v6_qc_completion_failure_trace_receipt.json` | — |
| `data/v6_qc_forward_global_actor_fixtures_receipt.json` | — |
| `data/v6_qc_forward_global_actor_plan.json` | — |
| `data/v6_qc_ordinary_authored_incident.json` | — |
| `data/v6_qc_ordinary_fixtures_receipt.json` | — |
| `data/v6_qc_ordinary_plan.json` | — |
| `data/v6_qc_plaintext_authored_incident.json` | — |
| `data/v6_qc_plaintext_fixtures_receipt.json` | — |
| `data/v6_qc_plaintext_plan.json` | — |
| `data/v6_qc_plaintext_rebuild_execution.json` | — |
| `data/v6_qc_plaintext_rebuild_receipt.json` | — |
| `data/v6_qc_preflight_completion_plan.json` | — |
| `data/v6_qc_preflight_diagnosis_authorization.json` | — |
| `data/v6_qc_preflight_diagnosis_execution.json` | — |
| `data/v6_qc_preflight_diagnosis_plan.json` | — |
| `data/v6_qc_preflight_diagnosis_receipt.json` | — |
| `data/v6_qc_preflight_path_repair.json` | — |
| `data/v6_qc_target_completion_authorization.json` | — |
| `data/v6_qc_target_completion_plan.json` | — |
| `data/v6_qc_target_completion_transport_blocker.json` | — |
| `data/v6_qc_transport_authored_incident.json` | — |
| `data/v6_qc_transport_feasibility_plan.json` | — |
| `data/v6_qc_transport_feasibility_receipt.json` | — |
| `data/v6_qc_transport_session_access_probe.json` | — |
| `data/v6_qc_transport_storage_authorization.json` | — |
| `data/v7_additional_research_provenance.json` | — |
| `data/v7_data_preparation_initial_plan.json` | — |
| `data/v7_data_preparation_plan.json` | — |
| `data/v7_diagnostic_registration_PR_scope_audit.json` | — |
| `data/v7_engineering_002_fixtures_receipt.json` | — |
| `data/v7_engineering_002_pilot_receipt.json` | — |
| `data/v7_engineering_fixtures_receipt.json` | — |
| `data/v7_engineering_pilot_002_initial_plan.json` | — |
| `data/v7_engineering_pilot_002_plan.json` | — |
| `data/v7_engineering_pilot_initial_plan.json` | — |
| `data/v7_engineering_pilot_plan.json` | — |
| `data/v7_engineering_pilot_receipt.json` | — |
| `data/v7_engineering_registration_PR_scope_audit.json` | — |
| `data/v7_integrity_PR_scope_receipt.json` | — |
| `data/v7_integrity_fixtures_receipt.json` | — |
| `data/v7_integrity_initial_plan.json` | — |
| `data/v7_integrity_plan.json` | — |
| `data/v7_integrity_quantization_receipt.json` | — |
| `data/v7_learning_diagnostic_001_receipt.json` | — |
| `data/v7_learning_diagnostic_001_status.json` | — |
| `data/v7_learning_direct_runs.json` | — |
| `data/v7_learning_extension_receipt.json` | — |
| `data/v7_learning_generation_receipt.json` | — |
| `data/v7_learning_parallel_wave_001.json` | — |
| `data/v7_learning_shared_pretrain_001.json` | — |
| `data/v7_learning_small_ce_001_receipt.json` | — |
| `data/v7_learning_small_ce_prefix_001_receipt.json` | — |
| `data/v7_learning_wave1_001_receipt.json` | — |
| `data/v7_learning_wave1_partial_counts_001.json` | — |
| `data/v7_learning_wave2_001_handoff_diagnostic_receipt.json` | — |
| `data/v7_learning_wave2_001_observation.json` | — |
| `data/v7_learning_wave2_001_plan.json` | — |
| `data/v7_learning_wave2_001_prefix_receipt.json` | — |
| `data/v7_learning_wave2_001_status.json` | — |
| `data/v7_learning_wave2_002_code_receipt.json` | — |
| `data/v7_learning_wave2_002_plan.json` | — |
| `data/v7_learning_wave2_002_zero_IO_failure_receipt.json` | — |
| `data/v7_learning_wave2_003_code_receipt.json` | — |
| `data/v7_learning_wave2_003_plan.json` | — |
| `data/v7_learning_wave2_003_pre_restore_failure_receipt.json` | — |
| `data/v7_learning_wave2_003_style_preflight_receipt.json` | — |
| `data/v7_learning_wave2_004_code_receipt.json` | — |
| `data/v7_learning_wave2_004_observation.json` | — |
| `data/v7_learning_wave2_004_plan.json` | — |
| `data/v7_learning_wave2_complete_receipt.json` | — |
| `data/v7_learning_wave2_results.json` | — |
| `data/v7_learning_wave3_budget40_amendment.json` | — |
| `data/v7_learning_wave3_budget40_launch.json` | — |
| `data/v7_learning_wave3_complete_receipt.json` | — |
| `data/v7_learning_wave3_launch.json` | — |
| `data/v7_learning_wave4_fusion_complete_receipt.json` | — |
| `data/v7_learning_wave4_fusion_launch.json` | — |
| `data/v7_learning_wave4_fusion_plan.json` | — |
| `data/v7_learning_wave5_close_execution_receipt.json` | — |
| `data/v7_learning_wave5_close_plan.json` | — |
| `data/v7_learning_wave5_execution_receipt.json` | — |
| `data/v7_learning_wave5_finish_execution_receipt.json` | — |
| `data/v7_learning_wave5_finish_plan.json` | — |
| `data/v7_learning_wave5_plan.json` | — |
| `data/v7_learning_wave5_progress_receipt.json` | — |
| `data/v7_learning_wave5_verification_receipt.json` | — |
| `data/v7_legal_engineering_receipt.json` | — |
| `data/v7_legal_next_wave_plan.json` | — |
| `data/v7_legal_source_approval.json` | — |
| `data/v7_legal_source_exclusions.json` | — |
| `data/v7_legal_source_resolution.json` | — |
| `data/v7_manual_bootstrap_scope_receipt.json` | — |

</details>

<details>
<summary>data/ · 2 из 2 · v7_manual_controller_PR_scope_receipt.json … v7_working_token_product_profile.json — было 38, добавлено 0, изменено 0</summary>

| Существовало до | Добавлено или изменено |
|---|---|
| `data/v7_manual_controller_PR_scope_receipt.json` | — |
| `data/v7_manual_dispatch_bootstrap_amendment.json` | — |
| `data/v7_next_wave_token_product_plan.json` | — |
| `data/v7_parallel_product_sweep_plan.json` | — |
| `data/v7_preparation_fixtures_receipt.json` | — |
| `data/v7_preparation_registration_PR_scope_audit.json` | — |
| `data/v7_training_infrastructure_PR_scope_receipt.json` | — |
| `data/v7_training_infrastructure_fixtures_receipt.json` | — |
| `data/v7_training_infrastructure_initial_fixtures_receipt.json` | — |
| `data/v7_training_infrastructure_initial_plan.json` | — |
| `data/v7_training_infrastructure_plan.json` | — |
| `data/v7_upstream_provenance.json` | — |
| `data/v7_wave5_last_close_execution_receipt.json` | — |
| `data/v7_wave5_last_close_plan.json` | — |
| `data/v7_wave5_mechanical_close_plan.json` | — |
| `data/v7_wave5_mechanical_completion_authorization.json` | — |
| `data/v7_wave5_mechanical_completion_execution_receipt.json` | — |
| `data/v7_wave6_archive_diagnostic_plan.json` | — |
| `data/v7_wave6_authorization.json` | — |
| `data/v7_wave6_common_execution_receipt.json` | — |
| `data/v7_wave6_common_plan.json` | — |
| `data/v7_wave6_finish_plan.json` | — |
| `data/v7_wave6_finish_user_amendment.json` | — |
| `data/v7_wave6_readonly_trace_plan.json` | — |
| `data/v7_wave6_recovery_authorization.json` | — |
| `data/v7_wave6_recovery_plan.json` | — |
| `data/v7_wave6_recovery_terminal_receipt.json` | — |
| `data/v7_wave6_three_branch_authorization.json` | — |
| `data/v7_wave7_error_navigation_plan.json` | — |
| `data/v7_wave7_selection_fixture_authorization.json` | — |
| `data/v7_wave7_selection_fixture_plan.json` | — |
| `data/v7_wave7_selection_plan.json` | — |
| `data/v7_wave7_selection_user_amendment.json` | — |
| `data/v7_wave8_fixed_policy_gate_plan.json` | — |
| `data/v7_window_mechanics_fixtures_receipt.json` | — |
| `data/v7_window_mechanics_initial_plan.json` | — |
| `data/v7_window_mechanics_plan.json` | — |
| `data/v7_working_token_product_profile.json` | — |

</details>

<details>
<summary>artifacts/ · 1 из 2 · annotation_style_audit_v8.json … ranker_report.json — было 230, добавлено 0, изменено 0</summary>

| Существовало до | Добавлено или изменено |
|---|---|
| `artifacts/annotation_style_audit_v8.json` **main** | — |
| `artifacts/auc_curve_v25.json` **main** | — |
| `artifacts/auc_v27.json` **main** | — |
| `artifacts/auc_v27b.json` **main** | — |
| `artifacts/auc_v28.json` **main** | — |
| `artifacts/audit_ceiling_v9.json` **main** | — |
| `artifacts/audit_v24.json` **main** | — |
| `artifacts/baseline_flags_v5.pkl` **main** | — |
| `artifacts/baseline_v7.json` **main** | — |
| `artifacts/bioes_v6/report.json` **main** | — |
| `artifacts/bioes_v6/tagger.pkl` **main** | — |
| `artifacts/blend_v20.json` **main** | — |
| `artifacts/boost2_v29.json` **main** | — |
| `artifacts/boost_v29.json` **main** | — |
| `artifacts/boundary_adjust_hybrid_v11.json` **main** | — |
| `artifacts/boundary_adjust_mode_v11.json` **main** | — |
| `artifacts/boundary_adjust_v11.json` **main** | — |
| `artifacts/cached_sweep_v8.json` **main** | — |
| `artifacts/calibration_v16.json` **main** | — |
| `artifacts/cand_data_v25.json` **main** | — |
| `artifacts/cand_oof_v25.json` **main** | — |
| `artifacts/ce_data_v21.json` **main** | — |
| `artifacts/ce_decode_v21_3ep.json` **main** | — |
| `artifacts/ce_decode_v21_best.json` **main** | — |
| `artifacts/ce_decode_v22_frozen.json` **main** | — |
| `artifacts/ce_decode_v22_frozen8.json` **main** | — |
| `artifacts/ce_export_v21.json` **main** | — |
| `artifacts/ce_export_v23.json` **main** | — |
| `artifacts/ce_export_v25.json` **main** | — |
| `artifacts/ce_oof_v24.json` **main** | — |
| `artifacts/ce_oof_v24_all.json` **main** | — |
| `artifacts/ce_run_v22.json` **main** | — |
| `artifacts/ce_sweep_v21.json` **main** | — |
| `artifacts/ce_train_v21.json` **main** | — |
| `artifacts/ce_train_v21_best.json` **main** | — |
| `artifacts/ce_train_v21_long.json` **main** | — |
| `artifacts/ce_train_v21_smoke.json` **main** | — |
| `artifacts/ce_train_v22.json` **main** | — |
| `artifacts/ce_train_v22_frozen.json` **main** | — |
| `artifacts/ce_train_v22_frozen8.json` **main** | — |
| `artifacts/ce_train_v23_base.json` **main** | — |
| `artifacts/ce_train_v24_base.json` **main** | — |
| `artifacts/ce_train_v25.json` **main** | — |
| `artifacts/ce_train_v25_ablation.json` **main** | — |
| `artifacts/ce_train_v25_base.json` **main** | — |
| `artifacts/ce_train_v25_final_bce.json` **main** | — |
| `artifacts/ce_train_v25_listwise.json` **main** | — |
| `artifacts/ce_train_v28.json` **main** | — |
| `artifacts/checkpoints/feat5_1epoch_fold1/head.pt` **main** | — |
| `artifacts/checkpoints/feat5_1epoch_fold1/manifest.json` **main** | — |
| `artifacts/checkpoints/feat5_1epoch_fold1/state_dict_fp16.pt.gz` **main** | — |
| `artifacts/checkpoints/feat5_1epoch_fold1/tokenizer.json` **main** | — |
| `artifacts/checkpoints/feat5_1epoch_fold1/tokenizer_config.json` **main** | — |
| `artifacts/checkpoints/feat5_3epoch_fold1/head.pt` **main** | — |
| `artifacts/checkpoints/feat5_3epoch_fold1/manifest.json` **main** | — |
| `artifacts/checkpoints/feat5_3epoch_fold1/tokenizer.json` **main** | — |
| `artifacts/checkpoints/feat5_3epoch_fold1/tokenizer_config.json` **main** | — |
| `artifacts/claim_level_v26.json` **main** | — |
| `artifacts/clause_pseudo_v11.jsonl` **main** | — |
| `artifacts/clause_pseudo_v11_manifest.json` **main** | — |
| `artifacts/compliance.json` **main Δ** | — |
| `artifacts/conditional_add_v5.json` **main** | — |
| `artifacts/conditional_scores_v5.pkl` **main** | — |
| `artifacts/cv3_oof_predictions_v9.json` **main** | — |
| `artifacts/cv3_oof_v11.json` **main** | — |
| `artifacts/cv3_oof_v9.json` **main** | — |
| `artifacts/cv_gate_v3.json` **main** | — |
| `artifacts/cv_report_base.json` **main** | — |
| `artifacts/cv_report_base5.json` **main** | — |
| `artifacts/cv_report_feat5.json` **main** | — |
| `artifacts/cv_report_feat5_ep3.json` **main** | — |
| `artifacts/cv_report_feat5b.json` **main** | — |
| `artifacts/cv_report_focal.json` **main** | — |
| `artifacts/cv_report_hard5.json` **main** | — |
| `artifacts/cv_report_weight.json` **main** | — |
| `artifacts/data_audit_v24.json` **main** | — |
| `artifacts/decode_v11.json` **main** | — |
| `artifacts/deficit_v29.json` **main** | — |
| `artifacts/dual_decode_v11.json` **main** | — |
| `artifacts/embedding_rank_v5.json` **main** | — |
| `artifacts/embedding_v5_cache.pkl` **main** | — |
| `artifacts/encoder_weights_v22.json` **main** | — |
| `artifacts/ensemble.json` **main** | — |
| `artifacts/ensemble_split_v25.json` **main** | — |
| `artifacts/error_analysis_v24.json` **main** | — |
| `artifacts/error_analysis_v3.json` **main** | — |
| `artifacts/experiments_v4.json` **main** | — |
| `artifacts/final_report_117812.md` **main** | — |
| `artifacts/final_report_117812_v10.md` **main** | — |
| `artifacts/final_report_117812_v11.md` **main** | — |
| `artifacts/final_report_117812_v12.md` **main** | — |
| `artifacts/final_report_117812_v13.md` **main** | — |
| `artifacts/final_report_117812_v14.md` **main** | — |
| `artifacts/final_report_117812_v15.md` **main** | — |
| `artifacts/final_report_117812_v16.md` **main** | — |
| `artifacts/final_report_117812_v17.md` **main** | — |
| `artifacts/final_report_117812_v18.md` **main** | — |
| `artifacts/final_report_117812_v2.md` **main** | — |
| `artifacts/final_report_117812_v20.md` **main** | — |
| `artifacts/final_report_117812_v21.md` **main** | — |
| `artifacts/final_report_117812_v23.md` **main** | — |
| `artifacts/final_report_117812_v24.md` **main** | — |
| `artifacts/final_report_117812_v25.md` **main** | — |
| `artifacts/final_report_117812_v27.md` **main** | — |
| `artifacts/final_report_117812_v27b.md` **main** | — |
| `artifacts/final_report_117812_v28.md` **main** | — |
| `artifacts/final_report_117812_v29.md` **main** | — |
| `artifacts/final_report_117812_v3.md` **main** | — |
| `artifacts/final_report_117812_v4.md` **main** | — |
| `artifacts/final_report_117812_v5.md` **main** | — |
| `artifacts/final_report_117812_v6.md` **main** | — |
| `artifacts/final_report_117812_v7.md` **main** | — |
| `artifacts/final_report_117812_v8.md` **main** | — |
| `artifacts/final_report_117812_v9.md` **main** | — |
| `artifacts/fpr_sweep_v23.json` **main** | — |
| `artifacts/frozen_config.json` **main** | — |
| `artifacts/functional_tests.md` **main** | — |
| `artifacts/github_audit_v13.json` **main** | — |
| `artifacts/gold.jsonl` **main** | — |
| `artifacts/gold1200.jsonl` **main** | — |
| `artifacts/gold1200_report.json` **main** | — |
| `artifacts/gold1200_v2.jsonl` **main** | — |
| `artifacts/gold1200_v2_report.json` **main** | — |
| `artifacts/gold1200_v3.jsonl` **main** | — |
| `artifacts/gold1200_v3_manifest.json` **main** | — |
| `artifacts/gold_v3.jsonl` **main** | — |
| `artifacts/gpu_check_v21.json` **main** | — |
| `artifacts/hard_negative_v5.json` **main** | — |
| `artifacts/hard_negatives.jsonl` **main** | — |
| `artifacts/hard_report.json` **main** | — |
| `artifacts/linear_v20.json` **main** | — |
| `artifacts/listwise_boundary_model_v11.json` **main** | — |
| `artifacts/listwise_boundary_v11.json` **main** | — |
| `artifacts/listwise_full_model_v11.json` **main** | — |
| `artifacts/listwise_full_v11.json` **main** | — |
| `artifacts/listwise_groups_meta_v11.json` **main** | — |
| `artifacts/listwise_no_support_model_v11.json` **main** | — |
| `artifacts/listwise_no_support_v11.json` **main** | — |
| `artifacts/listwise_pseudo_model_v11.json` **main** | — |
| `artifacts/listwise_pseudo_v11.json` **main** | — |
| `artifacts/listwise_support_model_v11.json` **main** | — |
| `artifacts/listwise_support_v11.json` **main** | — |
| `artifacts/listwise_whole_model_v11.json` **main** | — |
| `artifacts/listwise_whole_v11.json` **main** | — |
| `artifacts/lm_features_v15.json` **main** | — |
| `artifacts/lm_features_v16.json` **main** | — |
| `artifacts/local_cv_report.json` **main** | — |
| `artifacts/local_hgb_v14.json` **main** | — |
| `artifacts/local_ranker_report.json` **main** | — |
| `artifacts/local_ranker_report_v3.json` **main** | — |
| `artifacts/local_ranker_report_v3_fold0.json` **main** | — |
| `artifacts/local_synth_v7/model.pkl` **main** | — |
| `artifacts/local_synth_v7/report.json` **main** | — |
| `artifacts/mfava_train_extra.jsonl` **main** | — |
| `artifacts/mfava_train_v2.jsonl` **main** | — |
| `artifacts/mfava_train_v3.jsonl` **main** | — |
| `artifacts/mfava_train_v3_fold0.jsonl` **main** | — |
| `artifacts/mfava_train_v3_fold1.jsonl` **main** | — |
| `artifacts/mfava_train_v3_fold2.jsonl` **main** | — |
| `artifacts/mfava_v16.json` **main** | — |
| `artifacts/mixed_w.json` **main** | — |
| `artifacts/mode_cut_v5.json` **main** | — |
| `artifacts/mode_gate_v5.json` **main** | — |
| `artifacts/module_report.json` **main** | — |
| `artifacts/neural_pointer_full3000_v10.log` **main** | — |
| `artifacts/neural_pointer_full3000b_v10/eval.log` **main** | — |
| `artifacts/neural_pointer_full3000b_v10/eval_full_dev.json` **main** | — |
| `artifacts/neural_pointer_full3000b_v10/last/config.json` **main** | — |
| `artifacts/neural_pointer_full3000b_v10/last/head.pt` **main** | — |
| `artifacts/neural_pointer_full3000b_v10/last/special_tokens_map.json` **main** | — |
| `artifacts/neural_pointer_full3000b_v10/last/tokenizer.json` **main** | — |
| `artifacts/neural_pointer_full3000b_v10/last/tokenizer_config.json` **main** | — |
| `artifacts/neural_pointer_full3000b_v10/last/vocab.txt` **main** | — |
| `artifacts/neural_pointer_full3000b_v10/report_full.json` **main** | — |
| `artifacts/neural_pointer_v9/best/config.json` **main** | — |
| `artifacts/neural_pointer_v9/best/head.pt` **main** | — |
| `artifacts/neural_pointer_v9/best/special_tokens_map.json` **main** | — |
| `artifacts/neural_pointer_v9/best/tokenizer.json` **main** | — |
| `artifacts/neural_pointer_v9/best/tokenizer_config.json` **main** | — |
| `artifacts/neural_pointer_v9/best/vocab.txt` **main** | — |
| `artifacts/neural_pointer_v9/eval_full_dev.json` **main** | — |
| `artifacts/neural_pointer_v9/report.json` **main** | — |
| `artifacts/new_data_v20/data.jsonl` **main** | — |
| `artifacts/new_data_v20/sources.json` **main** | — |
| `artifacts/new_data_v20/stats.json` **main** | — |
| `artifacts/new_data_v20/verify.json` **main** | — |
| `artifacts/oof_ranker_v17.json` **main** | — |
| `artifacts/oracle_recall_v4.json` **main** | — |
| `artifacts/oracle_v24.json` **main** | — |
| `artifacts/package.json` **main Δ** | — |
| `artifacts/pair_chosen_v12.json` **main** | — |
| `artifacts/pair_classifier_model_v12.json` **main** | — |
| `artifacts/pair_classifier_v12.json` **main** | — |
| `artifacts/pair_oof_v12.json` **main** | — |
| `artifacts/pair_report_v12.json` **main** | — |
| `artifacts/pair_sweep_v12.json` **main** | — |
| `artifacts/pair_sweep_v12b.json` **main** | — |
| `artifacts/pairwise_eval_v10.json` **main** | — |
| `artifacts/pairwise_train_v10.json` **main** | — |
| `artifacts/pairwise_weights_v10.json` **main** | — |
| `artifacts/pin_final_v29.json` **main** | — |
| `artifacts/pin_v26_status.json` **main** | — |
| `artifacts/port_logic_v13.json` **main** | — |
| `artifacts/qa_span_v6/decode_report.json` **main** | — |
| `artifacts/qa_span_v6/head.pt` **main** | — |
| `artifacts/qa_span_v6/report.json` **main** | — |
| `artifacts/qa_speed_v26.json` **main** | — |
| `artifacts/question_aware_v26.json` **main** | — |
| `artifacts/rag_aug_v9_report.json` **main** | — |
| `artifacts/ragtruth_examples_selftest.json` **main** | — |
| `artifacts/ragtruth_proj_v14.jsonl` **main** | — |
| `artifacts/ragtruth_report.json` **main** | — |
| `artifacts/ragtruth_ru/README.md` **main** | — |
| `artifacts/ragtruth_ru/align.log` **main** | — |
| `artifacts/ragtruth_ru/audit.json` **main** | — |
| `artifacts/ragtruth_ru/check_report.md` **main** | — |
| `artifacts/ragtruth_ru/data_ru.jsonl` **main** | — |
| `artifacts/ragtruth_ru/original_en.jsonl` **main** | — |
| `artifacts/ragtruth_ru/plan.json` **main** | — |
| `artifacts/ragtruth_ru/progress.json` **main** | — |
| `artifacts/ragtruth_ru/stats.json` **main** | — |
| `artifacts/ragtruth_ru/verify.json` **main** | — |
| `artifacts/ragtruth_ru_negative_selftest.jsonl` **main** | — |
| `artifacts/ragtruth_ru_selftest.jsonl` **main** | — |
| `artifacts/ranker_auc_v24.json` **main** | — |
| `artifacts/ranker_eval.json` **main** | — |
| `artifacts/ranker_eval_v1.json` **main** | — |
| `artifacts/ranker_eval_v2.json` **main** | — |
| `artifacts/ranker_features_v17.json` **main** | — |
| `artifacts/ranker_report.json` **main** | — |

</details>

<details>
<summary>artifacts/ · 2 из 2 · ranker_report_v1.json … whole_gate_v10.json — было 90, добавлено 0, изменено 0</summary>

| Существовало до | Добавлено или изменено |
|---|---|
| `artifacts/ranker_report_v1.json` **main** | — |
| `artifacts/ranker_report_v3.json` **main** | — |
| `artifacts/ranker_report_v3_fold0.json` **main** | — |
| `artifacts/ranker_train_v17.json` **main** | — |
| `artifacts/ranker_train_v20.json` **main** | — |
| `artifacts/ranker_weights_rag_aug_v9.json` **main** | — |
| `artifacts/ranker_weights_v3.json` **main** | — |
| `artifacts/ranker_weights_v3_fold0.json` **main** | — |
| `artifacts/ranking_analysis_v5.json` **main** | — |
| `artifacts/relative_decode_v10.json` **main** | — |
| `artifacts/report.json` **main** | — |
| `artifacts/revert_to_v26_main.json` **main** | — |
| `artifacts/router_v11.json` **main** | — |
| `artifacts/router_v2_v11.json` **main** | — |
| `artifacts/ru_clause_data_v18.json` **main** | — |
| `artifacts/ru_clause_gen_v19.json` **main** | — |
| `artifacts/ru_clause_gen_v19.jsonl` **main** | — |
| `artifacts/ru_clause_search_v18.json` **main** | — |
| `artifacts/ru_data_v16.json` **main** | — |
| `artifacts/ru_dataset_v14.json` **main** | — |
| `artifacts/rule_trigger_v7.json` **main** | — |
| `artifacts/rushallu_style_v26.jsonl` **main** | — |
| `artifacts/rushallu_synth_v11.jsonl` **main** | — |
| `artifacts/rushallu_synth_v11_manifest.json` **main** | — |
| `artifacts/rushallu_val_error_analysis_v10.json` **main** | — |
| `artifacts/score_compare_v11.json` **main** | — |
| `artifacts/span_model_v14.json` **main** | — |
| `artifacts/span_model_v15.json` **main** | — |
| `artifacts/span_model_v16.json` **main** | — |
| `artifacts/span_oof_candidates_v14.json` **main** | — |
| `artifacts/span_oof_finetune_v14.json` **main** | — |
| `artifacts/span_oof_v14.json` **main** | — |
| `artifacts/span_oof_v15.json` **main** | — |
| `artifacts/span_oof_v16.json` **main** | — |
| `artifacts/span_oof_v17.json` **main** | — |
| `artifacts/span_oof_v20.json` **main** | — |
| `artifacts/span_oof_v21.json` **main** | — |
| `artifacts/span_oof_v21_smoke.json` **main** | — |
| `artifacts/span_oof_v23.json` **main** | — |
| `artifacts/span_oof_v24.json` **main** | — |
| `artifacts/span_oof_v25.json` **main** | — |
| `artifacts/span_oof_v25_base.json` **main** | — |
| `artifacts/span_oof_v26.json` **main** | — |
| `artifacts/span_oof_v27.json` **main** | — |
| `artifacts/span_oof_v27b.json` **main** | — |
| `artifacts/span_oof_v28.json` **main** | — |
| `artifacts/spanver-0.2.0.zip` **main Δ** | — |
| `artifacts/speed_ranker.json` **main** | — |
| `artifacts/speed_report.json` **main** | — |
| `artifacts/speed_report_batched.json` **main** | — |
| `artifacts/speed_v14.json` **main** | — |
| `artifacts/speed_v15.json` **main** | — |
| `artifacts/speed_v16.json` **main** | — |
| `artifacts/speed_v17.json` **main** | — |
| `artifacts/speed_v20.json` **main** | — |
| `artifacts/speed_v21.json` **main** | — |
| `artifacts/speed_v22.json` **main** | — |
| `artifacts/speed_v22_parity.json` **main** | — |
| `artifacts/speed_v23.json` **main** | — |
| `artifacts/speed_v25.json` **main** | — |
| `artifacts/speed_v27.json` **main** | — |
| `artifacts/speed_v27b.json` **main** | — |
| `artifacts/speed_v28.json` **main** | — |
| `artifacts/stack_v25.json` **main** | — |
| `artifacts/stacker_model_v11.json` **main** | — |
| `artifacts/stacker_v11.json` **main** | — |
| `artifacts/stacker_w3_model_v11.json` **main** | — |
| `artifacts/stacker_w3_v11.json` **main** | — |
| `artifacts/stacker_w6_model_v11.json` **main** | — |
| `artifacts/stacker_w6_v11.json` **main** | — |
| `artifacts/sweep_cv.json` **main** | — |
| `artifacts/sweep_hyst.json` **main** | — |
| `artifacts/sweep_hyst_focal.json` **main** | — |
| `artifacts/sweep_v27.json` **main** | — |
| `artifacts/sweep_v27b.json` **main** | — |
| `artifacts/sweep_v3.json` **main** | — |
| `artifacts/synth_rushallu_style_v26.json` **main** | — |
| `artifacts/synthetic_short_v7.jsonl` **main** | — |
| `artifacts/synthetic_short_v7_manifest.json` **main** | — |
| `artifacts/test_frozen.json` **main** | — |
| `artifacts/token_grid.json` **main** | — |
| `artifacts/train_v27_data.json` **main** | — |
| `artifacts/train_v27b_data.json` **main** | — |
| `artifacts/translate_probe.json` **main** | — |
| `artifacts/trigger_narrow_v7.json` **main** | — |
| `artifacts/v19_commit_v20.json` **main** | — |
| `artifacts/variants_v27.json` **main** | — |
| `artifacts/weights_v15.json` **main** | — |
| `artifacts/weights_v16.json` **main** | — |
| `artifacts/whole_gate_v10.json` **main** | — |

</details>

<details>
<summary>models/ — было 7, добавлено 0, изменено 0</summary>

| Существовало до | Добавлено или изменено |
|---|---|
| `models/local_encoder.pt` **main** | — |
| `models/local_encoder.sha256` **main** | — |
| `models/rubert-tiny2/config.json` **main** | — |
| `models/rubert-tiny2/special_tokens_map.json` **main** | — |
| `models/rubert-tiny2/tokenizer.json` **main** | — |
| `models/rubert-tiny2/tokenizer_config.json` **main** | — |
| `models/rubert-tiny2/vocab.txt` **main** | — |

</details>

<details>
<summary>weights/ — было 8, добавлено 0, изменено 0</summary>

| Существовало до | Добавлено или изменено |
|---|---|
| `weights/rubert-base-cased/curadoria/config.json` **main** | — |
| `weights/rubert-base-cased/curadoria/special_tokens_map.json` **main** | — |
| `weights/rubert-base-cased/curadoria/tokenizer_config.json` **main** | — |
| `weights/rubert-base-cased/curadoria/vocab.txt` **main** | — |
| `weights/rubert-base-cased/curadoria/╨Ч╨Р╨Ы╨Ш╨в╨м_╨Т_╨а╨Х╨Я╨Ю╨Ч╨Ш╨в╨Ю╨а╨Ш╨Щ.md` **main** | — |
| `weights/rubert-tiny2/manifest.json` **main** | — |
| `weights/rubert-tiny2/part-000.bin` **main** | — |
| `weights/rubert-tiny2/part-001.bin` **main** | — |

</details>

<details>
<summary>docs/ — было 74, добавлено 0, изменено 0</summary>

| Существовало до | Добавлено или изменено |
|---|---|
| `docs/annotation-guide-v6.md` | — |
| `docs/annotation/ai-silver-v6.md` | — |
| `docs/annotation/new-gold-v6-allocation-proposal.md` | — |
| `docs/annotation/new-gold-v6-assimilation.md` | — |
| `docs/annotation/new-gold-v6-fresh-eval-proposal.md` | — |
| `docs/annotation/new-gold-v6-guide.md` | — |
| `docs/annotation/new-gold-v6-handback-readiness.md` | — |
| `docs/annotation/new-gold-v6-handoff.md` | — |
| `docs/annotation/new-gold-v6-transport.schema.json` | — |
| `docs/annotation/new-gold-v6.schema.json` | — |
| `docs/data_registry.md` | — |
| `docs/encoder_training.md` | — |
| `docs/github_delivery.md` | — |
| `docs/legacy_workflows/cand_v25_base.yml` | — |
| `docs/legacy_workflows/ce_v22_frozen.yml` | — |
| `docs/legacy_workflows/ce_v22_parity.yml` | — |
| `docs/legacy_workflows/ce_v22_rubert_base.yml` | — |
| `docs/legacy_workflows/translate_ragtruth.yml` | — |
| `docs/mfava-reference-v6.md` | — |
| `docs/model-head-training.md` | — |
| `docs/model-session-v2.md` | — |
| `docs/model-session-v3.md` | — |
| `docs/model-session-v4.md` | — |
| `docs/model-session-v5.md` | — |
| `docs/model-session-v6.md` | — |
| `docs/model_artifacts.md` | — |
| `docs/protocol.md` | — |
| `docs/protocol/modern-encoder-stage1.md` | — |
| `docs/protocol/speed-gate-checklist.md` | — |
| `docs/protocol/stage1-consolidation.md` | — |
| `docs/protocol/v6-auto-final-campaign.md` | — |
| `docs/protocol/v6-contract40-technical-completion.md` | — |
| `docs/protocol/v6-final-continuation.md` | — |
| `docs/protocol/v6-final-numerical-serialization.md` | — |
| `docs/protocol/v6-final-numerical.md` | — |
| `docs/protocol/v6-qc-ablation.md` | — |
| `docs/protocol/v6-qc-preflight-path-completion.md` | — |
| `docs/protocol/v6-qc-target-completion.md` | — |
| `docs/protocol/v6-qc-transport-recovery-proposal.md` | — |
| `docs/protocol/v7-ci-isolation.md` | — |
| `docs/protocol/v7-deep-learning.md` | — |
| `docs/protocol/v7-engineering-pilot-002.md` | — |
| `docs/protocol/v7-engineering-pilot.md` | — |
| `docs/protocol/v7-integrity.md` | — |
| `docs/protocol/v7-legal-next-wave.md` | — |
| `docs/protocol/v7-next-wave-token-product-sweep.md` | — |
| `docs/protocol/v7-parallel-token-answer-amendment.md` | — |
| `docs/protocol/v7-training-infrastructure.md` | — |
| `docs/protocol/v7-wave6-final-independent-branches.md` | — |
| `docs/protocol/v7-wave6-missing-only-recovery.md` | — |
| `docs/protocol/v7-wave6-three-branch-common.md` | — |
| `docs/protocol/v7-wave7-error-navigation.md` | — |
| `docs/protocol/v7-wave7-selection-fixture-continuation.md` | — |
| `docs/protocol/v7-wave7-targeted-selection.md` | — |
| `docs/protocol/v7-wave8-fixed-policy-gate.md` | — |
| `docs/protocol/v7-window-mechanics.md` | — |
| `docs/releases/windows-publication-readiness.md` | — |
| `docs/research/v7-deep-learning.md` | — |
| `docs/runtime_provenance.md` | — |
| `docs/skills/LICENSE.md` | — |
| `docs/skills/experimental-design/SKILL.md` | — |
| `docs/skills/statistical-analysis/SKILL.md` | — |
| `docs/templates/stage1-readme.md.in` | — |
| `docs/templates/stage1-technical-report.md.in` | — |
| `docs/templates/stage2-quality-with-ci.md` | — |
| `docs/v6-auxiliary-plan.md` | — |
| `docs/v6-contract40-plan.md` | — |
| `docs/v6-next-experiment-plan.md` | — |
| `docs/v6-next-noise-plan.md` | — |
| `docs/v6-next-preparation-plan.md` | — |
| `docs/v6-oof-plan.md` | — |
| `docs/v6-parallel-levers-plan.md` | — |
| `docs/v6-parallel-study-plan.md` | — |
| `docs/v6-review-inputs.md` | — |

</details>

<details>
<summary>docs/reports/ · 1 из 5 · CURATOR_HANDOFF.md … p0b-go4-evidence/v6-core-replay.xml — было 230, добавлено 0, изменено 0</summary>

| Существовало до | Добавлено или изменено |
|---|---|
| `docs/reports/CURATOR_HANDOFF.md` | — |
| `docs/reports/ai250-lineage-forensic.json` | — |
| `docs/reports/blind-external-feasibility.md` | — |
| `docs/reports/blind-external-shortlist.json` | — |
| `docs/reports/blind-remainder-forensic.json` | — |
| `docs/reports/campaign-final-2026-12.md` | — |
| `docs/reports/current-research-ledger.md` | — |
| `docs/reports/d1-engine-2026-12-03.md` | — |
| `docs/reports/data-inventory.md` | — |
| `docs/reports/encoder-swap-v3.md` | — |
| `docs/reports/external-final-measurement.md` | — |
| `docs/reports/external-final-prereg.md` | — |
| `docs/reports/external-final-shortlist.json` | — |
| `docs/reports/full-metrics-map.md` | — |
| `docs/reports/gate-31-01-status.md` | — |
| `docs/reports/held-external-measurement.md` | — |
| `docs/reports/held-lineage.json` | — |
| `docs/reports/held-prereg.md` | — |
| `docs/reports/held-provenance.json` | — |
| `docs/reports/legal-memorandum.md` | — |
| `docs/reports/model-session-diagnosis-2026-12-03.md` | — |
| `docs/reports/model-session-results.md` | — |
| `docs/reports/model-session-v2-results.md` | — |
| `docs/reports/model-session-v3-ci.json` | — |
| `docs/reports/model-session-v3-results.md` | — |
| `docs/reports/model-session-v4-ci.json` | — |
| `docs/reports/model-session-v4-results.md` | — |
| `docs/reports/model-session-v5-control-ci.json` | — |
| `docs/reports/model-session-v5-part1-ci.json` | — |
| `docs/reports/model-session-v5-part1.md` | — |
| `docs/reports/model-session-v5-part2-ci.json` | — |
| `docs/reports/model-session-v5-part2.md` | — |
| `docs/reports/model-session-v5-part3-ci.json` | — |
| `docs/reports/model-session-v5-part3.md` | — |
| `docs/reports/model-session-v5-part4-ci.json` | — |
| `docs/reports/model-session-v5-part4.md` | — |
| `docs/reports/model-session-v5-summary.md` | — |
| `docs/reports/model-session-v6-part1-preflight-ci.json` | — |
| `docs/reports/model-session-v6-part1-preflight.md` | — |
| `docs/reports/negative-results-evidence/README.md` | — |
| `docs/reports/negative-results-evidence/adapter-training.json` | — |
| `docs/reports/negative-results-evidence/editorial-receipt.json` | — |
| `docs/reports/negative-results-evidence/encoder-comparison.json` | — |
| `docs/reports/negative-results-evidence/head-registry-original.json` | — |
| `docs/reports/negative-results-evidence/index.json` | — |
| `docs/reports/negative-results-evidence/native-lexical-correction.json` | — |
| `docs/reports/negative-results-evidence/paired-training.json` | — |
| `docs/reports/negative-results-evidence/selective-recall-all106.json` | — |
| `docs/reports/negative-results.md` | — |
| `docs/reports/p0-evidence/current-runtime-run.json` | — |
| `docs/reports/p0-evidence/current-runtime-val150.json` | — |
| `docs/reports/p0-evidence/local-preflight.json` | — |
| `docs/reports/p0b-evidence/actions-metadata-verification.json` | — |
| `docs/reports/p0b-evidence/bundle-index.json` | — |
| `docs/reports/p0b-evidence/bundle-verification.json` | — |
| `docs/reports/p0b-evidence/clean-py311-environment.json` | — |
| `docs/reports/p0b-evidence/clean-py311-execution.json` | — |
| `docs/reports/p0b-evidence/clean-py311-pip-freeze.txt` | — |
| `docs/reports/p0b-evidence/clean-py311-python.txt` | — |
| `docs/reports/p0b-evidence/clean-py311-selection.json` | — |
| `docs/reports/p0b-evidence/clean-py311.txt` | — |
| `docs/reports/p0b-evidence/clean-py311.xml` | — |
| `docs/reports/p0b-evidence/full-py311-environment.json` | — |
| `docs/reports/p0b-evidence/full-py311-execution.json` | — |
| `docs/reports/p0b-evidence/full-py311-pip-freeze.txt` | — |
| `docs/reports/p0b-evidence/full-py311-python.txt` | — |
| `docs/reports/p0b-evidence/full-py311-selection.json` | — |
| `docs/reports/p0b-evidence/full-py311.txt` | — |
| `docs/reports/p0b-evidence/full-py311.xml` | — |
| `docs/reports/p0b-evidence/governance-current.txt` | — |
| `docs/reports/p0b-evidence/governance-current.xml` | — |
| `docs/reports/p0b-evidence/integrity-historical.txt` | — |
| `docs/reports/p0b-evidence/integrity-historical.xml` | — |
| `docs/reports/p0b-evidence/local-validation.json` | — |
| `docs/reports/p0b-evidence/modern-current-environment.json` | — |
| `docs/reports/p0b-evidence/modern-current-execution.json` | — |
| `docs/reports/p0b-evidence/modern-current-pip-freeze.txt` | — |
| `docs/reports/p0b-evidence/modern-current-python.txt` | — |
| `docs/reports/p0b-evidence/modern-current-selection.json` | — |
| `docs/reports/p0b-evidence/modern-current.txt` | — |
| `docs/reports/p0b-evidence/modern-current.xml` | — |
| `docs/reports/p0b-evidence/ownership-preflight.json` | — |
| `docs/reports/p0b-evidence/plan-pin-inventory.json` | — |
| `docs/reports/p0b-evidence/source-qualification.json` | — |
| `docs/reports/p0b-evidence/test-ownership-202.json` | — |
| `docs/reports/p0b-evidence/training-current-environment.json` | — |
| `docs/reports/p0b-evidence/training-current-execution.json` | — |
| `docs/reports/p0b-evidence/training-current-pip-freeze.txt` | — |
| `docs/reports/p0b-evidence/training-current-python.txt` | — |
| `docs/reports/p0b-evidence/training-current-selection.json` | — |
| `docs/reports/p0b-evidence/training-current.txt` | — |
| `docs/reports/p0b-evidence/training-current.xml` | — |
| `docs/reports/p0b-evidence/training-historical-environment.json` | — |
| `docs/reports/p0b-evidence/training-historical-execution.json` | — |
| `docs/reports/p0b-evidence/training-historical-pip-freeze.txt` | — |
| `docs/reports/p0b-evidence/training-historical-python.txt` | — |
| `docs/reports/p0b-evidence/training-historical-selection.json` | — |
| `docs/reports/p0b-evidence/training-historical.txt` | — |
| `docs/reports/p0b-evidence/training-historical.xml` | — |
| `docs/reports/p0b-evidence/v6-historical-blocked.txt` | — |
| `docs/reports/p0b-evidence/v6-historical-blocked.xml` | — |
| `docs/reports/p0b-evidence/v7-sealed-historical-environment.json` | — |
| `docs/reports/p0b-evidence/v7-sealed-historical-execution.json` | — |
| `docs/reports/p0b-evidence/v7-sealed-historical-pip-freeze.txt` | — |
| `docs/reports/p0b-evidence/v7-sealed-historical-python.txt` | — |
| `docs/reports/p0b-evidence/v7-sealed-historical-selection.json` | — |
| `docs/reports/p0b-evidence/v7-sealed-historical.txt` | — |
| `docs/reports/p0b-evidence/v7-sealed-historical.xml` | — |
| `docs/reports/p0b-evidence/wave2-current-environment.json` | — |
| `docs/reports/p0b-evidence/wave2-current-execution.json` | — |
| `docs/reports/p0b-evidence/wave2-current-pip-freeze.txt` | — |
| `docs/reports/p0b-evidence/wave2-current-python.txt` | — |
| `docs/reports/p0b-evidence/wave2-current-selection.json` | — |
| `docs/reports/p0b-evidence/wave2-current.txt` | — |
| `docs/reports/p0b-evidence/wave2-current.xml` | — |
| `docs/reports/p0b-evidence/wave2-first-compiler-guard.txt` | — |
| `docs/reports/p0b-evidence/wave2-first-compiler-guard.xml` | — |
| `docs/reports/p0b-go4-actions-evidence/49411037449-annotations.json` | — |
| `docs/reports/p0b-go4-actions-evidence/49411037449-artifacts.json` | — |
| `docs/reports/p0b-go4-actions-evidence/49411037449-jobs.json` | — |
| `docs/reports/p0b-go4-actions-evidence/49411037449-run.json` | — |
| `docs/reports/p0b-go4-actions-evidence/49411037501-annotations.json` | — |
| `docs/reports/p0b-go4-actions-evidence/49411037501-artifacts.json` | — |
| `docs/reports/p0b-go4-actions-evidence/49411037501-jobs.json` | — |
| `docs/reports/p0b-go4-actions-evidence/49411037501-run.json` | — |
| `docs/reports/p0b-go4-actions-evidence/49411037509-annotations.json` | — |
| `docs/reports/p0b-go4-actions-evidence/49411037509-artifacts.json` | — |
| `docs/reports/p0b-go4-actions-evidence/49411037509-jobs.json` | — |
| `docs/reports/p0b-go4-actions-evidence/49411037509-run.json` | — |
| `docs/reports/p0b-go4-actions-evidence/49411037543-annotations.json` | — |
| `docs/reports/p0b-go4-actions-evidence/49411037543-artifacts.json` | — |
| `docs/reports/p0b-go4-actions-evidence/49411037543-jobs.json` | — |
| `docs/reports/p0b-go4-actions-evidence/49411037543-run.json` | — |
| `docs/reports/p0b-go4-actions-evidence/49411037555-annotations.json` | — |
| `docs/reports/p0b-go4-actions-evidence/49411037555-artifacts.json` | — |
| `docs/reports/p0b-go4-actions-evidence/49411037555-jobs.json` | — |
| `docs/reports/p0b-go4-actions-evidence/49411037555-run.json` | — |
| `docs/reports/p0b-go4-actions-evidence/49411037667-annotations.json` | — |
| `docs/reports/p0b-go4-actions-evidence/49411037667-artifacts.json` | — |
| `docs/reports/p0b-go4-actions-evidence/49411037667-jobs.json` | — |
| `docs/reports/p0b-go4-actions-evidence/49411037667-run.json` | — |
| `docs/reports/p0b-go4-actions-evidence/49411037699-annotations.json` | — |
| `docs/reports/p0b-go4-actions-evidence/49411037699-artifacts.json` | — |
| `docs/reports/p0b-go4-actions-evidence/49411037699-jobs.json` | — |
| `docs/reports/p0b-go4-actions-evidence/49411037699-run.json` | — |
| `docs/reports/p0b-go4-actions-evidence/49411037700-annotations.json` | — |
| `docs/reports/p0b-go4-actions-evidence/49411037700-artifacts.json` | — |
| `docs/reports/p0b-go4-actions-evidence/49411037700-jobs.json` | — |
| `docs/reports/p0b-go4-actions-evidence/49411037700-run.json` | — |
| `docs/reports/p0b-go4-actions-evidence/49411037710-annotations.json` | — |
| `docs/reports/p0b-go4-actions-evidence/49411037710-artifacts.json` | — |
| `docs/reports/p0b-go4-actions-evidence/49411037710-jobs.json` | — |
| `docs/reports/p0b-go4-actions-evidence/49411037710-run.json` | — |
| `docs/reports/p0b-go4-actions-evidence/49411037837-annotations.json` | — |
| `docs/reports/p0b-go4-actions-evidence/49411037837-artifacts.json` | — |
| `docs/reports/p0b-go4-actions-evidence/49411037837-jobs.json` | — |
| `docs/reports/p0b-go4-actions-evidence/49411037837-run.json` | — |
| `docs/reports/p0b-go4-actions-evidence/bundle-index.json` | — |
| `docs/reports/p0b-go4-actions-evidence/ci-qualification.json` | — |
| `docs/reports/p0b-go4-actions-evidence/pr50-before-push3.json` | — |
| `docs/reports/p0b-go4-actions-evidence/terminal-summary.json` | — |
| `docs/reports/p0b-go4-evidence/bundle-index.json` | — |
| `docs/reports/p0b-go4-evidence/clean-py311-environment.json` | — |
| `docs/reports/p0b-go4-evidence/clean-py311-execution.json` | — |
| `docs/reports/p0b-go4-evidence/clean-py311-pip-freeze.txt` | — |
| `docs/reports/p0b-go4-evidence/clean-py311-python.txt` | — |
| `docs/reports/p0b-go4-evidence/clean-py311-selection.json` | — |
| `docs/reports/p0b-go4-evidence/clean-py311.txt` | — |
| `docs/reports/p0b-go4-evidence/clean-py311.xml` | — |
| `docs/reports/p0b-go4-evidence/final-bundle-review.json` | — |
| `docs/reports/p0b-go4-evidence/full-py311-environment.json` | — |
| `docs/reports/p0b-go4-evidence/full-py311-execution.json` | — |
| `docs/reports/p0b-go4-evidence/full-py311-pip-freeze.txt` | — |
| `docs/reports/p0b-go4-evidence/full-py311-python.txt` | — |
| `docs/reports/p0b-go4-evidence/full-py311-selection.json` | — |
| `docs/reports/p0b-go4-evidence/full-py311.txt` | — |
| `docs/reports/p0b-go4-evidence/full-py311.xml` | — |
| `docs/reports/p0b-go4-evidence/git-recovery-verification.json` | — |
| `docs/reports/p0b-go4-evidence/governance-final.txt` | — |
| `docs/reports/p0b-go4-evidence/governance-final.xml` | — |
| `docs/reports/p0b-go4-evidence/integrity-drift.json` | — |
| `docs/reports/p0b-go4-evidence/integrity-historical-pip-freeze.txt` | — |
| `docs/reports/p0b-go4-evidence/integrity-historical-python.txt` | — |
| `docs/reports/p0b-go4-evidence/integrity-historical-selection.json` | — |
| `docs/reports/p0b-go4-evidence/integrity-historical.txt` | — |
| `docs/reports/p0b-go4-evidence/integrity-historical.xml` | — |
| `docs/reports/p0b-go4-evidence/local-validation.json` | — |
| `docs/reports/p0b-go4-evidence/modern-current-environment.json` | — |
| `docs/reports/p0b-go4-evidence/modern-current-execution.json` | — |
| `docs/reports/p0b-go4-evidence/modern-current-pip-freeze.txt` | — |
| `docs/reports/p0b-go4-evidence/modern-current-python.txt` | — |
| `docs/reports/p0b-go4-evidence/modern-current-selection.json` | — |
| `docs/reports/p0b-go4-evidence/modern-current.txt` | — |
| `docs/reports/p0b-go4-evidence/modern-current.xml` | — |
| `docs/reports/p0b-go4-evidence/ownership-preflight.json` | — |
| `docs/reports/p0b-go4-evidence/ownership-transitions.json` | — |
| `docs/reports/p0b-go4-evidence/pin-supersession-current-diagnostic.txt` | — |
| `docs/reports/p0b-go4-evidence/pin-supersession-refusal.json` | — |
| `docs/reports/p0b-go4-evidence/plan-pin-inventory.json` | — |
| `docs/reports/p0b-go4-evidence/sealed-v7-historical-environment.json` | — |
| `docs/reports/p0b-go4-evidence/sealed-v7-historical-execution.json` | — |
| `docs/reports/p0b-go4-evidence/sealed-v7-historical-pip-freeze.txt` | — |
| `docs/reports/p0b-go4-evidence/sealed-v7-historical-python.txt` | — |
| `docs/reports/p0b-go4-evidence/sealed-v7-historical-selection.json` | — |
| `docs/reports/p0b-go4-evidence/sealed-v7-historical.txt` | — |
| `docs/reports/p0b-go4-evidence/sealed-v7-historical.xml` | — |
| `docs/reports/p0b-go4-evidence/source-qualification.json` | — |
| `docs/reports/p0b-go4-evidence/test-ownership-202.json` | — |
| `docs/reports/p0b-go4-evidence/training-current-environment.json` | — |
| `docs/reports/p0b-go4-evidence/training-current-execution.json` | — |
| `docs/reports/p0b-go4-evidence/training-current-pip-freeze.txt` | — |
| `docs/reports/p0b-go4-evidence/training-current-python.txt` | — |
| `docs/reports/p0b-go4-evidence/training-current-selection.json` | — |
| `docs/reports/p0b-go4-evidence/training-current.txt` | — |
| `docs/reports/p0b-go4-evidence/training-current.xml` | — |
| `docs/reports/p0b-go4-evidence/training-drift.json` | — |
| `docs/reports/p0b-go4-evidence/training-historical-environment.json` | — |
| `docs/reports/p0b-go4-evidence/training-historical-execution.json` | — |
| `docs/reports/p0b-go4-evidence/training-historical-pip-freeze.txt` | — |
| `docs/reports/p0b-go4-evidence/training-historical-python.txt` | — |
| `docs/reports/p0b-go4-evidence/training-historical-selection.json` | — |
| `docs/reports/p0b-go4-evidence/training-historical.txt` | — |
| `docs/reports/p0b-go4-evidence/training-historical.xml` | — |
| `docs/reports/p0b-go4-evidence/twelve-file-sole-new-pin-cause.json` | — |
| `docs/reports/p0b-go4-evidence/v6-core-artifact-metadata.json` | — |
| `docs/reports/p0b-go4-evidence/v6-core-replay-pip-freeze.txt` | — |
| `docs/reports/p0b-go4-evidence/v6-core-replay-python.txt` | — |
| `docs/reports/p0b-go4-evidence/v6-core-replay-selection.json` | — |
| `docs/reports/p0b-go4-evidence/v6-core-replay.txt` | — |
| `docs/reports/p0b-go4-evidence/v6-core-replay.xml` | — |

</details>

<details>
<summary>docs/reports/ · 2 из 5 · p0b-go4-evidence/v6-core-run-metadata.json … p2a-decoder-sweep.md — было 230, добавлено 0, изменено 0</summary>

| Существовало до | Добавлено или изменено |
|---|---|
| `docs/reports/p0b-go4-evidence/v6-core-run-metadata.json` | — |
| `docs/reports/p0b-go4-evidence/v6-numerical-artifact-metadata.json` | — |
| `docs/reports/p0b-go4-evidence/v6-numerical-run-metadata.json` | — |
| `docs/reports/p0b-go4-evidence/v6-sealed-qualification.json` | — |
| `docs/reports/p0b-go4-evidence/v6-sealed-qualification.txt` | — |
| `docs/reports/p0b-go4-evidence/v7-test-supersession.json` | — |
| `docs/reports/p0b-go4-evidence/v7-test-supersession.txt` | — |
| `docs/reports/p0b-go4-evidence/wave2-current-environment.json` | — |
| `docs/reports/p0b-go4-evidence/wave2-current-execution.json` | — |
| `docs/reports/p0b-go4-evidence/wave2-current-pip-freeze.txt` | — |
| `docs/reports/p0b-go4-evidence/wave2-current-python.txt` | — |
| `docs/reports/p0b-go4-evidence/wave2-current-selection.json` | — |
| `docs/reports/p0b-go4-evidence/wave2-current.txt` | — |
| `docs/reports/p0b-go4-evidence/wave2-current.xml` | — |
| `docs/reports/p0b-go4-evidence/wave2-historical-environment.json` | — |
| `docs/reports/p0b-go4-evidence/wave2-historical-execution.json` | — |
| `docs/reports/p0b-go4-evidence/wave2-historical-pip-freeze.txt` | — |
| `docs/reports/p0b-go4-evidence/wave2-historical-python.txt` | — |
| `docs/reports/p0b-go4-evidence/wave2-historical-selection.json` | — |
| `docs/reports/p0b-go4-evidence/wave2-historical.txt` | — |
| `docs/reports/p0b-go4-evidence/wave2-historical.xml` | — |
| `docs/reports/p0b-go4-evidence/wave2-node-delta.json` | — |
| `docs/reports/p0b-go4-report.md` | — |
| `docs/reports/p0b-go4-terminal-report.md` | — |
| `docs/reports/p0b-go5-evidence/bundle-index.json` | — |
| `docs/reports/p0b-go5-evidence/clean-py311-environment.json` | — |
| `docs/reports/p0b-go5-evidence/clean-py311-execution.json` | — |
| `docs/reports/p0b-go5-evidence/clean-py311-pip-freeze.txt` | — |
| `docs/reports/p0b-go5-evidence/clean-py311-python.txt` | — |
| `docs/reports/p0b-go5-evidence/clean-py311-selection.json` | — |
| `docs/reports/p0b-go5-evidence/clean-py311.txt` | — |
| `docs/reports/p0b-go5-evidence/clean-py311.xml` | — |
| `docs/reports/p0b-go5-evidence/diagnostic-focused.txt` | — |
| `docs/reports/p0b-go5-evidence/diagnostic-focused.xml` | — |
| `docs/reports/p0b-go5-evidence/execution-boundaries.json` | — |
| `docs/reports/p0b-go5-evidence/full-assembly.txt` | — |
| `docs/reports/p0b-go5-evidence/full-py311-environment.json` | — |
| `docs/reports/p0b-go5-evidence/full-py311-execution.json` | — |
| `docs/reports/p0b-go5-evidence/full-py311-pip-freeze.txt` | — |
| `docs/reports/p0b-go5-evidence/full-py311-python.txt` | — |
| `docs/reports/p0b-go5-evidence/full-py311-selection.json` | — |
| `docs/reports/p0b-go5-evidence/full-py311.txt` | — |
| `docs/reports/p0b-go5-evidence/full-py311.xml` | — |
| `docs/reports/p0b-go5-evidence/governance-final.txt` | — |
| `docs/reports/p0b-go5-evidence/governance-final.xml` | — |
| `docs/reports/p0b-go5-evidence/historical-source-qualification.json` | — |
| `docs/reports/p0b-go5-evidence/integrity-exact-drift.json` | — |
| `docs/reports/p0b-go5-evidence/integrity-historical-selection.json` | — |
| `docs/reports/p0b-go5-evidence/integrity-historical.txt` | — |
| `docs/reports/p0b-go5-evidence/integrity-historical.xml` | — |
| `docs/reports/p0b-go5-evidence/integrity-source-preflight.txt` | — |
| `docs/reports/p0b-go5-evidence/local-validation.json` | — |
| `docs/reports/p0b-go5-evidence/modern-current-environment.json` | — |
| `docs/reports/p0b-go5-evidence/modern-current-execution.json` | — |
| `docs/reports/p0b-go5-evidence/modern-current-pip-freeze.txt` | — |
| `docs/reports/p0b-go5-evidence/modern-current-python.txt` | — |
| `docs/reports/p0b-go5-evidence/modern-current-selection.json` | — |
| `docs/reports/p0b-go5-evidence/modern-current.txt` | — |
| `docs/reports/p0b-go5-evidence/modern-current.xml` | — |
| `docs/reports/p0b-go5-evidence/noninterference-and-recovery.json` | — |
| `docs/reports/p0b-go5-evidence/pre-fix-ast-formatter-reference.json` | — |
| `docs/reports/p0b-go5-evidence/pre-fix-evidence-qualification.json` | — |
| `docs/reports/p0b-go5-evidence/pre-fix-py310-clean-actual.json` | — |
| `docs/reports/p0b-go5-evidence/pre-fix-py310-clean-actual.txt` | — |
| `docs/reports/p0b-go5-evidence/pre-fix-py310-clean-excerpts.txt` | — |
| `docs/reports/p0b-go5-evidence/pre-fix-py310-full-actual.json` | — |
| `docs/reports/p0b-go5-evidence/pre-fix-py310-full-actual.txt` | — |
| `docs/reports/p0b-go5-evidence/pre-fix-py310-full-excerpts.txt` | — |
| `docs/reports/p0b-go5-evidence/pre-stage-review.json` | — |
| `docs/reports/p0b-go5-evidence/sealed-v7-historical-environment.json` | — |
| `docs/reports/p0b-go5-evidence/sealed-v7-historical-execution.json` | — |
| `docs/reports/p0b-go5-evidence/sealed-v7-historical-pip-freeze.txt` | — |
| `docs/reports/p0b-go5-evidence/sealed-v7-historical-python.txt` | — |
| `docs/reports/p0b-go5-evidence/sealed-v7-historical-selection.json` | — |
| `docs/reports/p0b-go5-evidence/sealed-v7-historical.txt` | — |
| `docs/reports/p0b-go5-evidence/sealed-v7-historical.xml` | — |
| `docs/reports/p0b-go5-evidence/static-compatibility-validation.json` | — |
| `docs/reports/p0b-go5-evidence/training-current-environment.json` | — |
| `docs/reports/p0b-go5-evidence/training-current-execution.json` | — |
| `docs/reports/p0b-go5-evidence/training-current-pip-freeze.txt` | — |
| `docs/reports/p0b-go5-evidence/training-current-python.txt` | — |
| `docs/reports/p0b-go5-evidence/training-current-selection.json` | — |
| `docs/reports/p0b-go5-evidence/training-current.txt` | — |
| `docs/reports/p0b-go5-evidence/training-current.xml` | — |
| `docs/reports/p0b-go5-evidence/training-exact-drift.json` | — |
| `docs/reports/p0b-go5-evidence/training-historical-environment.json` | — |
| `docs/reports/p0b-go5-evidence/training-historical-execution.json` | — |
| `docs/reports/p0b-go5-evidence/training-historical-pip-freeze.txt` | — |
| `docs/reports/p0b-go5-evidence/training-historical-python.txt` | — |
| `docs/reports/p0b-go5-evidence/training-historical-selection.json` | — |
| `docs/reports/p0b-go5-evidence/training-historical.txt` | — |
| `docs/reports/p0b-go5-evidence/training-historical.xml` | — |
| `docs/reports/p0b-go5-evidence/training-source-preflight.txt` | — |
| `docs/reports/p0b-go5-evidence/v6-core-replay-selection.json` | — |
| `docs/reports/p0b-go5-evidence/v6-core-replay.txt` | — |
| `docs/reports/p0b-go5-evidence/v6-core-replay.xml` | — |
| `docs/reports/p0b-go5-evidence/v6-exact-drift.json` | — |
| `docs/reports/p0b-go5-evidence/v6-sealed-qualification.json` | — |
| `docs/reports/p0b-go5-evidence/v7-test-supersession.json` | — |
| `docs/reports/p0b-go5-evidence/wave2-current-environment.json` | — |
| `docs/reports/p0b-go5-evidence/wave2-current-execution.json` | — |
| `docs/reports/p0b-go5-evidence/wave2-current-pip-freeze.txt` | — |
| `docs/reports/p0b-go5-evidence/wave2-current-python.txt` | — |
| `docs/reports/p0b-go5-evidence/wave2-current-selection.json` | — |
| `docs/reports/p0b-go5-evidence/wave2-current.txt` | — |
| `docs/reports/p0b-go5-evidence/wave2-current.xml` | — |
| `docs/reports/p0b-go5-evidence/wave2-historical-environment.json` | — |
| `docs/reports/p0b-go5-evidence/wave2-historical-execution.json` | — |
| `docs/reports/p0b-go5-evidence/wave2-historical-pip-freeze.txt` | — |
| `docs/reports/p0b-go5-evidence/wave2-historical-python.txt` | — |
| `docs/reports/p0b-go5-evidence/wave2-historical-selection.json` | — |
| `docs/reports/p0b-go5-evidence/wave2-historical.txt` | — |
| `docs/reports/p0b-go5-evidence/wave2-historical.xml` | — |
| `docs/reports/p0b-go5-evidence/wave2-node-delta.json` | — |
| `docs/reports/p0b-go5-report.md` | — |
| `docs/reports/p0b-ownership-blocked.md` | — |
| `docs/reports/p1-span-mechanism-diagnosis.md` | — |
| `docs/reports/p10-grounded-residual-rank.md` | — |
| `docs/reports/p11-p13-embargo-repair.md` | — |
| `docs/reports/p11-research-status.md` | — |
| `docs/reports/p11-teacher-full5.json` | — |
| `docs/reports/p11-teacher-prereg.md` | — |
| `docs/reports/p11-teacher-results.md` | — |
| `docs/reports/p11-teacher-verification.md` | — |
| `docs/reports/p11c-data-rights.md` | — |
| `docs/reports/p11c-overlap-audit.json` | — |
| `docs/reports/p12-p13-full5.json` | — |
| `docs/reports/p12-p13-prereg.md` | — |
| `docs/reports/p12-p13-results.md` | — |
| `docs/reports/p14-hybrid-prereg.md` | — |
| `docs/reports/p14-p15-blocker.md` | — |
| `docs/reports/p14-p15-json-embargo-incident.md` | — |
| `docs/reports/p14-p15-results.json` | — |
| `docs/reports/p14-p15-results.md` | — |
| `docs/reports/p16-mixed-payload-audit.md` | — |
| `docs/reports/p16-p17-results.json` | — |
| `docs/reports/p16-p17-results.md` | — |
| `docs/reports/p16-p18-consolidation.md` | — |
| `docs/reports/p16-p18-prereg.md` | — |
| `docs/reports/p18-instruct-prereg.md` | — |
| `docs/reports/p18-results.json` | — |
| `docs/reports/p18-results.md` | — |
| `docs/reports/p19-batched-prereg.md` | — |
| `docs/reports/p19-batched-results.json` | — |
| `docs/reports/p19-batched-results.md` | — |
| `docs/reports/p19-p21-admission.md` | — |
| `docs/reports/p19-p21-consolidation.md` | — |
| `docs/reports/p19b-diagnostic-prereg.md` | — |
| `docs/reports/p19b-diagnostic.json` | — |
| `docs/reports/p19b-grid-prereg.md` | — |
| `docs/reports/p19b-grid-results.json` | — |
| `docs/reports/p19b-results.md` | — |
| `docs/reports/p1a-ac-saved-evidence.md` | — |
| `docs/reports/p1a3-ac-saved-evidence.md` | — |
| `docs/reports/p1a3-curator-diagnosis.md` | — |
| `docs/reports/p1b-structured-set-design.md` | — |
| `docs/reports/p2-wave-registration.md` | — |
| `docs/reports/p20-recovered-results.json` | — |
| `docs/reports/p20-recovered-results.md` | — |
| `docs/reports/p20-recovery.md` | — |
| `docs/reports/p20-sharded-prereg.md` | — |
| `docs/reports/p21-crosslingual-prereg.md` | — |
| `docs/reports/p21-crosslingual-results.json` | — |
| `docs/reports/p21-crosslingual-results.md` | — |
| `docs/reports/p21b-prereg.md` | — |
| `docs/reports/p21b-results.json` | — |
| `docs/reports/p21b-results.md` | — |
| `docs/reports/p22-gate-prereg.md` | — |
| `docs/reports/p22-gate-results.md` | — |
| `docs/reports/p22-gate.json` | — |
| `docs/reports/p23-gate-prereg.md` | — |
| `docs/reports/p23-gate-results.md` | — |
| `docs/reports/p23-gate.json` | — |
| `docs/reports/p24-boundary-prereg.md` | — |
| `docs/reports/p24-c-gates-prereg.md` | — |
| `docs/reports/p24-c-gates-results.md` | — |
| `docs/reports/p24-c-gates.json` | — |
| `docs/reports/p24-encoder-gap-c.json` | — |
| `docs/reports/p24-frozen-encoder-prereg.md` | — |
| `docs/reports/p24-frozen-upstream-encoder-own-c.json.gz` | — |
| `docs/reports/p24-native-token-probabilities.json` | — |
| `docs/reports/p24-snap-c.json` | — |
| `docs/reports/p24a-access-journal.json` | — |
| `docs/reports/p24a-results.json` | — |
| `docs/reports/p24a-results.md` | — |
| `docs/reports/p24a-t-authorization.md` | — |
| `docs/reports/p25-access-journal.json` | — |
| `docs/reports/p25-c-selection.json` | — |
| `docs/reports/p25-c-selection.sha256` | — |
| `docs/reports/p25-conservative-config.json` | — |
| `docs/reports/p25-fallback-prereg.md` | — |
| `docs/reports/p25-full5.json` | — |
| `docs/reports/p25-results.md` | — |
| `docs/reports/p26-c-reproduction.json` | — |
| `docs/reports/p26-inference-c-check.json` | — |
| `docs/reports/p26-inference-first-failure.json` | — |
| `docs/reports/p26-source-preflight.json` | — |
| `docs/reports/p26-val-access-journal.jsonl` | — |
| `docs/reports/p26-val-profile.json` | — |
| `docs/reports/p26-val-profile.md` | — |
| `docs/reports/p26-val-result.json` | — |
| `docs/reports/p26-val-results.md` | — |
| `docs/reports/p27-access-journal.json` | — |
| `docs/reports/p27-c-selection.json` | — |
| `docs/reports/p27-full5.json` | — |
| `docs/reports/p27-heads-policies.json.gz` | — |
| `docs/reports/p27-results.md` | — |
| `docs/reports/p27-variance-prereg.md` | — |
| `docs/reports/p28-close-benchmark-lexical.json` | — |
| `docs/reports/p28-close-benchmark-model.json` | — |
| `docs/reports/p28-close-regression.json` | — |
| `docs/reports/p28-identity-classification.json` | — |
| `docs/reports/p28-interface.json` | — |
| `docs/reports/p28-laboratory.md` | — |
| `docs/reports/p28-model-performance.json` | — |
| `docs/reports/p28-model-profile.json` | — |
| `docs/reports/p28-package-verification-rerun.json` | — |
| `docs/reports/p28-package-verification.json` | — |
| `docs/reports/p28-performance-rerun.json` | — |
| `docs/reports/p28-performance.json` | — |
| `docs/reports/p28-public-scan-rerun.json` | — |
| `docs/reports/p28-public-scan.json` | — |
| `docs/reports/p28-pytest-summary-rerun.json` | — |
| `docs/reports/p28-pytest-summary.json` | — |
| `docs/reports/p28-regression-receipt.json` | — |
| `docs/reports/p28-train-functional.json` | — |
| `docs/reports/p29-classification.json` | — |
| `docs/reports/p29-hygiene.md` | — |
| `docs/reports/p29-regression-receipt.json` | — |
| `docs/reports/p2a-decoder-sweep.md` | — |

</details>

<details>
<summary>docs/reports/ · 3 из 5 · p2b-outer-oof.md … v7-evidence/learning-parallel-wave-001/wave1-ce-w4-e4-outer-0.json — было 230, добавлено 0, изменено 0</summary>

| Существовало до | Добавлено или изменено |
|---|---|
| `docs/reports/p2b-outer-oof.md` | — |
| `docs/reports/p2b-preregistration.md` | — |
| `docs/reports/p3-c-only-fp-accounting.md` | — |
| `docs/reports/p3-registration.md` | — |
| `docs/reports/p30-fields.json` | — |
| `docs/reports/p32-synthetic-share.json` | — |
| `docs/reports/p32-tz-product-review.md` | — |
| `docs/reports/p34-matrix-reproduction.json` | — |
| `docs/reports/p34-technical-synthetic.json` | — |
| `docs/reports/p35-answer-reproduction.json` | — |
| `docs/reports/p36-browser-probe.json` | — |
| `docs/reports/p36-engineering.md` | — |
| `docs/reports/p36-held-preaccess.json` | — |
| `docs/reports/p36-model-synthetic.json` | — |
| `docs/reports/p36-resources-synthetic.json` | — |
| `docs/reports/p36-thread-probe.json` | — |
| `docs/reports/p36-windows-probe.json` | — |
| `docs/reports/p37-cpu-storage.json` | — |
| `docs/reports/p37-final.md` | — |
| `docs/reports/p37-registry-paths.json` | — |
| `docs/reports/p38-final.md` | — |
| `docs/reports/p39-access-audit.json` | — |
| `docs/reports/p39-disjointness.json` | — |
| `docs/reports/p39-final.md` | — |
| `docs/reports/p39-manifest.json` | — |
| `docs/reports/p4-ceiling-audit.md` | — |
| `docs/reports/p4-ceiling-decision.md` | — |
| `docs/reports/p4-p3-tails.md` | — |
| `docs/reports/p40-final.md` | — |
| `docs/reports/p40-forensic.json` | — |
| `docs/reports/p41-final.md` | — |
| `docs/reports/p42-final.md` | — |
| `docs/reports/p42-fixture-canary.json` | — |
| `docs/reports/p42-held-allowlist.json` | — |
| `docs/reports/p42-prereg-amendment.md` | — |
| `docs/reports/p42-readiness.json` | — |
| `docs/reports/p43-final.md` | — |
| `docs/reports/p43-synthetic-receipt.json` | — |
| `docs/reports/p44-integration-fixture.json` | — |
| `docs/reports/p46-value-diff.json` | — |
| `docs/reports/p47-final.md` | — |
| `docs/reports/p48-final.md` | — |
| `docs/reports/p5-twohead-ranker.md` | — |
| `docs/reports/p52-factmap-prereg.md` | — |
| `docs/reports/p52-factmap-results.md` | — |
| `docs/reports/p53-factmap-full5.json` | — |
| `docs/reports/p54-factmap-v2-full5.json` | — |
| `docs/reports/p54-factmap-v2-prereg.md` | — |
| `docs/reports/p54-factmap-v2-results.md` | — |
| `docs/reports/p55-partial-fingerprint-overlap.json` | — |
| `docs/reports/p56-candidate-overlap.json` | — |
| `docs/reports/p56-final.md` | — |
| `docs/reports/p57-final.md` | — |
| `docs/reports/p57-train-overlap.json` | — |
| `docs/reports/p58-access-journal.json` | — |
| `docs/reports/p58-final.md` | — |
| `docs/reports/p58-hash-export-intent.json` | — |
| `docs/reports/p58-hash-index.json` | — |
| `docs/reports/p58-hash-overlap.json` | — |
| `docs/reports/p6-first-loss-audit.md` | — |
| `docs/reports/p7-forced-emission.md` | — |
| `docs/reports/p8-grounded-candidate.md` | — |
| `docs/reports/p8-p10-program-summary.md` | — |
| `docs/reports/p9-grounded-pair-gate.md` | — |
| `docs/reports/precision-campaign-2026-12-03.md` | — |
| `docs/reports/precision-diagnosis-2026-12-03.md` | — |
| `docs/reports/repo-cleanliness.md` | — |
| `docs/reports/skills-provenance.md` | — |
| `docs/reports/stage1-evidence/experiments.json` | — |
| `docs/reports/stage1-evidence/frozen-winner-curve.csv` | — |
| `docs/reports/stage1-evidence/frozen-winner-curve.svg` | — |
| `docs/reports/stage1-evidence/modern-authored-failure-diagnostic.json` | — |
| `docs/reports/stage1-evidence/modern-encoder.json` | — |
| `docs/reports/stage1-evidence/modern-fixtures.json` | — |
| `docs/reports/stage1-evidence/modern-preflight.json` | — |
| `docs/reports/stage1-evidence/report-build-initial.json` | — |
| `docs/reports/stage1-evidence/report-build-p0.json` | — |
| `docs/reports/stage1-evidence/report-build.json` | — |
| `docs/reports/stage1-evidence/report-fixtures.json` | — |
| `docs/reports/stage1-evidence/report-terminal-fixtures.json` | — |
| `docs/reports/stage1-evidence/tradeoff-fixtures.json` | — |
| `docs/reports/stage1-evidence/tradeoff.json` | — |
| `docs/reports/stage1-handover-dossier.md` | — |
| `docs/reports/stage1-materials.md` | — |
| `docs/reports/stage1-span-metrics-draft.md` | — |
| `docs/reports/stage1-technical-report.md` | — |
| `docs/reports/tz-checklist.md` | — |
| `docs/reports/tz-excerpts-4-1-4-2.md` | — |
| `docs/reports/v6-auto-campaign.md` | — |
| `docs/reports/v6-auto-evidence/fixtures.json` | — |
| `docs/reports/v6-auto-evidence/qc.json` | — |
| `docs/reports/v6-auxiliary-evidence/auxiliary-coordinate-signatures.json` | — |
| `docs/reports/v6-auxiliary-evidence/auxiliary-experiment.json` | — |
| `docs/reports/v6-auxiliary-evidence/auxiliary-mapping.json` | — |
| `docs/reports/v6-auxiliary-evidence/auxiliary-qc.json` | — |
| `docs/reports/v6-auxiliary-evidence/auxiliary-registry-receipt.json` | — |
| `docs/reports/v6-auxiliary-evidence/census.json` | — |
| `docs/reports/v6-auxiliary-evidence/feature-semantics.json` | — |
| `docs/reports/v6-auxiliary-evidence/index.json` | — |
| `docs/reports/v6-auxiliary-evidence/mfava-human-probe.json` | — |
| `docs/reports/v6-auxiliary-evidence/translation-audit-v6.json` | — |
| `docs/reports/v6-contract40-evidence/audit-first-authored-failure.json` | — |
| `docs/reports/v6-contract40-evidence/authored-failure-diagnostic.json` | — |
| `docs/reports/v6-contract40-evidence/authored-success.json` | — |
| `docs/reports/v6-contract40-evidence/browser-failure-diagnostic.json` | — |
| `docs/reports/v6-contract40-evidence/completed-historical.json` | — |
| `docs/reports/v6-contract40-evidence/completed-selection-results.md` | — |
| `docs/reports/v6-contract40-evidence/completed-selection.json` | — |
| `docs/reports/v6-contract40-evidence/completion-authored-success.json` | — |
| `docs/reports/v6-contract40-evidence/completion-first-authored-failure.json` | — |
| `docs/reports/v6-contract40-evidence/completion-initial-preregistration-plan.json` | — |
| `docs/reports/v6-contract40-evidence/failed-select-error.json` | — |
| `docs/reports/v6-contract40-evidence/failed-select-partial.json` | — |
| `docs/reports/v6-contract40-evidence/failed-select-retained-audit.json` | — |
| `docs/reports/v6-contract40-evidence/failed-select-status.md` | — |
| `docs/reports/v6-contract40-evidence/initial-preregistration-plan.json` | — |
| `docs/reports/v6-contract40-evidence/v6-contract40-inputs.json` | — |
| `docs/reports/v6-contract40.md` | — |
| `docs/reports/v6-final-campaign.md` | — |
| `docs/reports/v6-final-evidence/arbitrate.json` | — |
| `docs/reports/v6-final-evidence/core-fixtures.json` | — |
| `docs/reports/v6-final-evidence/freeze.json` | — |
| `docs/reports/v6-final-evidence/numerical-fixtures-serialization.json` | — |
| `docs/reports/v6-final-evidence/numerical-fixtures.json` | — |
| `docs/reports/v6-final-evidence/original-blind-export.json` | — |
| `docs/reports/v6-final-evidence/seal-A.json` | — |
| `docs/reports/v6-final-evidence/seal-B.json` | — |
| `docs/reports/v6-final-evidence/silver-preflight.json` | — |
| `docs/reports/v6-final-evidence/silver.json` | — |
| `docs/reports/v6-final-evidence/stack.json` | — |
| `docs/reports/v6-final-evidence/v6-final-campaign.yml.archived` | — |
| `docs/reports/v6-final-evidence/val.json` | — |
| `docs/reports/v6-next-curriculum-type.md` | — |
| `docs/reports/v6-next-evidence/index.json` | — |
| `docs/reports/v6-next-evidence/v6-next-experiment-feature-semantics.json` | — |
| `docs/reports/v6-next-evidence/v6-next-experiment.json` | — |
| `docs/reports/v6-next-evidence/v6-next-noise.json` | — |
| `docs/reports/v6-next-evidence/v6-next-prepare.json` | — |
| `docs/reports/v6-next-noise.md` | — |
| `docs/reports/v6-oof-aggregate.md` | — |
| `docs/reports/v6-oof-evidence/human-allocation-proposal.json` | — |
| `docs/reports/v6-oof-evidence/initial-preregistration-plan.json` | — |
| `docs/reports/v6-oof-evidence/mixed-stratum-preparation-failure.json` | — |
| `docs/reports/v6-oof-evidence/pre-fit-log-transport-failure.json` | — |
| `docs/reports/v6-oof-evidence/v6-human-proposal.json` | — |
| `docs/reports/v6-oof-evidence/v6-oof-confirmation.json` | — |
| `docs/reports/v6-oof-evidence/v6-oof-inputs.json` | — |
| `docs/reports/v6-oof-evidence/v6-oof-selection.json` | — |
| `docs/reports/v6-parallel-evidence/feature-semantics.json` | — |
| `docs/reports/v6-parallel-evidence/index.json` | — |
| `docs/reports/v6-parallel-evidence/v6-front-coordinates.json` | — |
| `docs/reports/v6-parallel-evidence/v6-front-correction-log.json` | — |
| `docs/reports/v6-parallel-evidence/v6-front-freeze.json` | — |
| `docs/reports/v6-parallel-evidence/v6-front-mining.json` | — |
| `docs/reports/v6-parallel-evidence/v6-front-registry-receipt.json` | — |
| `docs/reports/v6-parallel-evidence/v6-front-study.json` | — |
| `docs/reports/v6-parallel-front.md` | — |
| `docs/reports/v6-qc-ablation.md` | — |
| `docs/reports/v6-qc-evidence/authored-success.json` | — |
| `docs/reports/v6-qc-evidence/first-authored-failure.json` | — |
| `docs/reports/v6-qc-evidence/global-actor-route-authored.json` | — |
| `docs/reports/v6-qc-evidence/initial-preregistration-plan.json` | — |
| `docs/reports/v6-qc-evidence/ordinary-actual-target-preflight.json` | — |
| `docs/reports/v6-qc-evidence/ordinary-authored-fixtures.json` | — |
| `docs/reports/v6-qc-evidence/ordinary-completed-selection-results.md` | — |
| `docs/reports/v6-qc-evidence/ordinary-completed-selection.json` | — |
| `docs/reports/v6-qc-evidence/ordinary-initial-authored-FAIL.json` | — |
| `docs/reports/v6-qc-evidence/ordinary-initial-authored-plan.json` | — |
| `docs/reports/v6-qc-evidence/plaintext-authored-fixtures.json` | — |
| `docs/reports/v6-qc-evidence/plaintext-authored-saved-JUnit-diagnostic.json` | — |
| `docs/reports/v6-qc-evidence/plaintext-authored-saved-JUnit-run.json` | — |
| `docs/reports/v6-qc-evidence/plaintext-exact-rebuild.json` | — |
| `docs/reports/v6-qc-evidence/plaintext-initial-authored-FAIL.json` | — |
| `docs/reports/v6-qc-evidence/plaintext-initial-authored-plan.json` | — |
| `docs/reports/v6-qc-evidence/preflight-completion-authored.json` | — |
| `docs/reports/v6-qc-evidence/preflight-failure.json` | — |
| `docs/reports/v6-qc-evidence/preflight-path-completion-diagnosis.json` | — |
| `docs/reports/v6-qc-evidence/preflight-path-completion-failure.json` | — |
| `docs/reports/v6-qc-evidence/preflight-readonly-diagnosis.json` | — |
| `docs/reports/v6-qc-evidence/target-completion-authored.json` | — |
| `docs/reports/v6-qc-evidence/transport-feasibility-audit.json` | — |
| `docs/reports/v6-qc-evidence/transport-feasibility-authored-failure.json` | — |
| `docs/reports/v6-qc-evidence/transport-feasibility-initial-plan.json` | — |
| `docs/reports/v6-qc-plaintext.md` | — |
| `docs/reports/v6-qc-transport-feasibility.md` | — |
| `docs/reports/v6-qc-transport-storage.md` | — |
| `docs/reports/v7-diagnostics.md` | — |
| `docs/reports/v7-engineering-002.md` | — |
| `docs/reports/v7-evidence/engineering-002-fixtures.json` | — |
| `docs/reports/v7-evidence/engineering-fixtures.json` | — |
| `docs/reports/v7-evidence/engineering-pilot-001-base.json` | — |
| `docs/reports/v7-evidence/engineering-pilot-001-small.json` | — |
| `docs/reports/v7-evidence/engineering-pilot-002-base.json` | — |
| `docs/reports/v7-evidence/engineering-pilot-002-small.json` | — |
| `docs/reports/v7-evidence/engineering-pilot-log-transport-failure.json` | — |
| `docs/reports/v7-evidence/integrity-001-fixtures.json` | — |
| `docs/reports/v7-evidence/integrity-001-quantization-base.json` | — |
| `docs/reports/v7-evidence/integrity-001-quantization-small.json` | — |
| `docs/reports/v7-evidence/learning-diagnostic-001/gold-OOF.json` | — |
| `docs/reports/v7-evidence/learning-diagnostic-001/gold-fold-0.json` | — |
| `docs/reports/v7-evidence/learning-diagnostic-001/gold-fold-1.json` | — |
| `docs/reports/v7-evidence/learning-diagnostic-001/gold-fold-2.json` | — |
| `docs/reports/v7-evidence/learning-diagnostic-001/gold-fold-3.json` | — |
| `docs/reports/v7-evidence/learning-diagnostic-001/gold-fold-4.json` | — |
| `docs/reports/v7-evidence/learning-diagnostic-001/synthetic-dev.json` | — |
| `docs/reports/v7-evidence/learning-generation-10k.json` | — |
| `docs/reports/v7-evidence/learning-generation-20k.json` | — |
| `docs/reports/v7-evidence/learning-parallel-wave-001/wave1-ce-w2-e3-OOF.json` | — |
| `docs/reports/v7-evidence/learning-parallel-wave-001/wave1-ce-w2-e3-outer-0.json` | — |
| `docs/reports/v7-evidence/learning-parallel-wave-001/wave1-ce-w2-e3-outer-1.json` | — |
| `docs/reports/v7-evidence/learning-parallel-wave-001/wave1-ce-w2-e3-outer-2.json` | — |
| `docs/reports/v7-evidence/learning-parallel-wave-001/wave1-ce-w2-e3-outer-3.json` | — |
| `docs/reports/v7-evidence/learning-parallel-wave-001/wave1-ce-w2-e3-outer-4.json` | — |
| `docs/reports/v7-evidence/learning-parallel-wave-001/wave1-ce-w2-e3-reuse.json` | — |
| `docs/reports/v7-evidence/learning-parallel-wave-001/wave1-ce-w2-e4-OOF.json` | — |
| `docs/reports/v7-evidence/learning-parallel-wave-001/wave1-ce-w2-e4-outer-0.json` | — |
| `docs/reports/v7-evidence/learning-parallel-wave-001/wave1-ce-w2-e4-outer-1.json` | — |
| `docs/reports/v7-evidence/learning-parallel-wave-001/wave1-ce-w2-e4-outer-2.json` | — |
| `docs/reports/v7-evidence/learning-parallel-wave-001/wave1-ce-w2-e4-outer-3.json` | — |
| `docs/reports/v7-evidence/learning-parallel-wave-001/wave1-ce-w2-e4-outer-4.json` | — |
| `docs/reports/v7-evidence/learning-parallel-wave-001/wave1-ce-w2-e4-reuse.json` | — |
| `docs/reports/v7-evidence/learning-parallel-wave-001/wave1-ce-w2-e5-OOF.json` | — |
| `docs/reports/v7-evidence/learning-parallel-wave-001/wave1-ce-w2-e5-outer-0.json` | — |
| `docs/reports/v7-evidence/learning-parallel-wave-001/wave1-ce-w2-e5-outer-1.json` | — |
| `docs/reports/v7-evidence/learning-parallel-wave-001/wave1-ce-w2-e5-outer-2.json` | — |
| `docs/reports/v7-evidence/learning-parallel-wave-001/wave1-ce-w2-e5-outer-3.json` | — |
| `docs/reports/v7-evidence/learning-parallel-wave-001/wave1-ce-w2-e5-outer-4.json` | — |
| `docs/reports/v7-evidence/learning-parallel-wave-001/wave1-ce-w2-e5-reuse.json` | — |
| `docs/reports/v7-evidence/learning-parallel-wave-001/wave1-ce-w4-e4-OOF.json` | — |
| `docs/reports/v7-evidence/learning-parallel-wave-001/wave1-ce-w4-e4-outer-0.json` | — |

</details>

<details>
<summary>docs/reports/ · 4 из 5 · v7-evidence/learning-parallel-wave-001/wave1-ce-w4-e4-outer-1.json … v7-evidence/wave7-selection/local-CI-environment-diagnosis.json — было 230, добавлено 0, изменено 0</summary>

| Существовало до | Добавлено или изменено |
|---|---|
| `docs/reports/v7-evidence/learning-parallel-wave-001/wave1-ce-w4-e4-outer-1.json` | — |
| `docs/reports/v7-evidence/learning-parallel-wave-001/wave1-ce-w4-e4-outer-2.json` | — |
| `docs/reports/v7-evidence/learning-parallel-wave-001/wave1-ce-w4-e4-outer-3.json` | — |
| `docs/reports/v7-evidence/learning-parallel-wave-001/wave1-ce-w4-e4-outer-4.json` | — |
| `docs/reports/v7-evidence/learning-parallel-wave-001/wave1-ce-w4-e4-reuse.json` | — |
| `docs/reports/v7-evidence/learning-parallel-wave-001/wave1-focal-w2-e4-OOF.json` | — |
| `docs/reports/v7-evidence/learning-parallel-wave-001/wave1-focal-w2-e4-outer-0.json` | — |
| `docs/reports/v7-evidence/learning-parallel-wave-001/wave1-focal-w2-e4-outer-1.json` | — |
| `docs/reports/v7-evidence/learning-parallel-wave-001/wave1-focal-w2-e4-outer-2.json` | — |
| `docs/reports/v7-evidence/learning-parallel-wave-001/wave1-focal-w2-e4-outer-3.json` | — |
| `docs/reports/v7-evidence/learning-parallel-wave-001/wave1-focal-w2-e4-outer-4.json` | — |
| `docs/reports/v7-evidence/learning-parallel-wave-001/wave1-focal-w2-e4-reuse.json` | — |
| `docs/reports/v7-evidence/learning-parallel-wave-001/wave1-focal-w4-e4-OOF.json` | — |
| `docs/reports/v7-evidence/learning-parallel-wave-001/wave1-focal-w4-e4-outer-0.json` | — |
| `docs/reports/v7-evidence/learning-parallel-wave-001/wave1-focal-w4-e4-outer-1.json` | — |
| `docs/reports/v7-evidence/learning-parallel-wave-001/wave1-focal-w4-e4-outer-2.json` | — |
| `docs/reports/v7-evidence/learning-parallel-wave-001/wave1-focal-w4-e4-outer-3.json` | — |
| `docs/reports/v7-evidence/learning-parallel-wave-001/wave1-focal-w4-e4-outer-4.json` | — |
| `docs/reports/v7-evidence/learning-parallel-wave-001/wave1-focal-w4-e4-reuse.json` | — |
| `docs/reports/v7-evidence/learning-small-ce-001/OOF.json` | — |
| `docs/reports/v7-evidence/learning-small-ce-001/outer-0.json` | — |
| `docs/reports/v7-evidence/learning-small-ce-001/outer-1.json` | — |
| `docs/reports/v7-evidence/learning-small-ce-001/outer-2.json` | — |
| `docs/reports/v7-evidence/learning-small-ce-001/outer-3.json` | — |
| `docs/reports/v7-evidence/learning-small-ce-001/outer-4.json` | — |
| `docs/reports/v7-evidence/learning-small-ce-001/pretrain.json` | — |
| `docs/reports/v7-evidence/learning-small-ce-prefix-001/OOF.json` | — |
| `docs/reports/v7-evidence/learning-small-ce-prefix-001/outer-0.json` | — |
| `docs/reports/v7-evidence/learning-small-ce-prefix-001/outer-1.json` | — |
| `docs/reports/v7-evidence/learning-small-ce-prefix-001/outer-2.json` | — |
| `docs/reports/v7-evidence/learning-small-ce-prefix-001/outer-3.json` | — |
| `docs/reports/v7-evidence/learning-small-ce-prefix-001/outer-4.json` | — |
| `docs/reports/v7-evidence/learning-small-ce-prefix-001/pretrain.json` | — |
| `docs/reports/v7-evidence/learning-wave2-001/authored-tests.json` | — |
| `docs/reports/v7-evidence/learning-wave2-001/handoff-diagnostic.json` | — |
| `docs/reports/v7-evidence/learning-wave2-001/shared-section-0-progress-0001.json` | — |
| `docs/reports/v7-evidence/learning-wave2-001/shared-section-0-progress-0250.json` | — |
| `docs/reports/v7-evidence/learning-wave2-001/shared-section-0-progress-0500.json` | — |
| `docs/reports/v7-evidence/learning-wave2-001/shared-section-0-progress-0750.json` | — |
| `docs/reports/v7-evidence/learning-wave2-001/shared-section-0-progress-1000.json` | — |
| `docs/reports/v7-evidence/learning-wave2-001/shared-section-0-progress-1250.json` | — |
| `docs/reports/v7-evidence/learning-wave2-001/shared-section-0-progress-1251.json` | — |
| `docs/reports/v7-evidence/learning-wave2-001/shared-section-0.json` | — |
| `docs/reports/v7-evidence/learning-wave2-001/shared-section-1-failure.json` | — |
| `docs/reports/v7-evidence/learning-wave2-002/code-only-authored-tests.json` | — |
| `docs/reports/v7-evidence/learning-wave2-002/recovery-001-authored-tests-failure.json` | — |
| `docs/reports/v7-evidence/learning-wave2-003/code-only-authored-tests.json` | — |
| `docs/reports/v7-evidence/learning-wave2-003/recovery-002-section1-failure.json` | — |
| `docs/reports/v7-evidence/learning-wave2-003/recovery-authored-tests.json` | — |
| `docs/reports/v7-evidence/learning-wave2-003/style-preflight.json` | — |
| `docs/reports/v7-evidence/learning-wave2-004/code-only-authored-tests.json` | — |
| `docs/reports/v7-evidence/learning-wave2-004/recovery-authored-tests.json` | — |
| `docs/reports/v7-evidence/learning-wave2-004/runtime-admission-preview.json` | — |
| `docs/reports/v7-evidence/learning-wave2-004/shared-section-1-handoff.json` | — |
| `docs/reports/v7-evidence/learning-wave2-004/shared-section-1-progress-1252.json` | — |
| `docs/reports/v7-evidence/learning-wave2-004/shared-section-1.json` | — |
| `docs/reports/v7-evidence/learning-wave2-004/shared-section-2-handoff.json` | — |
| `docs/reports/v7-evidence/learning-wave2-004/shared-section-2-progress-2503.json` | — |
| `docs/reports/v7-evidence/learning-wave2-004/style-preflight.json` | — |
| `docs/reports/v7-evidence/learning-wave2-005/all8-full-OOF.json` | — |
| `docs/reports/v7-evidence/learning-wave2-005/failed-job-annotation.json` | — |
| `docs/reports/v7-evidence/learning-wave2-005/first-train-updates-39.json` | — |
| `docs/reports/v7-evidence/learning-wave2-005/first-train-updates-40.json` | — |
| `docs/reports/v7-evidence/learning-wave2-005/run-47914936641-final-metadata.json` | — |
| `docs/reports/v7-evidence/learning-wave2-005/run-48223495408-aggregate-transport.json` | — |
| `docs/reports/v7-evidence/learning-wave2-005/run-48223495408-final-metadata.json` | — |
| `docs/reports/v7-evidence/learning-wave2-005/run-48223773061-aggregate-transport.json` | — |
| `docs/reports/v7-evidence/learning-wave2-005/run-48223773061-final-metadata.json` | — |
| `docs/reports/v7-evidence/learning-wave2-005/shared-pretrain-complete-5004.json` | — |
| `docs/reports/v7-evidence/learning-wave3-001/aggregate-transport.json` | — |
| `docs/reports/v7-evidence/learning-wave3-001/decision.json` | — |
| `docs/reports/v7-evidence/learning-wave3-001/first-committed-updates-10.json` | — |
| `docs/reports/v7-evidence/learning-wave3-complete/actual-durable-journals-all80-plus-reused20.json` | — |
| `docs/reports/v7-evidence/learning-wave3-complete/actual-durable-journals-authentication.json` | — |
| `docs/reports/v7-evidence/learning-wave3-complete/all-jobs-and-artifacts.json` | — |
| `docs/reports/v7-evidence/learning-wave3-complete/authenticated-aggregate-manifest.json` | — |
| `docs/reports/v7-evidence/learning-wave3-complete/bounded-primary-C40.csv` | — |
| `docs/reports/v7-evidence/learning-wave3-complete/budget40-OOF.json` | — |
| `docs/reports/v7-evidence/learning-wave3-complete/overshooting-primary-C40.csv` | — |
| `docs/reports/v7-evidence/learning-wave3-complete/schedules-and-first-committed-engine-progress.json` | — |
| `docs/reports/v7-evidence/learning-wave3-complete/style-TV0-all20.json` | — |
| `docs/reports/v7-evidence/learning-wave3-complete/unrestricted.csv` | — |
| `docs/reports/v7-evidence/learning-wave3-complete/wave4-initial-prepare-failure.json` | — |
| `docs/reports/v7-evidence/learning-wave4-fusion/all-jobs-and-artifacts.json` | — |
| `docs/reports/v7-evidence/learning-wave4-fusion/authenticated-aggregate-manifest.json` | — |
| `docs/reports/v7-evidence/learning-wave4-fusion/complete-OOF.json` | — |
| `docs/reports/v7-evidence/learning-wave4-fusion/primary-and-sensitivity.csv` | — |
| `docs/reports/v7-evidence/learning-wave4-fusion/ten-actual-meta-fits.json` | — |
| `docs/reports/v7-evidence/learning-wave5-check/first-FULL5-fusion.json` | — |
| `docs/reports/v7-evidence/learning-wave5-check/last-partial-wave.json` | — |
| `docs/reports/v7-evidence/learning-wave5-close/989ae52-actual-CI-base5004-journal-audit.json` | — |
| `docs/reports/v7-evidence/learning-wave5-close/989ae52-actual-augmentation-strict-QC-PASS.json` | — |
| `docs/reports/v7-evidence/learning-wave5-close/989ae52-actual-base-crash-recovery-update835.json` | — |
| `docs/reports/v7-evidence/learning-wave5-close/989ae52-actual-candidate-QC-and-targeted-replacements.json` | — |
| `docs/reports/v7-evidence/learning-wave5-close/989ae52-adopted-raw-audit-and-crash-recovery-intent.json` | — |
| `docs/reports/v7-evidence/learning-wave5-close/989ae52-fold-base-0-aggregate.json` | — |
| `docs/reports/v7-evidence/learning-wave5-close/989ae52-fold-base-1-aggregate.json` | — |
| `docs/reports/v7-evidence/learning-wave5-close/989ae52-fold-base-2-aggregate.json` | — |
| `docs/reports/v7-evidence/learning-wave5-close/989ae52-fold-base-3-aggregate.json` | — |
| `docs/reports/v7-evidence/learning-wave5-close/989ae52-fold-gbm-small-base-0-aggregate.json` | — |
| `docs/reports/v7-evidence/learning-wave5-close/989ae52-fold-gbm-small-base-1-aggregate.json` | — |
| `docs/reports/v7-evidence/learning-wave5-close/989ae52-fold-gbm-small-base-2-aggregate.json` | — |
| `docs/reports/v7-evidence/learning-wave5-close/989ae52-fold-gbm-small-base-3-aggregate.json` | — |
| `docs/reports/v7-evidence/learning-wave5-close/989ae52-fold-gbm-small-base-4-aggregate.json` | — |
| `docs/reports/v7-evidence/learning-wave5-close/989ae52-fold-gold-augmentation-0-aggregate.json` | — |
| `docs/reports/v7-evidence/learning-wave5-close/989ae52-fold-gold-augmentation-1-aggregate.json` | — |
| `docs/reports/v7-evidence/learning-wave5-close/989ae52-fold-gold-augmentation-2-aggregate.json` | — |
| `docs/reports/v7-evidence/learning-wave5-close/989ae52-fold-gold-augmentation-3-aggregate.json` | — |
| `docs/reports/v7-evidence/learning-wave5-close/989ae52-fold-gold-augmentation-4-aggregate.json` | — |
| `docs/reports/v7-evidence/learning-wave5-close/989ae52-fold-gold-repeat-control-0-aggregate.json` | — |
| `docs/reports/v7-evidence/learning-wave5-close/989ae52-fold-gold-repeat-control-1-aggregate.json` | — |
| `docs/reports/v7-evidence/learning-wave5-close/989ae52-fold-gold-repeat-control-2-aggregate.json` | — |
| `docs/reports/v7-evidence/learning-wave5-close/989ae52-fold-gold-repeat-control-3-aggregate.json` | — |
| `docs/reports/v7-evidence/learning-wave5-close/989ae52-fold-gold-repeat-control-4-aggregate.json` | — |
| `docs/reports/v7-evidence/learning-wave5-close/989ae52-observed-base1000-and-11-partial-sections.json` | — |
| `docs/reports/v7-evidence/learning-wave5-close/989ae52-observed-base5004-and-own-A-first-halves.json` | — |
| `docs/reports/v7-evidence/learning-wave5-close/989ae52-terminal-60fits-19heads-missing-base4.json` | — |
| `docs/reports/v7-evidence/learning-wave5-close/989ae52-terminal-all120-audit-consistency.json` | — |
| `docs/reports/v7-evidence/learning-wave5-close/observed-components-after-last-close-failure.json` | — |
| `docs/reports/v7-evidence/learning-wave5-finish/351fcd8-audit-failure.json` | — |
| `docs/reports/v7-evidence/learning-wave5-finish/351fcd8-saved-fit-inspection.json` | — |
| `docs/reports/v7-evidence/learning-wave5-finish/dc16471-actual-journal-audit.json` | — |
| `docs/reports/v7-evidence/learning-wave5-finish/dc16471-augmentation-QC-failure.json` | — |
| `docs/reports/v7-evidence/learning-wave5-finish/dc16471-generation-shards.json` | — |
| `docs/reports/v7-evidence/learning-wave5-finish/dc16471-last-partial-wave.json` | — |
| `docs/reports/v7-evidence/learning-wave5-finish/dc16471-start-end-FULL5.json` | — |
| `docs/reports/v7-evidence/learning-wave5-finish/dc16471-start-end-outer4-reused-head.json` | — |
| `docs/reports/v7-evidence/learning-wave5-mechanical-close/TABLE.md` | — |
| `docs/reports/v7-evidence/learning-wave5-mechanical-close/VERDICT.json` | — |
| `docs/reports/v7-evidence/learning-wave5-mechanical-close/authenticated-payloads.json` | — |
| `docs/reports/v7-evidence/learning-wave5-mechanical-close/base4-fold.json` | — |
| `docs/reports/v7-evidence/learning-wave5-mechanical-close/closure-content-binding.json` | — |
| `docs/reports/v7-evidence/learning-wave5-mechanical-close/raw-audit.json` | — |
| `docs/reports/v7-evidence/learning-wave5-mechanical-close/result.json` | — |
| `docs/reports/v7-evidence/learning-wave5-mechanical-close/v7-wave5-meta-post-fit-v1.json` | — |
| `docs/reports/v7-evidence/learning-wave5/authenticated-first-observation.json` | — |
| `docs/reports/v7-evidence/learning-wave5/executed-plan.json` | — |
| `docs/reports/v7-evidence/learning-wave5/first-base-update1.json` | — |
| `docs/reports/v7-evidence/learning-wave5/historical-0-refit-A.json` | — |
| `docs/reports/v7-evidence/learning-wave5/historical-1-inner-0.json` | — |
| `docs/reports/v7-evidence/learning-wave5/historical-1-inner-1.json` | — |
| `docs/reports/v7-evidence/learning-wave6-final/actual-self-input-QC.json` | — |
| `docs/reports/v7-evidence/learning-wave6-final/authored-validation.json` | — |
| `docs/reports/v7-evidence/learning-wave6-final/execution-start-receipt.json` | — |
| `docs/reports/v7-evidence/learning-wave6-final/publications/v7-common-preparation-v1--70d774c690e6cca3.json` | — |
| `docs/reports/v7-evidence/learning-wave6-final/publications/v7-wave6-final-independent-admission-v1--5cc6f6b216fd85d5.json` | — |
| `docs/reports/v7-evidence/learning-wave6-final/publications/v7-wave6-final-stage-failure-v1--16d0b32d51c5cc3a.json` | — |
| `docs/reports/v7-evidence/learning-wave6-final/publications/v7-wave6-final-stage-failure-v1--49b12bc7384573f8.json` | — |
| `docs/reports/v7-evidence/learning-wave6-final/publications/v7-wave6-final-truthful-terminal-verdict-v1--d8922ddc933780d8.json` | — |
| `docs/reports/v7-evidence/learning-wave6-final/publications/v7-wave6-self-native-coverage-QC-aggregate-v1--bef5dd21928c0f5c.json` | — |
| `docs/reports/v7-evidence/learning-wave6-final/publications/v7-wave6-three-branch-common-OOF-v1--3bcea84cac99a5e0.json` | — |
| `docs/reports/v7-evidence/learning-wave6-final/terminal-and-successor-authored-validation.json` | — |
| `docs/reports/v7-evidence/learning-wave6-final/terminal-authentication.json` | — |
| `docs/reports/v7-evidence/learning-wave6-final/terminal-verdict.json` | — |
| `docs/reports/v7-evidence/learning-wave6-launch/actual-stage-failures.json` | — |
| `docs/reports/v7-evidence/learning-wave6-launch/actual-unlabeled-pool.json` | — |
| `docs/reports/v7-evidence/learning-wave6-launch/authenticated-launch-payloads.json` | — |
| `docs/reports/v7-evidence/learning-wave6-launch/inert-metadata-repair-validation.json` | — |
| `docs/reports/v7-evidence/learning-wave6-launch/launch.json` | — |
| `docs/reports/v7-evidence/learning-wave6-launch/preparation.json` | — |
| `docs/reports/v7-evidence/learning-wave6-recovery/actual-adopted-FULL5-diagnostics-and-combinations.json` | — |
| `docs/reports/v7-evidence/learning-wave6-recovery/actual-recovery-aggregates.json` | — |
| `docs/reports/v7-evidence/learning-wave6-recovery/adopted-artifact-inventory.json` | — |
| `docs/reports/v7-evidence/learning-wave6-recovery/local-validation.json` | — |
| `docs/reports/v7-evidence/learning-wave6-recovery/new-legal-archive-diagnosis-authentication.json` | — |
| `docs/reports/v7-evidence/learning-wave6-recovery/product-authored-validation.json` | — |
| `docs/reports/v7-evidence/learning-wave6-recovery/readonly-diagnosis-authentication.json` | — |
| `docs/reports/v7-evidence/learning-wave6-recovery/readonly-diagnosis.json` | — |
| `docs/reports/v7-evidence/learning-wave6-registration/local-authored-validation.json` | — |
| `docs/reports/v7-evidence/learning-wave6-registration/predecessor-artifact-inventory.json` | — |
| `docs/reports/v7-evidence/p1-span-mechanism-diagnostic.json` | — |
| `docs/reports/v7-evidence/p1a-ac-saved-evidence.json` | — |
| `docs/reports/v7-evidence/p1a3-ac-saved-evidence.json` | — |
| `docs/reports/v7-evidence/p1b-structured-set-design.json` | — |
| `docs/reports/v7-evidence/parallel-token-answer-sweep/RESULTS.md` | — |
| `docs/reports/v7-evidence/parallel-token-answer-sweep/authentication.json` | — |
| `docs/reports/v7-evidence/parallel-token-answer-sweep/frozen-TV0-e6/aggregate-curve.json` | — |
| `docs/reports/v7-evidence/parallel-token-answer-sweep/frozen-TV0-e6/all-thresholds.csv` | — |
| `docs/reports/v7-evidence/parallel-token-answer-sweep/frozen-TV0-e6/pair_existence-F1-FPR.svg` | — |
| `docs/reports/v7-evidence/parallel-token-answer-sweep/frozen-TV0-e6/pair_existence-all-FPR-le-0_40.csv` | — |
| `docs/reports/v7-evidence/parallel-token-answer-sweep/frozen-TV0-e6/token_level-F1-FPR.svg` | — |
| `docs/reports/v7-evidence/parallel-token-answer-sweep/frozen-TV0-e6/token_level-all-FPR-le-0_40.csv` | — |
| `docs/reports/v7-evidence/parallel-token-answer-sweep/lexical-native-frozen/aggregate-curve.json` | — |
| `docs/reports/v7-evidence/parallel-token-answer-sweep/lexical-native-frozen/all-thresholds.csv` | — |
| `docs/reports/v7-evidence/parallel-token-answer-sweep/lexical-native-frozen/pair_existence-F1-FPR.svg` | — |
| `docs/reports/v7-evidence/parallel-token-answer-sweep/lexical-native-frozen/pair_existence-all-FPR-le-0_40.csv` | — |
| `docs/reports/v7-evidence/parallel-token-answer-sweep/lexical-native-frozen/token_level-F1-FPR.svg` | — |
| `docs/reports/v7-evidence/parallel-token-answer-sweep/lexical-native-frozen/token_level-all-FPR-le-0_40.csv` | — |
| `docs/reports/v7-evidence/parallel-token-answer-sweep/mixed-gbm-base-boundary/aggregate-curve.json` | — |
| `docs/reports/v7-evidence/parallel-token-answer-sweep/mixed-gbm-base-boundary/all-thresholds.csv` | — |
| `docs/reports/v7-evidence/parallel-token-answer-sweep/mixed-gbm-base-boundary/pair_existence-F1-FPR.svg` | — |
| `docs/reports/v7-evidence/parallel-token-answer-sweep/mixed-gbm-base-boundary/pair_existence-all-FPR-le-0_40.csv` | — |
| `docs/reports/v7-evidence/parallel-token-answer-sweep/mixed-gbm-base-boundary/token_level-F1-FPR.svg` | — |
| `docs/reports/v7-evidence/parallel-token-answer-sweep/mixed-gbm-base-boundary/token_level-all-FPR-le-0_40.csv` | — |
| `docs/reports/v7-evidence/parallel-token-answer-sweep/mixed-gbm-small-base-boundary/aggregate-curve.json` | — |
| `docs/reports/v7-evidence/parallel-token-answer-sweep/mixed-gbm-small-base-boundary/all-thresholds.csv` | — |
| `docs/reports/v7-evidence/parallel-token-answer-sweep/mixed-gbm-small-base-boundary/pair_existence-F1-FPR.svg` | — |
| `docs/reports/v7-evidence/parallel-token-answer-sweep/mixed-gbm-small-base-boundary/pair_existence-all-FPR-le-0_40.csv` | — |
| `docs/reports/v7-evidence/parallel-token-answer-sweep/mixed-gbm-small-base-boundary/token_level-F1-FPR.svg` | — |
| `docs/reports/v7-evidence/parallel-token-answer-sweep/mixed-gbm-small-base-boundary/token_level-all-FPR-le-0_40.csv` | — |
| `docs/reports/v7-evidence/parallel-token-answer-sweep/result.json` | — |
| `docs/reports/v7-evidence/parallel-token-answer-sweep/source-admission.json` | — |
| `docs/reports/v7-evidence/preparation-fixtures.json` | — |
| `docs/reports/v7-evidence/training-infrastructure-001-fixtures.json` | — |
| `docs/reports/v7-evidence/training-infrastructure-001-initial-fixtures.json` | — |
| `docs/reports/v7-evidence/wave7-error-navigation/aggregate-validation.json` | — |
| `docs/reports/v7-evidence/wave7-error-navigation/authentication.json` | — |
| `docs/reports/v7-evidence/wave7-error-navigation/publications/v7-wave7-actual-error-navigation-and-next-levers-v2--04592c7242bd7837.json` | — |
| `docs/reports/v7-evidence/wave7-error-navigation/result.json` | — |
| `docs/reports/v7-evidence/wave7-selection/fixture-continuation-start-receipt.json` | — |
| `docs/reports/v7-evidence/wave7-selection/fixture-continuation/RESULTS.md` | — |
| `docs/reports/v7-evidence/wave7-selection/fixture-continuation/authentication.json` | — |
| `docs/reports/v7-evidence/wave7-selection/fixture-continuation/campaign-terminal.json` | — |
| `docs/reports/v7-evidence/wave7-selection/fixture-continuation/evidence-validation.json` | — |
| `docs/reports/v7-evidence/wave7-selection/fixture-continuation/publications/v7-wave7-native-before-science-fixture-failure-audit-v1--17e6cc2f49368931.json` | — |
| `docs/reports/v7-evidence/wave7-selection/fixture-continuation/publications/v7-wave7-native-before-science-fixture-failure-audit-v1--4f77991bde370091.json` | — |
| `docs/reports/v7-evidence/wave7-selection/fixture-continuation/publications/v7-wave7-native-before-science-fixture-failure-audit-v1--6bcd7146d086f1d5.json` | — |
| `docs/reports/v7-evidence/wave7-selection/fixture-continuation/publications/v7-wave7-native-before-science-fixture-failure-audit-v1--d122c768764f8149.json` | — |
| `docs/reports/v7-evidence/wave7-selection/fixture-continuation/publications/v7-wave7-native-before-science-fixture-failure-audit-v1--d414d633a161d7a5.json` | — |
| `docs/reports/v7-evidence/wave7-selection/fixture-continuation/publications/v7-wave7-selection-and-adopted-inputs-campaign-terminal-v1--3d2c100da2d668dc.json` | — |
| `docs/reports/v7-evidence/wave7-selection/fixture-continuation/publications/v7-wave7-targeted-selection-FULL5-v1--665c7bddcd70e776.json` | — |
| `docs/reports/v7-evidence/wave7-selection/fixture-continuation/publications/v7-wave7-targeted-selection-fold-v1--005854d79655b044.json` | — |
| `docs/reports/v7-evidence/wave7-selection/fixture-continuation/publications/v7-wave7-targeted-selection-fold-v1--70252fe81cc207bd.json` | — |
| `docs/reports/v7-evidence/wave7-selection/fixture-continuation/publications/v7-wave7-targeted-selection-fold-v1--76b2fbd35b111230.json` | — |
| `docs/reports/v7-evidence/wave7-selection/fixture-continuation/publications/v7-wave7-targeted-selection-fold-v1--c9579cfb40746883.json` | — |
| `docs/reports/v7-evidence/wave7-selection/fixture-continuation/publications/v7-wave7-targeted-selection-fold-v1--d9fd659c76211c51.json` | — |
| `docs/reports/v7-evidence/wave7-selection/fixture-continuation/selection-result.json` | — |
| `docs/reports/v7-evidence/wave7-selection/fixture-unblock-preflight.json` | — |
| `docs/reports/v7-evidence/wave7-selection/interim-evidence-validation.json` | — |
| `docs/reports/v7-evidence/wave7-selection/local-CI-environment-diagnosis.json` | — |

</details>

<details>
<summary>docs/reports/ · 5 из 5 · v7-evidence/wave7-selection/observed-status.json … v8-val-discipline-draft.patch — было 60, добавлено 0, изменено 0</summary>

| Существовало до | Добавлено или изменено |
|---|---|
| `docs/reports/v7-evidence/wave7-selection/observed-status.json` | — |
| `docs/reports/v7-evidence/wave7-selection/parent-terminal/authentication.json` | — |
| `docs/reports/v7-evidence/wave7-selection/parent-terminal/input-repairs-terminal.json` | — |
| `docs/reports/v7-evidence/wave7-selection/parent-terminal/publications/v7-wave7-actual-pseudo-label-and-classified-score-QC-shard-v1--031df313cde5c895.json` | — |
| `docs/reports/v7-evidence/wave7-selection/parent-terminal/publications/v7-wave7-actual-pseudo-label-and-classified-score-QC-shard-v1--0d117a884b5623bb.json` | — |
| `docs/reports/v7-evidence/wave7-selection/parent-terminal/publications/v7-wave7-actual-pseudo-label-and-classified-score-QC-shard-v1--1820893241c239c5.json` | — |
| `docs/reports/v7-evidence/wave7-selection/parent-terminal/publications/v7-wave7-actual-pseudo-label-and-classified-score-QC-shard-v1--2b7a06eea46568e3.json` | — |
| `docs/reports/v7-evidence/wave7-selection/parent-terminal/publications/v7-wave7-actual-pseudo-label-and-classified-score-QC-shard-v1--33025810895d09d6.json` | — |
| `docs/reports/v7-evidence/wave7-selection/parent-terminal/publications/v7-wave7-actual-pseudo-label-and-classified-score-QC-shard-v1--3bf60291d60d9e85.json` | — |
| `docs/reports/v7-evidence/wave7-selection/parent-terminal/publications/v7-wave7-actual-pseudo-label-and-classified-score-QC-shard-v1--4742714be8c23459.json` | — |
| `docs/reports/v7-evidence/wave7-selection/parent-terminal/publications/v7-wave7-actual-pseudo-label-and-classified-score-QC-shard-v1--56764c667a149a65.json` | — |
| `docs/reports/v7-evidence/wave7-selection/parent-terminal/publications/v7-wave7-actual-pseudo-label-and-classified-score-QC-shard-v1--5fb6f630fdaf8434.json` | — |
| `docs/reports/v7-evidence/wave7-selection/parent-terminal/publications/v7-wave7-actual-pseudo-label-and-classified-score-QC-shard-v1--8fb8142a44209c48.json` | — |
| `docs/reports/v7-evidence/wave7-selection/parent-terminal/publications/v7-wave7-actual-pseudo-label-and-classified-score-QC-shard-v1--bd3f03dd2635d824.json` | — |
| `docs/reports/v7-evidence/wave7-selection/parent-terminal/publications/v7-wave7-actual-pseudo-label-and-classified-score-QC-shard-v1--d0b654dadb6bb5bd.json` | — |
| `docs/reports/v7-evidence/wave7-selection/parent-terminal/publications/v7-wave7-actual-pseudo-label-and-classified-score-QC-shard-v1--d7a40b9c77c0214f.json` | — |
| `docs/reports/v7-evidence/wave7-selection/parent-terminal/publications/v7-wave7-actual-pseudo-label-and-classified-score-QC-shard-v1--e906d0ec6031bdb9.json` | — |
| `docs/reports/v7-evidence/wave7-selection/parent-terminal/publications/v7-wave7-actual-pseudo-label-and-classified-score-QC-shard-v1--ec9d47bc9da2d196.json` | — |
| `docs/reports/v7-evidence/wave7-selection/parent-terminal/publications/v7-wave7-actual-pseudo-label-and-classified-score-QC-shard-v1--f384dc5bcc5bab53.json` | — |
| `docs/reports/v7-evidence/wave7-selection/parent-terminal/publications/v7-wave7-independent-input-amendments-terminal-v1--d69d2fbde67c1e63.json` | — |
| `docs/reports/v7-evidence/wave7-selection/parent-terminal/summary.json` | — |
| `docs/reports/v7-evidence/wave7-selection/parent/authentication.json` | — |
| `docs/reports/v7-evidence/wave7-selection/parent/publications/v7-wave7-adopted-coverage-QC-new-score-QC-admission-v1--a9edce50a9101c03.json` | — |
| `docs/reports/v7-evidence/wave7-selection/parent/publications/v7-wave7-selection-or-input-stage-failure-v1--513eb9bc2d5961f6.json` | — |
| `docs/reports/v7-evidence/wave7-selection/parent/publications/v7-wave7-selection-or-input-stage-failure-v1--b2a00547c6552e2c.json` | — |
| `docs/reports/v7-evidence/wave7-selection/parent/publications/v7-wave7-targeted-selection-FULL5-v1--748d6881bf21c22a.json` | — |
| `docs/reports/v7-evidence/wave7-selection/parent/selection-result.json` | — |
| `docs/reports/v7-evidence/wave7-selection/preflight-validation.json` | — |
| `docs/reports/v7-evidence/wave7-selection/selection-job-annotations.json` | — |
| `docs/reports/v7-evidence/wave7-selection/start-receipt.json` | — |
| `docs/reports/v7-evidence/wave8-fixed-policy-gate/authentication.json` | — |
| `docs/reports/v7-evidence/wave8-fixed-policy-gate/evidence-validation.json` | — |
| `docs/reports/v7-evidence/wave8-fixed-policy-gate/fixed-policy-result.json` | — |
| `docs/reports/v7-evidence/wave8-fixed-policy-gate/preflight.json` | — |
| `docs/reports/v7-evidence/wave8-fixed-policy-gate/publications/v7-wave8-fixed-policy-gate-FULL5-v1--e26dd4516fe7dbfc.json` | — |
| `docs/reports/v7-evidence/wave8-fixed-policy-gate/start-receipt.json` | — |
| `docs/reports/v7-evidence/window-mechanics-fixtures.json` | — |
| `docs/reports/v7-integrity-001.md` | — |
| `docs/reports/v7-learning-cycles.md` | — |
| `docs/reports/v7-parallel-token-answer-sweep-FULL5.md` | — |
| `docs/reports/v7-training-infrastructure-001.md` | — |
| `docs/reports/v7-wave1-full-and-diagnosis.md` | — |
| `docs/reports/v7-wave1-partial.md` | — |
| `docs/reports/v7-wave2-results.md` | — |
| `docs/reports/v7-wave2.md` | — |
| `docs/reports/v7-wave3-budget40.md` | — |
| `docs/reports/v7-wave3-completed-wave4.md` | — |
| `docs/reports/v7-wave3.md` | — |
| `docs/reports/v7-wave5-FULL5-final.md` | — |
| `docs/reports/v7-wave5-observed-results-after-last-close.md` | — |
| `docs/reports/v7-wave6-final-terminal.md` | — |
| `docs/reports/v7-wave6-launch-status.md` | — |
| `docs/reports/v7-wave6-readiness-after-base5004.md` | — |
| `docs/reports/v7-wave6-recovery-blocked-status.md` | — |
| `docs/reports/v7-wave7-error-navigation-FULL5.md` | — |
| `docs/reports/v7-wave7-selection-FULL5.md` | — |
| `docs/reports/v7-wave7-selection-preflight.md` | — |
| `docs/reports/v7-wave7-selection-status.md` | — |
| `docs/reports/v7-wave8-fixed-policy-gate-FULL5.md` | — |
| `docs/reports/v8-val-discipline-draft.patch` | — |

</details>

<details>
<summary>docs/reports/measurement-117812/ — было 0, добавлено 215, изменено 0</summary>

| Существовало до | Добавлено или изменено |
|---|---|
| — | `docs/reports/measurement-117812/01-requirements.md` |
| — | `docs/reports/measurement-117812/02-audit.md` |
| — | `docs/reports/measurement-117812/03-delivery.md` |
| — | `docs/reports/measurement-117812/04a-rank.md` |
| — | `docs/reports/measurement-117812/04b-context.md` |
| — | `docs/reports/measurement-117812/04c-extent.md` |
| — | `docs/reports/measurement-117812/05-final.md` |
| — | `docs/reports/measurement-117812/06-full5.md` |
| — | `docs/reports/measurement-117812/07-raw.json` |
| — | `docs/reports/measurement-117812/07-windows.md` |
| — | `docs/reports/measurement-117812/08-calibration.json` |
| — | `docs/reports/measurement-117812/08-dev-counts.json` |
| — | `docs/reports/measurement-117812/08-development.md` |
| — | `docs/reports/measurement-117812/09-outer.json` |
| — | `docs/reports/measurement-117812/09-results.md` |
| — | `docs/reports/measurement-117812/09-speed.json` |
| — | `docs/reports/measurement-117812/10-trace.json` |
| — | `docs/reports/measurement-117812/10-trace.md` |
| — | `docs/reports/measurement-117812/11-development.md` |
| — | `docs/reports/measurement-117812/11-raw.json` |
| — | `docs/reports/measurement-117812/12-choice.md` |
| — | `docs/reports/measurement-117812/12-raw.json` |
| — | `docs/reports/measurement-117812/13-evaluation.md` |
| — | `docs/reports/measurement-117812/13-results.json` |
| — | `docs/reports/measurement-117812/13-rows.json` |
| — | `docs/reports/measurement-117812/14-alternatives.md` |
| — | `docs/reports/measurement-117812/14-raw.json` |
| — | `docs/reports/measurement-117812/15-audit.json` |
| — | `docs/reports/measurement-117812/15-causes.md` |
| — | `docs/reports/measurement-117812/16-missing.json` |
| — | `docs/reports/measurement-117812/16-pilot.json` |
| — | `docs/reports/measurement-117812/16-pilot.md` |
| — | `docs/reports/measurement-117812/16-rescue.json` |
| — | `docs/reports/measurement-117812/17-compete.json` |
| — | `docs/reports/measurement-117812/17-dev.json` |
| — | `docs/reports/measurement-117812/17-gain.json` |
| — | `docs/reports/measurement-117812/17-rescue.json` |
| — | `docs/reports/measurement-117812/17-selection.md` |
| — | `docs/reports/measurement-117812/18-changes.json` |
| — | `docs/reports/measurement-117812/18-final.json` |
| — | `docs/reports/measurement-117812/18-results.md` |
| — | `docs/reports/measurement-117812/18-rows.json` |
| — | `docs/reports/measurement-117812/18-verified.json` |
| — | `docs/reports/measurement-117812/19-1-outer.json` |
| — | `docs/reports/measurement-117812/19-1-val.csv` |
| — | `docs/reports/measurement-117812/19-2-outer.json` |
| — | `docs/reports/measurement-117812/19-2-val.csv` |
| — | `docs/reports/measurement-117812/19-3-outer.json` |
| — | `docs/reports/measurement-117812/19-3-val.csv` |
| — | `docs/reports/measurement-117812/19-coordinates.csv` |
| — | `docs/reports/measurement-117812/19-data.md` |
| — | `docs/reports/measurement-117812/19-guide.md` |
| — | `docs/reports/measurement-117812/19-results.md` |
| — | `docs/reports/measurement-117812/20-data-raw.json` |
| — | `docs/reports/measurement-117812/20-folds.csv` |
| — | `docs/reports/measurement-117812/20-outer.csv` |
| — | `docs/reports/measurement-117812/20-qc.json` |
| — | `docs/reports/measurement-117812/20-replay.md` |
| — | `docs/reports/measurement-117812/20-results.md` |
| — | `docs/reports/measurement-117812/20-ruf.json` |
| — | `docs/reports/measurement-117812/20-sources.md` |
| — | `docs/reports/measurement-117812/20-transitions.json` |
| — | `docs/reports/measurement-117812/20-uncertainty.json` |
| — | `docs/reports/measurement-117812/20-validation.csv` |
| — | `docs/reports/measurement-117812/21-audit.json` |
| — | `docs/reports/measurement-117812/21-changes.json` |
| — | `docs/reports/measurement-117812/21-diagnostic-only.json` |
| — | `docs/reports/measurement-117812/21-fn.csv` |
| — | `docs/reports/measurement-117812/21-folds.csv` |
| — | `docs/reports/measurement-117812/21-fp.csv` |
| — | `docs/reports/measurement-117812/21-front.csv` |
| — | `docs/reports/measurement-117812/21-line-t.csv` |
| — | `docs/reports/measurement-117812/21-near.csv` |
| — | `docs/reports/measurement-117812/21-pareto-t.csv` |
| — | `docs/reports/measurement-117812/21-proximity.json` |
| — | `docs/reports/measurement-117812/21-reserve-diagnostic.json` |
| — | `docs/reports/measurement-117812/21-results.csv` |
| — | `docs/reports/measurement-117812/21-results.md` |
| — | `docs/reports/measurement-117812/21-sources.json` |
| — | `docs/reports/measurement-117812/21-tradeoff.json` |
| — | `docs/reports/measurement-117812/21-validation.csv` |
| — | `docs/reports/measurement-117812/21-verified.json` |
| — | `docs/reports/measurement-117812/22-bootstrap.json` |
| — | `docs/reports/measurement-117812/22-extra-bootstrap.json` |
| — | `docs/reports/measurement-117812/22-extra-folds.csv` |
| — | `docs/reports/measurement-117812/22-extra-results.csv` |
| — | `docs/reports/measurement-117812/22-extra-validation.csv` |
| — | `docs/reports/measurement-117812/22-extra-verified.json` |
| — | `docs/reports/measurement-117812/22-folds-a.csv` |
| — | `docs/reports/measurement-117812/22-folds-b.csv` |
| — | `docs/reports/measurement-117812/22-hard.json` |
| — | `docs/reports/measurement-117812/22-local.json` |
| — | `docs/reports/measurement-117812/22-probes.json` |
| — | `docs/reports/measurement-117812/22-profile.json` |
| — | `docs/reports/measurement-117812/22-results.csv` |
| — | `docs/reports/measurement-117812/22-results.md` |
| — | `docs/reports/measurement-117812/22-start.json` |
| — | `docs/reports/measurement-117812/22-terra.json` |
| — | `docs/reports/measurement-117812/22-validation.csv` |
| — | `docs/reports/measurement-117812/22-verified.json` |
| — | `docs/reports/measurement-117812/23-consensus-scores.csv` |
| — | `docs/reports/measurement-117812/23-consensus-verification.json` |
| — | `docs/reports/measurement-117812/23-cost-scores.csv` |
| — | `docs/reports/measurement-117812/23-cost-verification.json` |
| — | `docs/reports/measurement-117812/23-data.json` |
| — | `docs/reports/measurement-117812/23-diagnostic.json` |
| — | `docs/reports/measurement-117812/23-final-coords.json` |
| — | `docs/reports/measurement-117812/23-focus-scores.csv` |
| — | `docs/reports/measurement-117812/23-focus-verification.json` |
| — | `docs/reports/measurement-117812/23-guard-scores.csv` |
| — | `docs/reports/measurement-117812/23-guard-verification.json` |
| — | `docs/reports/measurement-117812/23-intervals.json` |
| — | `docs/reports/measurement-117812/23-join-scores.csv` |
| — | `docs/reports/measurement-117812/23-join-verification.json` |
| — | `docs/reports/measurement-117812/23-jury-scores.csv` |
| — | `docs/reports/measurement-117812/23-jury-verification.json` |
| — | `docs/reports/measurement-117812/23-key-folds.csv` |
| — | `docs/reports/measurement-117812/23-local-scores.csv` |
| — | `docs/reports/measurement-117812/23-local-verification.json` |
| — | `docs/reports/measurement-117812/23-place-scores.csv` |
| — | `docs/reports/measurement-117812/23-place-verification.json` |
| — | `docs/reports/measurement-117812/23-repeat.json` |
| — | `docs/reports/measurement-117812/23-results.md` |
| — | `docs/reports/measurement-117812/23-snap-scores.csv` |
| — | `docs/reports/measurement-117812/23-snap-verification.json` |
| — | `docs/reports/measurement-117812/23-verification.json` |
| — | `docs/reports/measurement-117812/24-coords.json` |
| — | `docs/reports/measurement-117812/24-data.json` |
| — | `docs/reports/measurement-117812/24-endpoints-summary.json` |
| — | `docs/reports/measurement-117812/24-patch-summary.json` |
| — | `docs/reports/measurement-117812/24-protocol.md` |
| — | `docs/reports/measurement-117812/24-results.md` |
| — | `docs/reports/measurement-117812/24-scores.json` |
| — | `docs/reports/measurement-117812/24-stack-summary.json` |
| — | `docs/reports/measurement-117812/24-val.json` |
| — | `docs/reports/measurement-117812/25-coords.json` |
| — | `docs/reports/measurement-117812/25-data.json` |
| — | `docs/reports/measurement-117812/25-protocol.md` |
| — | `docs/reports/measurement-117812/25-results.md` |
| — | `docs/reports/measurement-117812/25-scores.json` |
| — | `docs/reports/measurement-117812/25-val.json` |
| — | `docs/reports/measurement-117812/26-coords.json` |
| — | `docs/reports/measurement-117812/26-protocol.md` |
| — | `docs/reports/measurement-117812/26-results.md` |
| — | `docs/reports/measurement-117812/26-scores.json` |
| — | `docs/reports/measurement-117812/26-val.json` |
| — | `docs/reports/measurement-117812/27-protocol.md` |
| — | `docs/reports/measurement-117812/27-results.md` |
| — | `docs/reports/measurement-117812/27-uncertainty.json` |
| — | `docs/reports/measurement-117812/27-val.json` |
| — | `docs/reports/measurement-117812/28-chosen-coords.json` |
| — | `docs/reports/measurement-117812/28-full.json` |
| — | `docs/reports/measurement-117812/28-matrix.json` |
| — | `docs/reports/measurement-117812/28-mining.json` |
| — | `docs/reports/measurement-117812/28-protocol.md` |
| — | `docs/reports/measurement-117812/28-scores.json` |
| — | `docs/reports/measurement-117812/28-val.json` |
| — | `docs/reports/measurement-117812/29-chosen-coords.json` |
| — | `docs/reports/measurement-117812/29-matrix.json` |
| — | `docs/reports/measurement-117812/29-protocol.md` |
| — | `docs/reports/measurement-117812/29-scores.json` |
| — | `docs/reports/measurement-117812/29-training.json` |
| — | `docs/reports/measurement-117812/29-val.json` |
| — | `docs/reports/measurement-117812/30-bounds.json` |
| — | `docs/reports/measurement-117812/30-chosen-coords.json` |
| — | `docs/reports/measurement-117812/30-matrix.json` |
| — | `docs/reports/measurement-117812/30-protocol.md` |
| — | `docs/reports/measurement-117812/30-scores.json` |
| — | `docs/reports/measurement-117812/30-val.json` |
| — | `docs/reports/measurement-117812/31-bounds.json` |
| — | `docs/reports/measurement-117812/31-chosen-coords.json` |
| — | `docs/reports/measurement-117812/31-matrix.json` |
| — | `docs/reports/measurement-117812/31-protocol.md` |
| — | `docs/reports/measurement-117812/31-results.md` |
| — | `docs/reports/measurement-117812/31-scores.json` |
| — | `docs/reports/measurement-117812/31-summary.csv` |
| — | `docs/reports/measurement-117812/31-val.json` |
| — | `docs/reports/measurement-117812/32-bounds.json` |
| — | `docs/reports/measurement-117812/32-ceiling.json` |
| — | `docs/reports/measurement-117812/32-chosen-coords.json` |
| — | `docs/reports/measurement-117812/32-inside-coords.json` |
| — | `docs/reports/measurement-117812/32-protocol.md` |
| — | `docs/reports/measurement-117812/32-scores.json` |
| — | `docs/reports/measurement-117812/32-val.json` |
| — | `docs/reports/measurement-117812/33-bounds.json` |
| — | `docs/reports/measurement-117812/33-chosen-coords.json` |
| — | `docs/reports/measurement-117812/33-protocol.md` |
| — | `docs/reports/measurement-117812/33-results.md` |
| — | `docs/reports/measurement-117812/33-scores.json` |
| — | `docs/reports/measurement-117812/33-summary.csv` |
| — | `docs/reports/measurement-117812/33-training.json` |
| — | `docs/reports/measurement-117812/33-val.json` |
| — | `docs/reports/measurement-117812/baseline.json` |
| — | `docs/reports/measurement-117812/before-cache.json` |
| — | `docs/reports/measurement-117812/boundary.json` |
| — | `docs/reports/measurement-117812/ci-timing.json` |
| — | `docs/reports/measurement-117812/contrast-results.json` |
| — | `docs/reports/measurement-117812/delivery-lexical.json` |
| — | `docs/reports/measurement-117812/delivery-model.json` |
| — | `docs/reports/measurement-117812/exe-val.json` |
| — | `docs/reports/measurement-117812/exe.json` |
| — | `docs/reports/measurement-117812/filter.json` |
| — | `docs/reports/measurement-117812/full5-extent.json` |
| — | `docs/reports/measurement-117812/independent.json` |
| — | `docs/reports/measurement-117812/local.json` |
| — | `docs/reports/measurement-117812/minimal.json` |
| — | `docs/reports/measurement-117812/model-val.json` |
| — | `docs/reports/measurement-117812/replay.json` |
| — | `docs/reports/measurement-117812/research.json` |
| — | `docs/reports/measurement-117812/short.json` |
| — | `docs/reports/measurement-117812/source-identity.json` |
| — | `docs/reports/measurement-117812/stability.json` |
| — | `docs/reports/measurement-117812/tests.json` |
| — | `docs/reports/measurement-117812/uncertainty.json` |
| — | `docs/reports/measurement-117812/vote.json` |

</details>

<details>
<summary>.github/ — было 86, добавлено 0, изменено 0</summary>

| Существовало до | Добавлено или изменено |
|---|---|
| `.github/workflows/adapter.yml` | — |
| `.github/workflows/augmentation.yml` | — |
| `.github/workflows/auxiliary-data-v6.yml` | — |
| `.github/workflows/bench.yml` | — |
| `.github/workflows/ci.yml` **main Δ** | — |
| `.github/workflows/contract-share.yml` | — |
| `.github/workflows/dashboard.yml` | — |
| `.github/workflows/decoder.yml` | — |
| `.github/workflows/encoder-swap.yml` | — |
| `.github/workflows/evaluate.yml` **main Δ** | — |
| `.github/workflows/exe.yml` | — |
| `.github/workflows/fnfp-campaign.yml` | — |
| `.github/workflows/free-selector.yml` | — |
| `.github/workflows/gold-review-v6.yml` | — |
| `.github/workflows/levers-v6.yml` | — |
| `.github/workflows/metrics.yml` | — |
| `.github/workflows/model-head.yml` | — |
| `.github/workflows/model-verify.yml` | — |
| `.github/workflows/multierror-diagnosis.yml` | — |
| `.github/workflows/multierror-select.yml` | — |
| `.github/workflows/new-human-v6.yml` | — |
| `.github/workflows/p20-recovery.yml` | — |
| `.github/workflows/p43-synthetic.yml` | — |
| `.github/workflows/package.yml` | — |
| `.github/workflows/paired-verifier.yml` | — |
| `.github/workflows/release.yml` | — |
| `.github/workflows/runtime-lab.yml` | — |
| `.github/workflows/runtime-repair.yml` | — |
| `.github/workflows/selective-recall.yml` | — |
| `.github/workflows/semantic.yml` | — |
| `.github/workflows/session-v5-control.yml` | — |
| `.github/workflows/share-calibration.yml` | — |
| `.github/workflows/stage1-consolidation.yml` | — |
| `.github/workflows/stage1-modern-encoder.yml` | — |
| `.github/workflows/stage1-report.yml` | — |
| `.github/workflows/train-encoder.yml` | — |
| `.github/workflows/train.yml` | — |
| `.github/workflows/v6-authored-browser-diagnostic.yml` | — |
| `.github/workflows/v6-auto-label-qc.yml` | — |
| `.github/workflows/v6-contract40-audit-fixture-diagnostic.yml` | — |
| `.github/workflows/v6-contract40-completion.yml` | — |
| `.github/workflows/v6-contract40-existing-audit.yml` | — |
| `.github/workflows/v6-contract40.yml` | — |
| `.github/workflows/v6-next.yml` | — |
| `.github/workflows/v6-oof.yml` | — |
| `.github/workflows/v6-qc-ablation.yml` | — |
| `.github/workflows/v6-qc-completion-failure-trace.yml` | — |
| `.github/workflows/v6-qc-forward-global-actor.yml` | — |
| `.github/workflows/v6-qc-ordinary.yml` | — |
| `.github/workflows/v6-qc-plaintext-junit.yml` | — |
| `.github/workflows/v6-qc-plaintext.yml` | — |
| `.github/workflows/v6-qc-preflight-completion.yml` | — |
| `.github/workflows/v6-qc-preflight-diagnosis.yml` | — |
| `.github/workflows/v6-qc-target-completion.yml` | — |
| `.github/workflows/v6-qc-transport-authored-diagnostic.yml` | — |
| `.github/workflows/v6-qc-transport-feasibility.yml` | — |
| `.github/workflows/v7-data-preparation.yml` | — |
| `.github/workflows/v7-engineering-pilot-002.yml` | — |
| `.github/workflows/v7-engineering-pilot.yml` | — |
| `.github/workflows/v7-next-token-product-sweep.yml` | — |
| `.github/workflows/v7-parallel-token-answer-sweep.yml` | — |
| `.github/workflows/v7-pilot-log-diagnostic.yml` | — |
| `.github/workflows/v7-wave2-complete.yml` | — |
| `.github/workflows/v7-wave2.yml` | — |
| `.github/workflows/v7-wave3-budget40.yml` | — |
| `.github/workflows/v7-wave3.yml` | — |
| `.github/workflows/v7-wave4-fusion.yml` | — |
| `.github/workflows/v7-wave5-close.yml` | — |
| `.github/workflows/v7-wave5-finish.yml` | — |
| `.github/workflows/v7-wave5-last-close.yml` | — |
| `.github/workflows/v7-wave5-mechanical-close.yml` | — |
| `.github/workflows/v7-wave5.yml` | — |
| `.github/workflows/v7-wave6-archive-diagnostic.yml` | — |
| `.github/workflows/v7-wave6-common.yml` | — |
| `.github/workflows/v7-wave6-finish-fit-node.yml` | — |
| `.github/workflows/v7-wave6-finish.yml` | — |
| `.github/workflows/v7-wave6-fit-node.yml` | — |
| `.github/workflows/v7-wave6-readonly-trace.yml` | — |
| `.github/workflows/v7-wave6-recovery-fit-node.yml` | — |
| `.github/workflows/v7-wave6-recovery.yml` | — |
| `.github/workflows/v7-wave7-error-navigation.yml` | — |
| `.github/workflows/v7-wave7-input-fit-node.yml` | — |
| `.github/workflows/v7-wave7-selection-continue.yml` | — |
| `.github/workflows/v7-wave7-selection.yml` | — |
| `.github/workflows/v7-wave8-fixed-policy-gate.yml` | — |
| `.github/workflows/v7-window-mechanics.yml` | — |

</details>
