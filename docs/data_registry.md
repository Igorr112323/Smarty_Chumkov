# Активные данные: data-v4.1.0

## Статус и честность

Архивные `artifacts/*v1*`, `*v2*`, `*v3*`, `ru_clause_gen_v19` и отчёты прежних экспериментов сохраняются для аудита. Они **не являются разрешёнными непосредственными training inputs**. Исправление данных не делает старые веса чистыми: до переобучения `check_model_provenance.py` блокирует held quality acceptance.

Нормализация и QC доказывают координатную корректность и изоляцию splits, **не ручную семантическую верификацию синтетики**. В manifest стоит `semantic_labels_manually_verified=false`. Это не основание заявлять M1/M7 или качество модели.

## Правило разметки C1U

Правило фиксируется до обучения и одинаково применяется к train, val и held:

1. Уже гармонизированные C1-координаты сохраняются; текст span становится **точным** `answer[start:end+1]`.
2. Неверные типы координат, OOB и неизвестные типы вызывают ошибку. Никакого clipping, исчезновения неудобных gold или автоматического угадывания inclusive/exclusive.
3. Пересекающиеся и вложенные C1-интервалы заменяются их связным объединением; соседние, но не пересекающиеся интервалы не склеиваются.
4. Исходные тексты, интервалы и типы сохраняются в `source_spans`. Для объединения с разными типами используется `unsupported_addition`, исходные типы остаются в provenance.
5. `clean` не подменяется молча: входная согласованность проверяется до ремонта.

Синтетика RusHallu пересоздаётся исправленным генератором с inclusive-end и явным типом. Whole/clause-ветки используют только чистые исходные ответы, чтобы не сделать старые размеченные ошибки отрицательными токенами. Short-ветка заменяет ответ целиком. Неподтверждённость вставки проверяется программной эвристикой, не называется ручной разметкой.

C1U меняет annotation version. Поэтому старые baseline-метрики нельзя подписывать как метрики v4; следующий baseline считается на новом freeze тем же protocol evaluator, без подбора по held. Membership текущего held сохраняется, удаления сложных примеров нет.

## Повторные положительные аннотации: P1

Структурный CI обнаружил разные положительные аннотации одного и того же точного `(document_text, model_output)` у разных исходных наблюдений mFAVA. До обучения/предсказаний фиксируется общее для **всех splits** правило P1: если все наблюдения положительны, их размеченные интервалы объединяются как дополнительная положительная разметка одного входа. Сохраняются все исходные ID, веса наблюдений и `original_observation_spans`; никаких удалений held-примеров.

Чистое наблюдение против положительного **не** разрешается автоматически и остаётся блокирующим QC-конфликтом. P1 не называется ручной семантической adjudication и не доказывает истинность исходной разметки. Это новая версия annotation registry; старые baseline-числа к ней не переносятся. В manifest раскрывается число затронутых наблюдений; правило не зависит от предсказаний и не имеет настраиваемого порога.

## Изоляция документов

Учитываются raw SHA-256, SHA-256 нормализованного Unicode/пробелов/регистра, doc IDs и отдельные документы внутри `##`-блоков. Перед записью train исключаются:

- документы и pair IDs из **всех исторических held**, а не только последнего;
- документы и pair IDs validation;
- повторные train pair IDs и document+answer signatures;
- защищённые donor-документы, если их provenance известен.

Исключённые ID и причины записываются в `quarantine.json`; сами held-тексты туда не копируются. Исторический held v1 уже участвовал в обучении старых моделей: его нельзя снова объявить независимым. Для новых моделей registry запрещает повторное использование, а provenance gate требует переобучения.

## Первичная заморозка — только GitHub manual acceptance

Workflow **acceptance-control** (`evaluate.yml`) вызывает `metrics.yml`, job **held-acceptance**:

```sh
gh workflow run evaluate.yml --ref arena/a09b0669-smarty-chumkov \
  -f mode=data-freeze -f reason='D2/D3: structural data freeze, no predictions or tuning'
```

Access log схемы `protected-access-v2` имеет две связанные по `access_id` записи. `intent` с путями, причиной и CI identity записывается, flush/fsync завершается **до первого открытия данных, включая проход SHA-256**. После вычисления SHA пишется `authorized` с хешами кода и данных. Только после второй успешной записи reader получает разрешение; сбой журнала/хеша блокирует чтение. `authorized` не означает завершённую оценку качества. Это защита от случайного доступа, не файловая security sandbox.

Исправлена обнаруженная ошибка прежнего `log_access`: раньше SHA вычислялся до записи журнала. Старые журналы поэтому **не подтверждают** log-before-hash; новый код не исправляет это задним числом. Порядок и отказ при ошибках проверяются синтетическими regression fixtures, без чтения held репозитория.

Результаты разделены:

- `data-registry-RUN_ID`: только чистые train/val, fingerprints, QC, quarantine и SHA-manifest;
- `protected-held-RUN_ID`: held, не скачивать для разработки;
- `acceptance-evidence-RUN_ID`: публичные счётчики/манифесты и журнал доступа, без текстов held. `access-audit.json` проверяет парность/порядок фаз, CI identity, SHA и покрытие ожидаемых источников, не открывая эти источники; он также доступен через публичный evidence bridge. Проверка журнала сама по себе не доказывает завершение inference.

После успешного структурного run файл `protected_fingerprints.json` переносится в `data/` через текущий PR. Это непрозрачные идентификаторы для исключения утечек, не gold labels и не predictions.

## Повторяемая разработка без held

```sh
python tools/freeze_data.py --fingerprints data/protected_fingerprints.json --out out/data
python tools/evaluate_protocol.py --dataset out/data/train.jsonl --split train --output out/metrics/train.json
python tools/evaluate_protocol.py --dataset out/data/val.jsonl --split val --output out/metrics/val.json --enforce-targets
```

Первый принятый freeze и его source/run identity закреплены в [`data/README.md`](../data/README.md), `data/frozen_manifest.json` и `data/freeze_evidence.json`. Следующие сборки обязаны совпасть с зафиксированными SHA выходов; изменение данных требует новой версии/приёмки, а не тихой перезаписи. `tools/training_registry.py`, `train_ranker.py`, `v11_lab.load_all` и candidate-data builder используют только проверенный registry, без списка захардкоженных held ID. Loader проверяет также SHA самого freeze manifest против успешного CI approval, роли строк и отклоняет symlink-алиасы до хеширования данных.

Development builder вообще не открывает `gold1200*`/held. Он проверяет SHA исходных train-only файлов против freeze fingerprints. Несовпадение требует нового журналируемого структурного acceptance, а не локального чтения held.

### Unit suite: synthetic fixtures и запрет корпусных чтений

Обнаружен отдельный legacy-обход: прежние `test_calibration.py` запускали `make_calibration.py` с default `gold.jsonl`, а v19 tests создавали `RusHalluBlacklist(Dataset)`; ranker test также читал архивную training-строку. Эти тесты уже выполнялись, в том числе локально, без предварительного protected-access journal. Исправление `log_access` само по себе не защищало такие прямые `open`. Коррекция опубликована в [#26](https://github.com/Igorr112323/Smarty_Chumkov/issues/26#issuecomment-7389928614) и [#43](https://github.com/Igorr112323/Smarty_Chumkov/issues/43#issuecomment-7389929193). Старые unit runs **не доказывают** изоляцию всей suite; ретроактивный журнал не создаётся.

Теперь эти unit tests используют только временные искусственные строки/registry и проверяют механику, не качество на старом корпусе. `tests/conftest.py` до collection устанавливает Python audit hook: открытия файлов `Dataset/`, `artifacts/` и корпусных JSONL/Parquet/CSV/TSV в repository `out/`/`tmp/` запрещены, включая симлинки. Для Python subprocess guard наследуется через `sitecustomize` в `PYTHONPATH`; потеря этого пути, `-I`/`-E` и `-S` без явного bootstrap приводят к отказу. Acceptance env flags не обходят unit guard: тесты access journal используют отдельные временные synthetic fixtures.

Это защита от случайной регрессии **в Python-тестовом дереве**, не OS sandbox: native IO/processes, уже открытые descriptors и произвольный вредоносный код находятся вне границы. Она не очищает старые веса/калибровку, не заменяет журнал настоящей acceptance и не закрывает M19. Отдельные semantic/quality/benchmark gates не отключены и их oracle/цели не меняются.

`make_calibration.py` теперь принимает только `--registry` с явным `train` или `val`, а не `--data` с legacy gold. Выход — только **synthetic document-source/response-source sentence mixtures** с фактическими счётчиками и inclusive координатами компонентов; недостаточный pool вызывает ошибку вместо ложных долей. Происхождение `model_output` не доказывает AI-origin, а документ не доказывает human-origin: это прямо записано в metadata, так что такие смеси **не являются ground truth авторства**. Builder не обучает и не устанавливает калибровочную кривую. В продолжении PR50 пользователь явно ограничил contractual M8 лексическим synthetic source-mixture estimator: CI47249260028 выполнил независимые fit/val/LOO, CI47251001661 проверил точный поставленный estimator в обоих backend. Это отдельный явно согласованный scope, не замена labels на human/AI truth; [результат и ограничения](reports/model-session-v2-results.md). Unit monotonicity/range tests сами по себе не объявляются проверкой точности.

### Чистый training candidate — не подмена runtime

```sh
python -m pip install -r requirements-train-lexical.txt
python tools/train_ranker.py --registry out/data --weights out/training/ranker_weights.json --report out/training/training.json
# В GitHub: два независимых fresh fit и проверка их SHA/метрик
gh workflow run train.yml --ref arena/a09b0669-smarty-chumkov \
  -f reason='Fresh lexical baseline on approved train/val; no held access'
```

`--gold`/`--extra` больше не являются входами поддерживаемого trainer. Новые модели и StandardScaler создаются с нуля; val оценивается настоящим stdlib decoder с in-memory candidate, а не случайно загруженными bundled weights. Пороговый grid фиксирован кодом, содержит раскрытый abstain baseline; ограничение использует **token** FPR, цель — span F1 с явно указанными tie-breaks. Обучающие пары не добавляются к val для настройки, доли held не используются.

`training-verification.json` проверяет byte-identical weights двух независимых процессов, train/val/code SHA, CI identity, параметры и неокруглённые confusion matrices. Успех означает воспроизводимый **двухкаскадный lexical candidate**, а не выполнение M16/M17/M19 или полную поставку модели. Файлы `spanver/` trainer не перезаписывает, `data/runtime_provenance.json` он не создаёт. Старые local/v26/encoder/calibration и transformer head требуют отдельной очистки/переобучения до held inference. Исторические trainers остаются только аудитным архивом, не разрешёнными альтернативами registry pipeline.

Для encoder создан отдельный [заранее зафиксированный component protocol](encoder_training.md): `train_local_model.py` больше не принимает legacy `--data`, не загружает pretrained/bundled checkpoint и не использует learned score старого ранкера для выбора примеров. Manual `train-encoder.yml` делает два fresh fit и пересчитывает val diagnostic из каждого сохранённого checkpoint. Это ещё **не** head/calibration/full-runtime provenance: даже успешный отчёт имеет запреты promotion/quality/held. Legacy runtime weights не перезаписываются, M19 остаётся незакрытой до полной проверки цепочки и зелёного PR. [Encoder/head binding](model_artifacts.md) проверяет также tokenizer/config SHA, feature schema/order и конечные numeric vectors до model load, но не заменяет clean training provenance и M9 acceptance.

Полный допуск определён в [runtime provenance protocol](runtime_provenance.md): неполный file list/один clean component/строка Actions URL больше не считаются происхождением всего runtime. Обязательны весь deployed inventory, все learned компоненты, exact head/encoder binding и SHA-подтверждённые отчёты успешных исходных CI runs. Gate выполняется до protected rebuild и внутри quality evaluator до hashing held; expected held SHA связывается с durable intent. `train_module.py` и combined `run_model_eval.py` теперь retired и отказывают **до IO**. Полного producer/evidence всё ещё нет; текущие legacy weights/calibration не продвигаются, M19/M17 не закрываются.

Повторы внутри фиксированного val/held не удаляются ради метрик: сохраняются исходные membership и веса наблюдений, а `qc.json` публикует `normalized_input_repeats` и ID повторов. Для совершенно одинакового документа и ответа разметка обязана совпадать после C1U+P1; конфликт — блокирующая ошибка QC. Это не ослабляет запрет пересечений между splits. В train повторные inputs уходят в карантин.

В `manifest.json` — входные и выходные SHA, точная версия правила, QC SHA, quarantine counts и исходный код builder. Timestamp/run URL живут в отдельном access log, не портят детерминированность JSONL.

Legacy builders v2/v3 оставлены для аудита с manual-only guard. В v2 held membership не передвигается ради размера train; конфликтующие train rows заменяются из резерва по фиксированному порядку. В v3 фильтруется не только `mfava_train`, но и встроенная training-копия в combined dataset.
