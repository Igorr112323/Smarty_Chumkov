# R45. Локальная проверка двух технических пакетов SpanVer 0.4.1

Выполнены статическая команда control и две независимые команды check. Доказательства переноса, границ, синтетики и ограничения проверок приведены в TECHNICAL.md. Действующий вариант контроллера — release45b.py. Исходный control-a остановился до записи ведомостей из-за порядка ключей независимо реконструируемого JSON. В repair45.md описана коррекция, контрольные файлы сохранены отдельно. Текущие материалы расположены в F:\Smarty_Chumkov_work\work\w64\runtime\release45.

Производственные ZIP и EXE ожидают отдельного согласования. Успех этих команд не подтверждает скорость, качество или готовность продукта. Инженерные пакеты находятся в соседних папках light47 и light46. Описание воспроизведения технических сборок в HANDOFF.md каждого каталога.

## Зафиксированные входы

Ведомости control-b/inputs имеют схему release-input.2 и поколение R45. В control-b/summary.json указаны пути к инвентаризации, суммы, проверки отклонения подмен и состояние производства. В каждой ведомости engineering.template29, template41, template43 относятся соответственно к L38, L41 и L43 XGJ-799, а engineering.zip — к выбранной технической упаковке с дополнительной моделью. Метод и SHA-256 для повторного контроля берутся из отдельной сохранённой записи. Для каждого метода поле configuration.model_json относится к неизменному конверту с будущим именем без TECH-. Это сумма численного JSON с завершающим LF.

| Метод | SHA-256 входной ведомости | Ожидаемый SHA-256 распакованного конверта |
| --- | --- | --- |
| XGP-196 | e7cacc11d89a3336b43f2c8c8cb3ba059b5aaee56969daac6d68ed267d70d530 | 723e3ec250312f0d180a11799cb4e874e665b61089b93cd97472ae7bc867be90 |
| XGO-5 | 3db89f9df09104756988f2b03b08ab92b71015e47777eb60ed6a14b8be0f5c82 | 6fed9e129e2fa8a4b1e6798e1f613ffa4581b544fa3d61e5ad75630e83e0edcd |

## Программы и квитанции

| Файл | SHA-256 |
| --- | --- |
| plan.md | c937c47e56dbc7fcc79b22d0dbe924f5f147e372b5e26397929debda5877d4eb |
| native45.py | 01114f2cf867ca00223e379b254f64a46d3dedc4720c27bd82a2dcf56899d45b |
| container45.py | 484e82cac410f6a78072f2364177398bc5ecca49dc80410ebfd11e9e8dd3a783 |
| bind45.py | 6c1fd68efd5a3a4818991b139e858c8d71b73faa9005e1325b462dcd9d378763 |
| release45.py | f5ec803f933a3e6a1c670721b05372fb3d18e89f86345a359bb860b86ee41350 |
| control-a/failure.json | b6cfd3902d968e44c02378ce42af53147a90a905dc419b25f4e8a8fdfcb79777 |
| repair45.md | c882e244addd9364880c5971dc958eb23b839bbc70f81ed201d0cd145c70b195 |
| container45b.py | c5b0a193ab3676e86397852fb7e949227f6c17ced2ea45571f592e0a255fe362 |
| bind45b.py | bdaed93ee4b98afa5d1eff0e747cddd6068c2c9e0479dc7f22ac670468c7dff7 |
| release45b.py | 844c19a0c76a054f4f2437acc8faae55dc33479047bec344a5b3ded37d237600 |
| control-b/summary.json | 62eb2b1fbb6de1b8f456a7dd2ae3d90edebf3d1d5cb36db1bd889594e358c698 |
| trusted-checks.txt | 986ecb4ecd9bb3432920f424082aeff4ad77d53cb924c172c518ebc64d224ba6 |

В командах показан XGP-196. Для XGO-5 подставляются имя метода и соответствующая доверенная сумма из первой таблицы. Для каждой новой команды с выходом необходим новый путь. Не заменять прежние материалы.

## Проверка в PowerShell

```powershell
$ErrorActionPreference = 'Stop'
$work = 'F:\Smarty_Chumkov_work\work\w64\runtime\release45'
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
$method = 'XGP-196'
$pin = 'e7cacc11d89a3336b43f2c8c8cb3ba059b5aaee56969daac6d68ed267d70d530'
$source = Join-Path $work "control-b\inputs\$method.json"
& $py -I -S -B -X utf8 .\release45b.py check --method $method --input $source --sha256 $pin
if ($LASTEXITCODE) { throw 'Вход изменён' }
```

Для повторного полного контроля в отдельном новом каталоге применима команда ниже. Она проверяет оба существующих TECH, кэши, таблицы, историю F29 и F41, изменения L43 и точные проекции двух вариантов, все потоки Windows Shell и неизменённый архив прежнего T3 без его запуска. Она не создаёт нового дистрибутива.

```powershell
& $py -I -S -B -X utf8 .\release45b.py control --out .\control-repeat
if ($LASTEXITCODE) { throw 'Технический контроль не пройден' }
```

## Отложенные фазы

Эти команды документируют предусмотренную процедуру. Они не выполнялись. Для каждой фазы нужна отдельная команда координатора после фиксации метода. Не помещать их заодно с проверкой входа в общий запуск.

1. После выбора кандидата и допуска сборки ZIP используются соответствующие method, source и pin из таблицы. Путь zipRoot должен быть новым.

```powershell
$zipRoot = Join-Path $work "$method-zip-01"
& $py -I -S -B -X utf8 .\release45b.py zip --method $method --input $source --sha256 $pin --out $zipRoot
if ($LASTEXITCODE) { throw 'ZIP не принят' }
```

Ожидаются две битово равные копии build-1 и build-2 со spanver-0.4.1.zip, receipt.json, inventory.json и app, а также проверенные потоки Windows Shell. В summary.json фиксируются метод, входной SHA, две квитанции, размер и SHA-256 итогового ZIP. Максимум 600000 байт. По сравнению с соответствующим TECH могут отличаться только README.txt, SHA256SUMS.txt, spanver/product.py, его две проверяемые PEP 552 копии и spanver/model64.json.z. В исходнике допускается исключительно замена трёх литералов NAME, NUMERIC_SHA, MODEL_SHA, в распакованном JSON меняется только название. Код plugin64.py, runtime64.z, веса, калибровка, граф и web.py обязаны совпасть. Клиентская проверка должна учитывать paired33, расположение F41 и обе метки короткого ответа. В коротком результате meta.method и meta.detector задаются именем выбранной конфигурации. В длинном результате meta.method сохраняет имя, meta.detector равен Q-18651.

2. После независимой проверки обеих копий ZIP и отдельного допуска берётся закреплённая сумма ZIP, переданная отдельно. Команда требует внешнюю переменную approvedZipSha со значением из доверенного журнала.

```powershell
if ($approvedZipSha -cnotmatch '^[a-f0-9]{64}$') { throw 'Не указан доверенный SHA-256 ZIP' }
$exeRoot = Join-Path $work "$method-exe-01"
& $py -I -S -B -X utf8 .\release45b.py exe --method $method --input $source --sha256 $pin --zip-dir $zipRoot --zip-sha256 $approvedZipSha --out $exeRoot
if ($LASTEXITCODE) { throw 'EXE не принят' }
```

Эта фаза обязана повторно сверить обе копии ZIP и их распаковку и затем построить два совпадающих Windows EXE с PyInstaller 6.11.1. Ожидаемый итог в native/spanver-0.4.1.exe. Действует предел 9000000 байт. Состав CArchive и PYZ сравнивается с контролируемыми исходниками, в том числе product, plugin64, F41, служебная точка входа и численные ресурсы. Статическая проверка не запускает программу. Далее потребуются независимое подтверждение CLI/API и браузера, скорости, допустимой выборки и договорных порогов.

## Повторить только технические тесты

Подготовленные архивы и выходные каталоги проверяются отдельно. В примере у повторов новые имена. Порядок последовательный, на одном ядре. Скрипты используют авторские вымышленные данные. Необходимость повторного теста определяется отдельно.

```powershell
Set-Location -LiteralPath (Join-Path $work '..\light47')
& $py -I -B -S -X utf8 .\test47.py repeat47 probe47 L47
if ($LASTEXITCODE) { throw 'Сверка L47 не прошла' }
& $py -I -B -S -X utf8 .\edge47.py repeatEdges47 probe47
if ($LASTEXITCODE) { throw 'Контроль границ L47 не прошёл' }
Set-Location -LiteralPath (Join-Path $work '..\light46')
& $py -I -B -S -X utf8 .\test46b.py repeat46 probe46b L46
if ($LASTEXITCODE) { throw 'Сверка L46 не прошла' }
& $py -I -B -S -X utf8 .\edge46.py repeatEdges46 probe46
if ($LASTEXITCODE) { throw 'Контроль границ L46 не прошёл' }
Set-Location -LiteralPath $work
```
