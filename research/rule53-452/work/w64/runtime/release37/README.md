# Памятка R37

Режимы control и check завершены. Полная ведомость сравнений находится в TECHNICAL.md. История и правила записаны в plan.md. Все пути ниже относятся к F:\Smarty_Chumkov_work\work\w64\runtime\release37.

## Что зафиксировано

- release37.py — e23ef2801558fa72a913fcc5684b621426bbb16c043c417b9ef7a49ebfd5d621.
- bind37.py — 91b0feb54136e7fe0084cbe9c600e6a7f5c43fc41831c67a93368f75a51a7016.
- container37.py — cb73a729772ac6a4ddc5084a62f07ecd5dff0d832894d3e77e978283128ee378.
- native37.py — 752e02f2e2a17f2194e8238c419b2c5fe8e51cb4c620c4c57944918b88006552.
- plan.md — 8c141bd4e83c2c699f5be5ba48ba8173349728fe9e4d4e8a001858af7651fdcb.
- control-a/summary.json — 94af5cce6bd5a2be4d00769a2dc13038e048ad4d5a0d86b33e9780d7dc612ba3.

У каждого входа отдельный доверенный хеш. Имя программы, версии и данные должны совпасть с сохранённой квитанцией. Изменение кода, окружения, старых планов или набора исходников может лишить квитанцию действия. Не править JSON вручную и не пересчитывать ожидаемый SHA по недоверенному файлу. При согласованной замене исходников сохранить прежний комплект и зарегистрировать новый.

| Метод | SHA-256 файла control-a/inputs/<метод>.json | Ожидаемый SHA-256 распакованного численного конверта с будущим именем |
| --- | --- | --- |
| XGD-523 | 3c4920e34f8ef113471ef2f909c1781f18db8ffc39e91bc03e9fbc424e10170d | 42dbb81d9ff90747fb5da91a500001168432e8f79b7f67a5c74d24a18160ba32 |
| XZ-2901 | f2717bea3d492f4f4ad07470ceef4142df0d9805f6f177c6f0ac1444ac5b2f7d | 3c78cb0422e7e73b048f386d53aa3438488cd522bbbf4bd4184ac7d2d2abc1bb |
| XGA-159 | 762a0dc098223d12fb9a82b01971491a06be016552dddc6e5d5abc61f40f1ddd | 389402d45b6da31fec324330def490ff275aa8428dde07f0bdc31f564138f621 |
| XGE-15 | 5b2ed47a447d4cfd07fdb2da1cb0892456ae002d1e582a3ae369c9b2937e85db | 1a5ebae07752146057d30998ba69c3df153d2b449066e7f79f9b9c7b49c2c7ec |

Ожидаемая сумма конверта вычислена из исходной математической проекции. Будущий ZIP или EXE этим не подтверждается. Пример XGE-15 ниже демонстрирует синтаксис. Окончательного выбора метода в контроллере нет.

## Проверка в PowerShell

```powershell
$ErrorActionPreference = 'Stop'
$work = 'F:\Smarty_Chumkov_work\work\w64\runtime\release37'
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
$method = 'XGE-15'
$pin = '5b2ed47a447d4cfd07fdb2da1cb0892456ae002d1e582a3ae369c9b2937e85db'
$source = Join-Path $work "control-a\inputs\$method.json"
& $py -I -S -B -X utf8 .\release37.py check --method $method --input $source --sha256 $pin
if ($LASTEXITCODE) { throw 'Вход изменён' }
```

Для повторного полного контроля в отдельном новом каталоге применима команда ниже. Она проверяет четыре существующих TECH, кэши, таблицы, исходную привязку F29, все потоки Windows Shell и неизменённый архив прежнего T3 без его запуска. Она не создаёт нового дистрибутива.

```powershell
& $py -I -S -B -X utf8 .\release37.py control --out .\control-repeat
if ($LASTEXITCODE) { throw 'Технический контроль не пройден' }
```

## Отложенные фазы

Эти команды документируют предусмотренную процедуру. Они не выполнялись. Для каждой фазы нужна отдельная команда координатора после фиксации метода. Не помещать их заодно с проверкой входа в общий запуск.

1. После выбора кандидата и допуска сборки ZIP используются соответствующие method, source и pin из таблицы. Путь zipRoot должен быть новым.

```powershell
$zipRoot = Join-Path $work "$method-zip-01"
& $py -I -S -B -X utf8 .\release37.py zip --method $method --input $source --sha256 $pin --out $zipRoot
if ($LASTEXITCODE) { throw 'ZIP не принят' }
```

Ожидаются две битово равные копии build-1 и build-2 со spanver-0.4.1.zip, receipt.json, inventory.json и app, а также проверенные потоки Windows Shell. В summary.json фиксируются метод, входной SHA, две квитанции, размер и SHA-256 итогового ZIP. Максимум 600000 байт. По сравнению с соответствующим TECH могут отличаться только README.txt, SHA256SUMS.txt, spanver/product.py, его две проверяемые PEP 552 копии и spanver/model64.json.z. В исходнике допускается исключительно замена трёх литералов NAME, NUMERIC_SHA, MODEL_SHA, в распакованном JSON меняется только название. Код plugin64.py, runtime64.z, веса, калибровка, граф и web.py обязаны совпасть. Клиентская проверка должна обработать парную таблицу paired33 и обновлённый AST F29.

2. После независимой проверки обеих копий ZIP и отдельного допуска берётся закреплённая сумма ZIP, переданная отдельно. Команда требует внешнюю переменную approvedZipSha со значением из доверенного журнала.

```powershell
if ($approvedZipSha -cnotmatch '^[a-f0-9]{64}$') { throw 'Не указан доверенный SHA-256 ZIP' }
$exeRoot = Join-Path $work "$method-exe-01"
& $py -I -S -B -X utf8 .\release37.py exe --method $method --input $source --sha256 $pin --zip-dir $zipRoot --zip-sha256 $approvedZipSha --out $exeRoot
if ($LASTEXITCODE) { throw 'EXE не принят' }
```

Эта фаза обязана повторно сверить обе копии ZIP и их распаковку и затем построить два совпадающих Windows EXE с PyInstaller 6.11.1. Ожидаемый итог в native/spanver-0.4.1.exe. Действует предел 9000000 байт. Состав CArchive и PYZ сравнивается с контролируемыми исходниками, в том числе product, plugin64, F29, служебная точка входа и численные ресурсы. Статическая проверка не запускает программу. Далее потребуются независимое подтверждение CLI/API и браузера, скорости, допустимой выборки и договорных порогов.

## Повторение только технической синтетики

Все указанные каталоги для результатов должны отсутствовать до начала соответствующего повтора. Выполнение последовательно на одном ядре. Команды читают исходные технические ZIP на том же диске и не используют контрольные документы.

```powershell
Set-Location -LiteralPath (Join-Path $work '..\light33')
& $py -I -S -B -X utf8 .\test.py repeat probe L33 L34 L35
if ($LASTEXITCODE) { throw 'Сверка L33–L35 не прошла' }
& $py -I -S -B -X utf8 .\edge.py repeatEdges probe
if ($LASTEXITCODE) { throw 'Дополнительные сравнения L33–L35 не прошли' }
Set-Location -LiteralPath (Join-Path $work '..\light36')
& $py -I -S -B -X utf8 .\switchcheck36.py repeatCoding
if ($LASTEXITCODE) { throw 'Сверка XZ не прошла' }
& $py -I -S -B -X utf8 .\gcheck36.py repeatGeometry
if ($LASTEXITCODE) { throw 'Сверка XX не прошла' }
& $py -I -S -B -X utf8 .\test36.py repeat probe36b L36
if ($LASTEXITCODE) { throw 'Сверка L36 не прошла' }
& $py -I -S -B -X utf8 .\edge36.py repeatEdges probe36b
if ($LASTEXITCODE) { throw 'Дополнительные сравнения L36 не прошли' }
Set-Location -LiteralPath $work
```
