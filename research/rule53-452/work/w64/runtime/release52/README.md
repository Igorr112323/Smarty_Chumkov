# R52. Проверка двух технических поставок SpanVer 0.4.1

Контроллер release52b.py прочитал и проверил существующие локальные комплекты, сформировал две воспроизводимые ведомости входов, затем выполнил две независимые проверки с фиксированными SHA-256. По каждому методу отклонены все 20 заведомо недопустимых подмен, Windows Shell извлекла 86 файлов из 86. Состав, кэши, калибровка и численные данные проверены. Исходные R45, L46 и L47 сохранены. Отдельно проведена статическая сверка архива уже существующей демонстрационной T3, без запуска её EXE.

В этой папке нет нового выпускного ZIP или EXE. Этапы zip и exe оставлены для отдельного поручения после утверждения. Превышения времени в инженерной диагностике L48 остаются вне этого контроля. Данный этап не устанавливает соблюдение метрик ТЗ. Сведения о данных и официальной проверке должны быть получены по отдельным согласованным процедурам.

| Метод | Код | Технический ZIP, Б | Запас до 600000 Б | SHA-256 входа R52 |
| --- | --- | ---: | ---: | --- |
| XGP-196 | L48 full | 594584 | 5416 | e53b9ca796285de35d77c8033d8862aaa5c9dfdc1376ce8d4b25a3762181c8a8 |
| XGO-5 | L46 product | 599084 | 916 | 67490193babd43324b2d517ae40a4fbcb88646108dd7fc55a25c4bad21a14661 |

## Место хранения и контроль

Рабочий каталог F:\Smarty_Chumkov_work\work\w64\runtime\release52. В control-a/summary.json зарегистрированы входы и ссылки на два технических инвентаря. В registration.json закреплены 32 исходные суммы до контроля R52. Список окончательных сумм и источников в SHA256SUMS. История и особенности технических форм приведены в TECHNICAL.md.

| Файл | SHA-256 |
| --- | --- |
| plan.md | ca33920f67fd94237cafca210313fcf795febd461896e399ecbd3f7c20a3e762 |
| nativebuild52.py | a59697667b0858763c0273808862dc74acd5d3c35fc2cf4e5ec3658bda93492b |
| win52.py | 356bf7717a15f5b4ab86256e03083b0da1cb54e9195def98da0ae4fb8f26b016 |
| native52.py | 407ce36d3b18753e6f43e1d1563b6ff06399e59219b7fcb1c9c8da12eb3e0580 |
| bind52b.py | 4ca23f1570ea54d9ca3445c71a0cb46d54bd916ba5b8459ff0038cb535e30b72 |
| container52b.py | 490f5bd3f1629664284a7db20495cac25866063ca7b34535ac82b4ae203c9486 |
| release52b.py | adaeff51f2254e413a2ff3137d232568fa0aa6084513f777cf5787c19831dd0e |
| registration.json | 392a63c549c4b48b628cbe3419386fe7cfbdd437675b5c20e24e437957899056 |
| control-a/summary.json | b4ad2f03c16ae1954b74f1efbbafa1c923f86ec892b8d36b175d11605d769820 |
| control-a/inputs/XGP-196.json | e53b9ca796285de35d77c8033d8862aaa5c9dfdc1376ce8d4b25a3762181c8a8 |
| control-a/inputs/XGO-5.json | 67490193babd43324b2d517ae40a4fbcb88646108dd7fc55a25c4bad21a14661 |
| control-a/XGP-196-existing.json | 68f6d6b5b8b11ce914c5039596df387754eff981e72d09f7ffae92a6aa48cb3a |
| control-a/XGO-5-existing.json | 9acc06dc760b9504319b05c22277d21ae6511201571677f173457ea769cdf69f |
| control-a/XGP-196-streams.json | 88759f074a9265649ec2e098d67d7a8ace1a0f494045af7016e71b0b8d72ff2d |
| control-a/XGO-5-streams.json | 88759f074a9265649ec2e098d67d7a8ace1a0f494045af7016e71b0b8d72ff2d |
| control-a/T3-inventory.json | ff050669366e9caffe1fb4714691318c68bef97dc62dc30efcda8c6fd9848837 |
| trusted-checks.txt | ba23374d9bc362550d5c464ced082913aa3616a41430407a5101aa2d1701f508 |

## Повторная проверка

Запускать на Windows из исходного каталога с доступным окружением, вне серии измерения скорости. Проверка входа не создаёт дистрибутивов. Если нужна полная повторная команда control, указать отдельный новый каталог. При изменении пути или версий сверка должна остановиться. Версия CPython для запуска 3.10.11, вторичная сверка 3.12.14.

```powershell
$work = 'F:\Smarty_Chumkov_work\work\w64\runtime\release52'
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
$pin = 'e53b9ca796285de35d77c8033d8862aaa5c9dfdc1376ce8d4b25a3762181c8a8'
$inputFile = Join-Path $work "control-a\inputs\$method.json"
& $py -I -B -S -X utf8 .\release52b.py check --method $method --input $inputFile --sha256 $pin
if ($LASTEXITCODE) { throw 'Ведомость XGP изменилась' }
& $py -I -B -S -X utf8 .\release52b.py check --method XGO-5 --input .\control-a\inputs\XGO-5.json --sha256 67490193babd43324b2d517ae40a4fbcb88646108dd7fc55a25c4bad21a14661
if ($LASTEXITCODE) { throw 'Ведомость XGO изменилась' }
```

Полный повторный контроль обеих зафиксированных технических форм сохраняется отдельно. Проверяется тождество входов. Дата, корневые пути журналов и пик памяти в новой сводке могут отличаться от контрольных.

```powershell
& $py -I -B -S -X utf8 .\release52b.py control --out .\control-repeat
if ($LASTEXITCODE) { throw 'Проверка комплектов не пройдена' }
```

## Отложенные фазы

Примеры ниже документируют отдельные этапы. Они не запускались. Условие для первого этапа — закрепление выбора и явное разрешение на выпуск ZIP соответствующего метода. Используется тот же метод, проверенный вход и его SHA. Условие второго этапа — отдельное разрешение на EXE и независимо зафиксированный доверенный SHA уже выпущенного ZIP. Не вычислять доверенный SHA из непроверенной пользовательской копии.

```powershell
$zipRoot = Join-Path $work 'release-zip-xgp'
& $py -I -B -S -X utf8 .\release52b.py zip --method $method --input $inputFile --sha256 $pin --out $zipRoot
if ($LASTEXITCODE) { throw 'ZIP отклонён' }
```

Для следующей отдельной фазы переменная trustedZipSha256 должна быть задана по подтверждённой ведомости.

```powershell
if ($trustedZipSha256 -notmatch '^[0-9a-f]{64}$') { throw 'Отсутствует подтверждённая SHA-256 ZIP' }
& $py -I -B -S -X utf8 .\release52b.py exe --method $method --input $inputFile --sha256 $pin --zip-dir $zipRoot --zip-sha256 $trustedZipSha256 --out .\release-exe-xgp
if ($LASTEXITCODE) { throw 'EXE отклонён' }
```

Выход ZIP в build-1/spanver-0.4.1.zip и build-2/spanver-0.4.1.zip, отдельные receipt.json и inventory.json, сводка summary.json. Выход EXE только при подтверждении одинаковых экземпляров — native/spanver-0.4.1.exe. Соответствующие сводки и инвентари относятся к сборке. Для проверки работы клиента, времени и качества необходимы отдельные этапы.
