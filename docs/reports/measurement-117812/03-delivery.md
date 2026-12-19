# 03 · Исправления и проверка поставки

[Коммит f4c12026](https://github.com/Igorr112323/Smarty_Chumkov/commit/f4c1202650e4e2915319d3ada280207c90bc9079). Измерения Windows 11 x64, локальный Python 3.12.14, CPU, в окружении OMP/MKL/OpenBLAS заданы два потока. Штатный загрузчик модели переопределяет Torch до четырёх (spanver/model_features.py:67). Параллельно выполнялись другие задачи. Результаты относятся только к этой машине и этой нагрузке.

- В `spanver/measurement.py` и CLI введён протокол v2 с максимальным паросочетанием, корректным пересечением токена, проверкой текста и границ и null при неопределённых дробях. Для сравнения оставлен `evaluate --protocol legacy`. Остальные исторические скрипты не мигрировали автоматически. Регрессия — эталоны [0,4], [5,9], прогнозы [0,9], [0,4] дают две пары вместо одной. Повторный запуск v2 через CLI на 150 val совпал с [baseline](baseline.json) по всем полям CLI.
- В `spanver/module.py`, `model_score.py`, `api.py`, `cli.py` проверяются тип строк, UTF-8, граница 2 000 000 включительно для каждого входа, корректная форма JSON, длина тела. По умолчанию 127.0.0.1:8765. Введён ограниченный кэш нормализации и основ слов внутри одного вызова с очисткой при исключении. Публичных учётных записей и токенов API нет.
- В `tools/protocol_common.py`, `.gitattributes` и сборке закреплены окончания строк. Восстановление канонических train/val прошло all_pass, 167 записей в карантине. Устаревшие исходники не перезаписаны. Неоднозначные границы исторической разметки требуют аннотатора. Прогнозы на защищённых примерах не запускались.
- В `tests/isolation/unit_data_guard.py` разобран формат аргументов Windows, проверки дочернего Python сохранены. В первом расширенном запуске 95 тестов прошли, три упали, один пропущен. Восстановлены недостающие метаданные data/freeze_evidence.json из Git. Два теста символьных ссылок в `tests/test_unit_data_guard.py` теперь явно пропускаются только при WinError 1314. В этом наборе 96 прошли, три пропущены из-за отсутствия привилегии создания ссылок. Проверки успешного обновления, отката, испорченной копии и несостоявшегося запуска входят в набор. Полная матрица CI этим не заменяется.

```
python -m pytest -q -rs --tb=short -p no:cacheprovider tests/test_measurement_delivery.py tests/test_api.py tests/test_cli.py tests/test_p36_engineering.py tests/test_model_token_semantics.py tests/test_semantic_acceptance.py tests/test_unit_data_guard.py tests/test_package.py tests/test_contract_share.py tests/test_span_confidence.py tests/test_model_evaluation_guard.py
python tools/build_package.py --out artifacts --update-pin
python -m tools.measure_delivery lexical
python -m tools.measure_delivery model
```

После разделения версий соберите продукт через `python -m tools.prepare_delivery --out out/release117812` из корня. Приведённые выше команды относятся к каталогу собранной новой версии. Итоговый расширенный запуск и ограничения CI приведены в [сводке](05-final.md).

## Комплектация

ZIP 370168 байт из `tools/build_package.py`, 600000 байт максимум. EXE в первых двух конфигурациях 12 302 326 и 9 808 389 байт. В автономной лексической версии убраны внешние ML-библиотеки и расширения OpenSSL, SHA-256 остаётся в стандартной библиотеке. Для локального HTTP TLS не требуется. Первое сравнение сборок без фиксации окружения не совпало. Две чистые сборки PyInstaller 6.22.3 с фиксированным окружением дают одинаковые 7176961 байт и SHA. Успешен запуск `--version` и `verify` из другой папки без PYTHONPATH и Python в PATH. См. [проверку EXE](exe.json). Официальный CI использует другую версию Python. Локальный EXE отдельно приложен к результату, релиз не публиковался.

```powershell
$env:SOURCE_DATE_EPOCH="1700000000"
$env:PYTHONHASHSEED="0"
python -m PyInstaller --clean --noconfirm --onefile --console --noupx --name spanver --paths . --collect-data spanver --exclude-module _ssl --exclude-module _hashlib --exclude-module tokenizers --exclude-module safetensors --exclude-module torch --exclude-module transformers --exclude-module numpy --exclude-module sklearn --exclude-module scipy --exclude-module pyarrow --exclude-module IPython --exclude-module pytest --exclude-module matplotlib --exclude-module pandas --specpath out/exe-spec --workpath out/exe-build --distpath out/exe tools/exe_entry.py
```

```
2d2c626baea020867e5ff8ea77a74c9e341de3fe5613c13f428c89610707011b  spanver.exe
7800fd25c278c78cc55f793667d09693ac681c90f61438916ccd48a99c80a1b9  spanver-0.2.0.zip
```

## Скорость

[Лексический режим](delivery-lexical.json), [до кэша](before-cache.json), [модель](delivery-model.json). Данные из повторяющихся русских предложений. Первый вызов каждого размера и худший из двух повторов в секундах. Загрузка модели входит только в первый вызов первой строки, время импорта и запуск процесса отдельно от вызова. Время не гарантировано на произвольном тексте.

Режим | Документ | Ответ | Первый | Повтор, макс. | Лимит | По повторам
---|---:|---:|---:|---:|---:|---
lexical | 1000 | 1000 | 0.153948 | 0.049067 | 0.03 | нет
lexical | 50000 | 1000 | 0.204381 | 0.211716 | 1 | да
lexical | 50000 | 50000 | 0.287883 | 0.395831 | 1 | да
lexical | 2000000 | 1000 | 6.516691 | 6.557181 | 60 | да
lexical | 2000000 | 2000000 | 12.806055 | 14.406031 | 60 | да
model | 1000 | 1000 | 46.322625 | 0.164067 | 0.03 | нет
model | 50000 | 1000 | 0.367617 | 0.423966 | 1 | да
model | 50000 | 50000 | 1.10603 | 1.559582 | 1 | нет
model | 2000000 | 1000 | 10.877352 | 11.248091 | 60 | да
model | 2000000 | 2000000 | 37.127433 | 38.984837 | 60 | да

У локального ruBERT-tiny2 SHA-256 самого pytorch_model.bin 137fa2b1d944dae19c74456dfe8fac2f780d9acf34e037f5d1e37acba1157768. На тексте из 3000 знаков 360 из 360 токенов получили по пять конечных чисел с допустимыми границами. Это относится к модели с отдельными весами, в EXE их нет.

На 20 комбинациях из четырёх предложений с шагом 0,25 MAE = 0 при замене копий новыми предложениями. На перефразировании без копирования оценка 1. Этот контрпример показывает ограничение показателя. Тест на происхождение реальных авторских и машинных текстов так не пройден. Уверенность по найденному фрагменту и риск различаются по смыслу, искусственно приравнивать их нельзя.
