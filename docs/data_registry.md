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

Access log записывается **до** чтения защищённых наборов. Результаты разделены:

- `data-registry-RUN_ID`: только чистые train/val, fingerprints, QC, quarantine и SHA-manifest;
- `protected-held-RUN_ID`: held, не скачивать для разработки;
- `acceptance-evidence-RUN_ID`: публичные счётчики/манифесты и журнал доступа, без текстов held.

После успешного структурного run файл `protected_fingerprints.json` переносится в `data/` через текущий PR. Это непрозрачные идентификаторы для исключения утечек, не gold labels и не predictions.

## Повторяемая разработка без held

```sh
python tools/freeze_data.py --fingerprints data/protected_fingerprints.json --out out/data
python tools/evaluate_protocol.py --dataset out/data/train.jsonl --split train --output out/metrics/train.json
python tools/evaluate_protocol.py --dataset out/data/val.jsonl --split val --output out/metrics/val.json --enforce-targets
```

Первый принятый freeze и его source/run identity закреплены в [`data/README.md`](../data/README.md), `data/frozen_manifest.json` и `data/freeze_evidence.json`. Следующие сборки обязаны совпасть с зафиксированными SHA выходов; изменение данных требует новой версии/приёмки, а не тихой перезаписи. `tools/training_registry.py`, `v11_lab.load_all` и candidate-data builder используют только проверенный registry, без списка захардкоженных held ID.

Development builder вообще не открывает `gold1200*`/held. Он проверяет SHA исходных train-only файлов против freeze fingerprints. Несовпадение требует нового журналируемого структурного acceptance, а не локального чтения held.

Повторы внутри фиксированного val/held не удаляются ради метрик: сохраняются исходные membership и веса наблюдений, а `qc.json` публикует `normalized_input_repeats` и ID повторов. Для совершенно одинакового документа и ответа разметка обязана совпадать после C1U+P1; конфликт — блокирующая ошибка QC. Это не ослабляет запрет пересечений между splits. В train повторные inputs уходят в карантин.

В `manifest.json` — входные и выходные SHA, точная версия правила, QC SHA, quarantine counts и исходный код builder. Timestamp/run URL живут в отдельном access log, не портят детерминированность JSONL.

Legacy builders v2/v3 оставлены для аудита с manual-only guard. В v2 held membership не передвигается ради размера train; конфликтующие train rows заменяются из резерва по фиксированному порядку. В v3 фильтруется не только `mfava_train`, но и встроенная training-копия в combined dataset.
