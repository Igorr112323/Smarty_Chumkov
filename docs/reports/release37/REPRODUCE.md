# Spanver 0.2.3. Проверка результатов

## 1. Проверить переданные файлы без доступа к данным

Откройте PowerShell в каталоге поставки. Нужен Python 3.10 или выше. Проверки используют стандартную библиотеку. Каталог распаковки должен быть новым.

```powershell
Get-Content -LiteralPath .\SHA256SUMS | ForEach-Object {
    $expected, $name = $_ -split '  ', 2
    $actual = (Get-FileHash -Algorithm SHA256 -LiteralPath $name).Hash
    if ($actual -ne $expected) { throw "Не совпала сумма $name" }
}
Expand-Archive -LiteralPath .\audit.zip -DestinationPath .\audit
Push-Location .\audit
python -B tools\audit37.py --binaries ..
python -B audit_data37.py
Pop-Location
```

Первая программа сверяет цепочку preflight → freeze → opened → result, порядок времени, байты EXE и ZIP, каждую упакованную часть программы, суммы и формулы. Вторая сверяет SHA-256 архива по внутренней описи, проверяет арифметику 384 строк `metrics.csv`, суммы по пяти фолдам, MAE, время и события реестра. В копии репозитория достаточно `python tools/audit37.py` из его корня для проверки сводных результатов. Внешние сборки нужны только с `--binaries`.

Значения в CSV приведены без округления. Порядок полей задан заголовком. `fold=all` — суммарные TP, FP, FN и TN, не среднее F1. Пустые TN и FPR у произвольных границ означают, что их отрицательный класс не определён. Имеются 8 строк контрольной части и валидации поставки, 40 строк сравнения на val и 336 строк пятифолдовых проверок с итогами. Уровень `candidate` относится к заранее заданному множеству интервалов.

## 2. Что именно заморожено

Исходный код программы соответствует [e0bb7e9](https://github.com/Igorr112323/Smarty_Chumkov/commit/e0bb7e9e648437e2488d0162f8a3a91dc5faacd9). В `docs/reports/release37/freeze.json` перечислены SHA-256 модулей, таблиц, весов, конфигураций и файлов поставки. Версия Python 3.10.11, Windows x64. В compact нет отдельного экспериментального `evidence34.zlib`. Параметры компактной модели содержатся в `spanver/evidence34.py` и файлах JSON пакета, в том числе `ranker_weights.json`, `share_calibration.json` и конфигурациях декодера. Для сопоставимых размеров ответа и документа крупная ветвь использует порог 0,26 и adaptive. На других входах применяются правила из `select`, ранжирование D1, выравнивание или потоковый алгоритм. Значения порогов исследовательского кандидата из `calibration.json` в выпуск не переносились.

| Событие | SHA-256 |
| --- | --- |
| Манифест заморозки | `039120ca82a2d165a9be2544d923040eaea184c3816fe54e0ae0dd3e7df3ec3f` |
| Отметка единственного запуска | `058b9def195449b2b4e518f292192af2e39dea4596d7cf96c5f2e82688a39c0e` |
| Итоговый результат | `d970dc2897ce84fff450ffa90156e06918c95a258df58fb2303b51a0d2724456` |

Замер завершён. Повторный запуск по исходным текстам не входит в процедуру воспроизведения. В архиве лежит текст исполненного скрипта `record/contract37.py.txt` для проверки логики. В нём видны проверка контрольных сумм, однократная запись журнала с fsync, один запрос закреплённого объекта и счётчик 351 вызова. Рецепт восстановления закрытой разметки C1U+P1 не менялся. Локальный журнал не доказывает независимую внешнюю приёмку. Времена хранятся в UTC.

Сводные значения пересчитываются по `result.json`. Для «ответов» берётся `pair_existence`, для фрагментов `span_level`, для токенов `token_level`, для ограниченного набора `fragment_candidate_level`. Исторические дубли `pair_level` и `legacy_pair_level` требуют правильной локализации для TP и не соответствуют задаче определения наличия проблемы. При сравнении форматов см. раздел 1 отчёта.

## 3. Собрать компактные файлы

Работайте в отдельном каталоге с исходниками выпуска. Для получения только нужных путей можно использовать узкую копию Git.

```powershell
git clone --filter=blob:none --no-checkout https://github.com/Igorr112323/Smarty_Chumkov.git source023
Set-Location source023
git config core.autocrlf false
git sparse-checkout init --no-cone
git sparse-checkout set --no-cone '/spanver/' '/tools/' '/.gitattributes' '/package.sha256' '/docs/protocol.md' '/docs/reports/release37/' '/data/frozen_manifest.json' '/data/protected_fingerprints.json'
git checkout --detach e0bb7e9e648437e2488d0162f8a3a91dc5faacd9
```

В среде сборки Windows x64 используйте CPython 3.10.11, PyInstaller 6.11.1, pyinstaller-hooks-contrib 2025.1. При необходимости заранее подготовьте библиотечные файлы в разрешённом окружении разработки. Собранное приложение работает локально.

```powershell
$env:PYTHONUTF8='1'
$env:PYTHONHASHSEED='0'
$env:SOURCE_DATE_EPOCH='1767225600'
$env:PYTHONPATH=(Get-Location).Path
python tools/build_package.py --out out/portable37
python tools/verify_package.py --directory out/portable37
foreach ($dest in @('out/first37','out/final37')) {
    python -m PyInstaller --clean --noconfirm --onefile --console --noupx --name spanver --paths . --collect-data spanver --exclude-module torch --exclude-module transformers --exclude-module numpy --exclude-module sklearn --exclude-module pyarrow --exclude-module onnxruntime --exclude-module tokenizers --exclude-module scipy --specpath out/exe-spec --workpath out/exe-build --distpath $dest tools/exe_entry.py
    if ($LASTEXITCODE) { throw 'Ошибка сборки' }
}
python tools/exe_smoke.py --exe out/final37/spanver.exe --compare out/first37/spanver.exe --output out/final37/exe.json
python tools/package_smoke.py --zip out/portable37/spanver-0.2.3.zip --output out/portable37/smoke.json
python tools/cli36.py out/portable37/spanver-0.2.3.zip
python -m tools.check34 out/final37/spanver.exe
```

Последняя команда проверяет CLI, API, веб, отрицательные сценарии и размеры на созданных тестовых примерах. Запускайте при свободном порте 8765. Измерения в миллисекундах меняются при другой нагрузке и на другом оборудовании. Сопоставляйте версии интерпретатора и зависимостей. Для сравнения с версией 0.2.2 использованы две прежние поставки и `tools/rollback35.py`. Проверка на временной Windows, обе трассировки, SHA и возврат версии описаны в [задании 50541164579](https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/50541164579). В `registry.json` сохранены результаты ETW и проверок второй машины.

## 4. Повторить разработку отдельно от итогового протокола

В архиве есть две разные группы материалов. `docs/reports/release37` содержит неизменные протоколы. `development` содержит только необходимые для повтора промежуточные численные материалы разработки. В нём нет закрытой разметки. Архивные прогнозы не являются частью модели для новых документов.

Для нового повтора нужен отдельный рабочий каталог только с открытыми данными. Не направляйте новые эксперименты в каталоги сохранённых протоколов. В узкой копии исходников из раздела 3 добавьте только три исходника разработки. Каталог результатов должен быть свободным, поэтому создайте вторую рабочую папку с копиями `spanver`, `tools` и `data`.

```powershell
git sparse-checkout add --no-cone '/artifacts/gold_v3.jsonl' '/artifacts/mfava_train_v3.jsonl' '/artifacts/ru_clause_gen_v19.jsonl'
$dev = New-Item -ItemType Directory -Path ..\dev023
foreach ($d in @('spanver','tools','data','artifacts')) { Copy-Item -LiteralPath $d -Destination $dev.FullName -Recurse }
New-Item -ItemType Directory -Path ..\dev023\docs | Out-Null
Copy-Item -LiteralPath .\docs\protocol.md -Destination ..\dev023\docs\protocol.md
Set-Location $dev.FullName
$env:PYTHONPATH=(Get-Location).Path
$env:OMP_NUM_THREADS='2'
$env:OPENBLAS_NUM_THREADS='1'
Copy-Item -LiteralPath ..\audit\probes\build_dev37.py -Destination .
python -m build_dev37
```

Команды предполагают, что каталоги audit, source023 и dev023 находятся рядом. В исходном коде подготовки данных для контрольных сумм нужен файл docs/protocol.md. На Windows стандартная запись служебного JSON добавляет CR перед LF, из-за чего штатный контроль SHA-256 отклоняет файл отпечатков. Сценарий build_dev37.py оставляет формат LF, использованный при создании реестра. Проверки SHA-256 и правила отбора записей сохранены. В Linux допустим и обычный запуск python -m tools.freeze_data --out out/data --fingerprints data/protected_fingerprints.json.

Используйте CPython 3.12.14, NumPy 2.3.5, scikit-learn 1.6.1, SciPy 1.15.3, joblib 1.5.2 и threadpoolctl 3.6.0. Перед расчётами сверьте SHA-256 файлов `out/data/train.jsonl` и `val.jsonl` с `freeze.json`. В train 2 584 записи, в val 150. Функция `tools.replay34.development` выбирает из train 551 запись без синтетического расширения, проверяет документную изоляцию и получает пять фолдов.

В независимую папку `dev023` скопируйте содержимое `audit/development` с сохранением относительных путей. В `docs/reports/release37` должны быть только `plan.md` и служебные файлы для нового запуска. Не копируйте туда готовый `series.json`. Сохранённый `out/series37/opinion.json` позволяет воспроизвести поиск и архивную оценку без повторного обучения. Для полного переобучения сначала выполните `python -m tools.fit37` в этой рабочей копии. При другой реализации математических библиотек возможны отличия в последнем разряде. Сравните SHA полученных файлов с журналом.

```powershell
python -m tools.calibrate37
python -m tools.archive37 freeze
foreach ($i in 0..5) {
    python -m tools.archive37 $i
    if ($LASTEXITCODE) { throw 'Проверьте очередность этапов и входные SHA' }
}
```

Здесь `freeze` относится только к координатам и признакам разработки. Три сохранённых архива серии 36 нужны для воспроизведения её базовой точки. Исходные модели всех исторических прогнозов из этих архивов восстановить нельзя. По 551 паре выполняется воспроизведение сохранённых траекторий. Новая исследовательская модель обучается независимо. Для итоговой поставки повторяемость обеспечивается включёнными в ZIP весами.

В отдельной папке воспроизведены данные разработки, поиск на val и все шаги архивной серии с сохранёнными численными прогнозами. Побайтно совпали calibration.json, portable-oof.json, series.json, lock.json и обе таблицы чистых ответов. Первые попытки повтора показали отсутствие документа протокола в узкой копии и несовпадение переносов строк в служебном JSON Windows. В инструкции уточнены состав файлов и формат LF. Одно диагностическое поле консольной сводки archive37.py выводит 0 из-за неверного уровня вложенности. Для FP на чистых ответах используются series.json → errors → causes → FP_clean и независимый пересчёт строк CSV. Они дают 107 и 112. Веса и скрипт с закреплённым хешем сохранены.

## 5. Измерения EXE и модельный режим

В каталоге `dev023` создайте `out/series37`, если он ещё отсутствует. Скопируйте папку `audit/probes` рядом с `tools`, оставьте `PYTHONPATH` равным пути к `dev023`. Из второго окна PowerShell запустите EXE с аргументами `serve --port 18766`. В первом выполните `python probes/extra37.py`. В `out/series37` будут сырые ряды времени и результаты проверочных смесей. Для сравнения версий `probes/parity37.py` запускается с аргументом `before` на 0.2.2 и `after` на 0.2.3 в каталоге с общим `out/series37`. Разработка использует только train и val. В отчёте сравниваются медианы после одного прогрева и отдельно первые запросы.

Для автономного режима внимания распакуйте `rubert-tiny2.zip`, `runtime-win64-cp312.zip` и ZIP продукта в один новый каталог. Из него на CPython 3.12 x64 используйте `python -I -S -B launch34.py serve --open`. Каналы и численные значения проверочного примера записаны в `tech/model.json`. Сценарий `probes/probe37.py` сохранён в исходном виде с относительными путями разработчика. Замените расположение архивов и каталога проверки в своей копии или воспроизведите указанную в скрипте структуру. Для модельного режима отключены исходящие соединения Python. Контрольная часть проверялась только в компактном режиме.
