# Полный runtime provenance: допуск, а не приёмка качества

Задачи #26/#43/#32. `data/runtime_provenance.json`, реальные `data/runtime_evidence/` и принятая `artifacts/model_head.json` **пока отсутствуют**. Producers полного clean runtime ещё нет. Два component repeat из `train.yml`/`train-encoder.yml` не создают этот manifest и не могут разрешать held. Примеры тестов искусственные; переносить их положительные флаги в настоящую поставку запрещено.

## Почему прежней проверки недостаточно

Старая проверка требовала верные train/val SHA, заявление `protected_data_used_for_selection=false`, любой непустой `runtime_files_sha256` и строку с префиксом Actions URL. Это позволяло пропустить все остальные learned зависимости, сослаться на чужой/красный run или вообще не приложить доказательство. Отдельный workflow step можно было миновать прямым вызовом `evaluate_protocol.py`. Теперь такие неполные attestations отклоняются, включая старые отчёты lexical/encoder candidates.

## Зафиксированный consumer protocol

`spanver-runtime-provenance-v1`, профиль `spanver-dual-backend-v1` — **схема допуска будущих доказательств**, не заявление, что соответствующая модель уже обучена. Настройка и fitting разрешены только по SHA-pinned approved train/val. Принятый freeze проверяется по `data/freeze_evidence.json`; loader этой публичной metadata не читает train/val/held-тексты.

Обязательны все компоненты:

| Компонент | Текущий исполняемый artifact, который нельзя умолчать |
|---|---|
| `lexical_base` | `spanver/module.py`, включая embedded learned coefficients/пороги |
| `lexical_ranker` | весь `spanver/ranker_weights.json`, включая все используемые gates/mode/local models/config |
| `question_ranker` | `spanver/ranker_weights_v26.zlib`, даже если question-mode не является основной contract baseline |
| `encoder` | весь фактически загружаемый encoder bundle из `models/`, включая config/tokenizer/indexes для HF |
| `model_head` | `artifacts/model_head.json` с exact encoder/feature binding |
| `share_calibration` | текущий `spanver/module.py`, в котором пока остаётся историческая кривая |

Включение `module.py` в inventory **не разрешает hardcoded calibration** и не делает её обученной/верной. Историческая кривая и все старые веса по-прежнему не имеют clean evidence. Замена этого механизма внешним корректно обучаемым артефактом, pretrained initialization/upstream provenance или удаление optional модели требуют отдельного reviewed изменения producer/profile/тестов; нельзя просто дописать флаги в JSON.

В manifest обязательны `schema`, `runtime_profile`, `complete_runtime_provenance=true`, точная data version/approved manifest SHA, ровно approved train/val SHA, явное `protected_data_used_for_selection=false`, `encoder_directory` и `encoder_bundle_sha256`. `runtime_files_sha256` должен **точно** покрывать все поставляемые `spanver/**/*.py,*.json,*.zlib` плюс обязательные head/encoder assets. Умолчание файла, лишний произвольный путь и mismatch bytes блокируют допуск. Symlink files/parents, hardlinked assets, path traversal, duplicate JSON keys и nonfinite JSON отклоняются. Проверяется также head schema и её exact encoder/tokenizer binding без model allocation или deserialization checkpoint.

Каждый `components.<name>` связывает свой точный `runtime_files_sha256`, фиксированный путь `data/runtime_evidence/<name>.json` и `evidence_sha256`. Публичный evidence имеет schema `spanver-runtime-component-evidence-v1` и обязан содержать:

- имя компонента, exact runtime artifact SHA и SHA всего deployed Python runtime code;
- те же approved freeze/data version/train/val SHA;
- `training_split=train`, `selection_split=val`, явное отсутствие protected selection;
- `all_pass`, `deterministic`, `saved_artifact_validation_recomputed`, `retrained_from_scratch` строго `true`, не числовые/строковые заменители;
- исходные Actions run ID, attempt, URL, source SHA и manual/nightly event.

Эти поля не заменяют настоящий producer/verifier: код обучения и origin всех входов должны быть просмотрены, saved outputs независимо повторены и проверены. Полный producer пока не реализован. Для legitimate pretrained encoder понадобится явно рассмотренная upstream lineage, а не ложное `retrained_from_scratch` о загруженных весах.

## Проверка против GitHub, без доверия к строке URL

Обычный CLI checker и quality evaluator **обязательно** проверяют каждый report через `gh api`:

- исходный run в этом репозитории завершён с `success`, event только `workflow_dispatch`/`schedule`;
- source SHA, URL и attempt совпадают с локально SHA-pinned evidence;
- точные bytes публичного `runtime-component-verification.json` присутствуют в Check annotations успешного job этого исходного run;
- parts, размер, SHA и source identity подтверждены; missing/ambiguous/corrupt/stale/republished evidence отклоняется.

Одного зелёного run с похожим названием или чужим отчётом недостаточно. Нет API доступа, отчёта или права чтения Checks/Actions — нет допуска; offline/static-only fallback в acceptance отсутствует. Checker читает только allowlisted public metadata и runtime assets; не скачивает datasets/weights/artifact redirects. GitHub доступ нужен **только CI/provenance tooling**, не локальному inference runtime. Внутренняя Python-функция `check(...)` проверяет только static attestation и явно так маркирует результат; CLI и evaluator всегда добавляют проверку CI.

GitHub удостоверяет происхождение bytes из CI, но не честность произвольного training-кода. Это не криптографическое доказательство отсутствия скрытого warm start/утечки, не аудит native IO, не OS sandbox и не product quality acceptance. Отдельные обязательные producer review, origin review и M1–M20 gates не отменяются. Файлы должны оставаться неизменяемыми между проверкой и использованием; concurrent replacement не считается решённым.

## Held: защита до первого чтения

`metrics.yml/held-acceptance` в quality-mode сначала проверяет полный provenance по **committed public** freeze, и только затем может выполнить журналируемый rebuild held. После rebuild допуск проверяется повторно. `evaluate_protocol.py` повторяет тот же gate внутри CLI до вызова `log_access`, даже при прямом manual запуске.

Quality evaluator принимает только approved `held351_v4.jsonl`, split `held`, baseline document+answer без question. До hashing/parse данных записывается durable intent с ожидаемым SHA. Несовпадение SHA даёт `failed` journal, без выдачи reader permission и без predictions. Successful authorization связывает точные expected/actual bytes. Это отдельный необязательный для structural QC механизм `protected-access-v2`; старые структурные журналы остаются валидными без expected pin. Train/val development не требует quality authorization и не читает held.

Structural `data-freeze` остаётся отдельной manual операцией без inference, с собственным pre-read журналом. Эта операция нужна для QC, но сама не обучает модель, не даёт clean-runtime provenance и не закрывает M19.

## Retired entry points

`tools/train_module.py` и `tools/run_model_eval.py` больше не исполняют исторический combined raw-gold/extra/test/cache/calibration путь. Они возвращают явную ошибку **до любых dataset/weight/cache/output IO и ML imports**, даже если переданы старые параметры. Исторический исходный код доступен в Git history; его нельзя использовать как альтернативу approved pipeline. Поддерживаемые **component** команды — `train_ranker.py --registry out/data` и `train_local_model.py --registry out/data`. Полноценного replacement trainer/head producer пока нет; отказ не объявляется исправлением M17.

Synthetic regressions проверяют отсутствие omitted assets/components, stale SHA/attempts, подмены CI reports, alias reads, обхода CLI/workflow, ошибочный held SHA и retirement без IO. Они не обращаются к реальным корпусам и не доказывают качество/чистоту настоящих ещё не обученных моделей.
