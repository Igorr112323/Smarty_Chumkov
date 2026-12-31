# Памятка R40

Ведомости control и две независимые проверки check завершены на диске F. Техническая сверка с F41 приведена в TECHNICAL.md. Условия зафиксированы до запуска в plan.md. Все пути ниже относятся к F:\Smarty_Chumkov_work\work\w64\runtime\release40. Старые R32 и R37 сохранены в своих каталогах. Будущие оптимизации требуют отдельной регистрации.

## Контрольные суммы SHA-256

| Файл | SHA-256 |
| --- | --- |
| plan.md | 9f5ee7347b274fd7eebf28d914c6e25a4227d109f66a8d4875b1b83ff4f4534d |
| release40.py | aceb62a2bd6efb4f9fe07d72593c42279f2dea292f0332c654e8ee95b8554269 |
| bind40.py | a274539cd3a04b8340aa34e220eef325e230d7cf55de5b59dfefe2052a595a63 |
| container40.py | f9cce3216170d60e7805106e82feb0471c8bdb52092316144287648f96431691 |
| native40.py | 39f8565f5a34a3b437385eaae428714192909cc4d41766c43fb814c46fff01f5 |
| control-a/summary.json | 1d4cc50ab03da9f3ce1cdf93dc18c99cd53828fc860bb72ab390e33c1f51c2fe |
| trusted-checks.txt | 1a6535cf967c0232e203ac1f621ba17686462fbbcf00f2d06994a2aa3fccd136 |

Каждая ведомость release-input.2 поколения R40 описывает один архив и его происхождение. Перед созданием любого нового пакета программа сверяет точное содержание исходников, версий, параметров, веса, технологическую цепочку и окружение с соответствующей закреплённой суммой. При расхождении требуется установить причину и сохранить старую ведомость. Значение pin берут из независимо сохранённой записи.

| Метод | Доверенный SHA-256 control-a/inputs/метод.json | Ожидаемый SHA-256 распакованного численного конверта с будущим именем |
| --- | --- | --- |
| XGJ-799 | 49690ea5931d33165c300b7d61e62c50b9ad9ab8f170776e201222be15b5e12a | 66a4fe78c2f6fb60c84a70975e99913d294c6998125c206dc6c9030810d149a9 |
| XGI-4215 | e43a568621b860975e0629d2694d93bcddf8edc3cb3884b35644d101b8238be9 | 71554fa46be25b7c5c17038da972f9c0c848d3fe281b995bbc5bb58ea8fc3edc |

Суммы конвертов вычислены по исходной математической проекции. Фактическая упаковка ZIP и EXE в этом контроле отсутствует. Синтаксис показан на XGJ-799. Для второго метода меняются значения method и pin из таблицы.

## Проверка в PowerShell

```powershell
$ErrorActionPreference = 'Stop'
$work = 'F:\Smarty_Chumkov_work\work\w64\runtime\release40'
Set-Location -LiteralPath $work
$py = 'F:\Smarty_Chumkov_work\resources\build310\tools\python.exe'
$env:TEMP = Join-Path $work 'scratch'
$env:TMP = $env:TEMP
$env:TMPDIR = $env:TEMP
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONHASHSEED = '0'
$env:OMP_NUM_THREADS = '1'
$env:OPENBLAS_NUM_THREADS = '1'
$env:MKL_NUM_THREADS = '1'
$method = 'XGJ-799'
$pin = '49690ea5931d33165c300b7d61e62c50b9ad9ab8f170776e201222be15b5e12a'
$source = Join-Path $work "control-a\inputs\$method.json"
& $py -I -S -B -X utf8 .\release40.py check --method $method --input $source --sha256 $pin
if ($LASTEXITCODE) { throw 'Вход изменён' }
```

Для повторного полного контроля в отдельном новом каталоге применима команда ниже. Она проверяет оба существующих TECH, кэши, таблицы, исходную привязку F29 и точный переход на F41, все потоки Windows Shell и неизменённый архив прежнего T3 без его запуска. Она не создаёт нового дистрибутива.

```powershell
& $py -I -S -B -X utf8 .\release40.py control --out .\control-repeat
if ($LASTEXITCODE) { throw 'Технический контроль не пройден' }
```

## Отложенные фазы

Эти команды документируют предусмотренную процедуру. Они не выполнялись. Для каждой фазы нужна отдельная команда координатора после фиксации метода. Не помещать их заодно с проверкой входа в общий запуск.

1. После выбора кандидата и допуска сборки ZIP используются соответствующие method, source и pin из таблицы. Путь zipRoot должен быть новым.

```powershell
$zipRoot = Join-Path $work "$method-zip-01"
& $py -I -S -B -X utf8 .\release40.py zip --method $method --input $source --sha256 $pin --out $zipRoot
if ($LASTEXITCODE) { throw 'ZIP не принят' }
```

Ожидаются две битово равные копии build-1 и build-2 со spanver-0.4.1.zip, receipt.json, inventory.json и app, а также проверенные потоки Windows Shell. В summary.json фиксируются метод, входной SHA, две квитанции, размер и SHA-256 итогового ZIP. Максимум 600000 байт. По сравнению с соответствующим TECH могут отличаться только README.txt, SHA256SUMS.txt, spanver/product.py, его две проверяемые PEP 552 копии и spanver/model64.json.z. В исходнике допускается исключительно замена трёх литералов NAME, NUMERIC_SHA, MODEL_SHA, в распакованном JSON меняется только название. Код plugin64.py, runtime64.z, веса, калибровка, граф и web.py обязаны совпасть. Клиентская проверка должна обработать парную таблицу paired33 и обновлённый AST F41.

2. После независимой проверки обеих копий ZIP и отдельного допуска берётся закреплённая сумма ZIP, переданная отдельно. Команда требует внешнюю переменную approvedZipSha со значением из доверенного журнала.

```powershell
if ($approvedZipSha -cnotmatch '^[a-f0-9]{64}$') { throw 'Не указан доверенный SHA-256 ZIP' }
$exeRoot = Join-Path $work "$method-exe-01"
& $py -I -S -B -X utf8 .\release40.py exe --method $method --input $source --sha256 $pin --zip-dir $zipRoot --zip-sha256 $approvedZipSha --out $exeRoot
if ($LASTEXITCODE) { throw 'EXE не принят' }
```

Эта фаза обязана повторно сверить обе копии ZIP и их распаковку и затем построить два совпадающих Windows EXE с PyInstaller 6.11.1. Ожидаемый итог в native/spanver-0.4.1.exe. Действует предел 9000000 байт. Состав CArchive и PYZ сравнивается с контролируемыми исходниками, в том числе product, plugin64, F41, служебная точка входа и численные ресурсы. Статическая проверка не запускает программу. Далее потребуются независимое подтверждение CLI/API и браузера, скорости, допустимой выборки и договорных порогов.

## Повторение только технической синтетики

Все указанные каталоги для результатов должны отсутствовать до начала соответствующего повтора. Выполнение последовательно на одном ядре. Команды читают исходные технические ZIP на том же диске и не используют контрольные документы.

```powershell
Set-Location -LiteralPath (Join-Path $work '..\light41')
& $py -I -B -S -X utf8 .\test41.py repeat41 probe41 L41
if ($LASTEXITCODE) { throw 'Сверка L41 не прошла' }
& $py -I -B -S -X utf8 .\edge41.py repeatEdges41 probe41
if ($LASTEXITCODE) { throw 'Контроль границ L41 не прошёл' }
& $py -I -B -S -X utf8 .\test41b.py repeat42 probe42b L42
if ($LASTEXITCODE) { throw 'Сверка L42 не прошла' }
& $py -I -B -S -X utf8 .\edge42.py repeatEdges42 probe42
if ($LASTEXITCODE) { throw 'Контроль границ L42 не прошёл' }
Set-Location -LiteralPath $work
```
