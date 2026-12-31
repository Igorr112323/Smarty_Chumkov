# Этап 64. Повторная сверка сохранённых результатов

[Итоги](RESULTS.md) · Ограничения продолжения (локальный архив) · [План сверки](../../work/w64/review/document64/plan.md)

Запускайте блоки по порядку в одной сессии PowerShell 7 на подготовленной копии F. Команды читают только агрегаты и документы. Они не запускают модели, тестовые наборы, браузер, CI или сеть, не вызывают обучение и не перезаписывают журналы. Все блоки проверены на этой копии. Останавливайтесь при первом расхождении, чтобы сохранить исходные свидетельства.

**Val и M7 уже прошли однократную процедуру. Повторные прогоны запрещены.** Для валидирования арифметики достаточно опубликованных матриц. Здесь нет команды доступа к закрытой части. Сверка воспроизводит числа отчёта и связь файлов с фиксацией. Для проверки содержимого бинарных файлов, переобучения, оценки на других данных и замера производительности потребовались бы иные процедуры.

## 1. Сопоставить фиксацию, роли и контрольные суммы

Проверяются SHA-256 записи выпуска (локальный архив), квитанции четырёх таблиц (локальный архив), журналов отбора, отчётов и времени. Хеши конфигураций, весов, ZIP и EXE читаются из записи выпуска. Открывать архивы не требуется. Ожидаются 44 семейства, 222 696 вариантов, 0 расхождений при проверке сумм, основной XGP-196 и сравнительный XGO-5.

```powershell
$ErrorActionPreference = 'Stop'
. 'F:\Smarty_Chumkov_work\work\w64\review\Session64.ps1' 6>$null
Set-Location -LiteralPath $o64
if ((Get-Location).Path -ne 'F:\Smarty_Chumkov_work\outputs\wave64') {
    throw 'Нужен каталог W64 на диске F'
}
function Get-Wave64Digest([string]$Path) {
    (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
}
function Read-Wave64Aggregate([string]$Path) {
    Get-Content -LiteralPath $Path -Raw -Encoding utf8 |
        ConvertFrom-Json -AsHashtable -Depth 100
}
$lockFile = '../../work/w64/qualification/release-lock.json'
$lockId = Get-Wave64Digest $lockFile
if ($lockId -ne 'fa18c3be69b40023a4b23793b788be723612fcec83008f61d0377d090b081c8d') {
    throw 'Другая фиксация выпуска'
}
$proof = Read-Wave64Aggregate 'contract64/proof.json'
$clockReceipt = Read-Wave64Aggregate '../../work/w64/qualification/timing/complete.json'
if ($proof.release -ne $lockId -or $clockReceipt.release -ne $lockId -or $proof.closed_run) {
    throw 'Несовместимые журналы'
}
foreach ($entry in $proof.files.GetEnumerator()) {
    if ($entry.Key -notin 'raw.csv','metrics.csv','summary.csv','type.csv') {
        throw 'Неожиданное имя таблицы'
    }
    if ((Get-Wave64Digest (Join-Path 'contract64' $entry.Key)) -ne $entry.Value) {
        throw $entry.Key
    }
}
$expected = @{
    'contract64/proof.json' = '28ab2dbd29c54cac189a2663ddb2f098d4561c5ba603672a133b8e8f5872be03'
    'times.csv' = 'c1608f275338516c5d87c4bf02b7d74a213eeb56bccc69312dde1fbe59804ab7'
    'samples.csv' = '08b73ff2a6fa18110f16b7e5a7c43d1c18631f23c1a10fc5ee8c4ec44a063049'
    '../../work/w64/qualification/timing/complete.json' = '81f6e0123b6043114c13e0ddf3950e6eeee022e4d8561204edbb8e0b37680ebb'
    'result/order.json' = '5875b63a82e5cf4969e9fdb952b08a07fd5bc776d414206d5f61fe958cd4b16d'
    'result/order.csv' = '4374de709a907e4ecca0d0a42e1a865a2ab1aedd5e87b29ffb225badf9ac1aea'
    'result/protocol-counts.json' = 'fd4a66d0267889680fef1dd1c32bda9bbadca7881fafc39e17bd36b5b3a4800a'
    '../../work/w64/calibration/confirmation/metrics.json' = '141f265131f052c2633984c4ebb936a2e95f0152af219a64a75976ec81da47db'
    '../../work/w64/calibration/confirmation/summary.json' = 'b3f33b479eb9c4af8ce1635222b80314df4ebff6a30e4a5c2b3a628485c07d94'
    '../../work/w64/clientsnext/confirmation/complete.json' = '439ed1aca8a10af84e90a0fc8d5d23d05c5cf50febabdfd0e7e432943abb1cf8'
    '../../work/w64/regression/confirmation/summary.json' = '6affd50ce632aa924721cc22ddc4cb9df5135f91050f53761df7d6fc0547e8b1'
    '../../work/w64/posix/confirmed/complete.json' = 'aa81838bb8253855896e3bd40f8b5ae771ab2470dbff98adc6a17b9f8295a90e'
    'client-report/README.md' = 'e635fb53d76d41aaa1bf86cb9ff2172eeb34a215cc86afecca1418017c42b710'
    'REGRESSION-NOTE.md' = '8c24b9343f024b490c3d00fb428b1869799417d01974449f3e7f21b59d48d9b8'
    '../wave63/REQUIREMENTS.md' = '008231569309f54396edb4688f7b1931d47b0fe19af988e690ed0564ed1e5eff'
    '../wave63/COUNTS.md' = '5cf5f6ff6ce78c18682d3f60f73ff56bd92b1bcaeaea5a539a2551ad50547c56'
    '../wave63/README.md' = '319b678b5ee08b2321e84113ee8aa2dd7796ce2ea9327bf55057fb82daf83613'
    '../../work/w64/review/account/ct44.json' = '34e778c01a770892c550a675e6f61fa5a26c4a8fc0c91f0a28a4f086fa362b97'
    '../../work/w64/review/document64/plan.md' = '7f15f0bc469ad194f1ad391da80deb77104a32c8d9cfb793bb77a357dc96f74a'
}
foreach ($file in $expected.Keys) {
    if ((Get-Wave64Digest $file) -ne $expected[$file]) { throw $file }
}
$lock = Read-Wave64Aggregate $lockFile
$order = Read-Wave64Aggregate 'result/order.json'
$ct = Read-Wave64Aggregate '../../work/w64/review/account/ct44.json'
if ($order.csv -ne (Get-Wave64Digest 'result/order.csv') -or
    $order.receipt -ne (Get-Wave64Digest 'result/protocol-counts.json') -or
    $ct.selection -ne (Get-Wave64Digest 'result/order.json') -or
    $order.families.Count -ne $lock.training.family_count -or
    $order.recommendation.primary -ne $lock.recommendation.primary -or
    $order.recommendation.comparison -ne $lock.recommendation.comparison) {
    throw 'Расхождение при выборе'
}
$lock.training.family_count
$lock.training.quality_selection
$order.recommendation
$lock.products | ForEach-Object {
    [pscustomobject]@{
        Name=$_.name
        Role=$_.role
        Config=$_.config
        Weights=$_.weights
        Theta=$_.theta
        ZIP=$_.zip_sha256
        ZIPBytes=$_.zip_bytes
        EXE=$_.exe_sha256
        EXEBytes=$_.exe_bytes
    }
} | Format-List
```

## 2. Пересчитать дроби и проверить фолды

Блок сверяет 1 476 матриц, 3 444 проверки порогов, 246 строк сводки и 14 строк по типам. Суммы десяти фолдов проверяются раздельно по схемам. Сравнение дробей выполняется перекрёстным умножением. Размер недобора TP относится к фиксированному знаменателю F1. Для FPR проверяется число лишних FP при фиксированном числе отрицательных единиц.

```powershell
$raw = @(Import-Csv -LiteralPath 'contract64/raw.csv' -Encoding utf8)
$checks = @(Import-Csv -LiteralPath 'contract64/metrics.csv' -Encoding utf8)
$summary = @(Import-Csv -LiteralPath 'contract64/summary.csv' -Encoding utf8)
$types = @(Import-Csv -LiteralPath 'contract64/type.csv' -Encoding utf8)
if ($raw.Count -ne 1476 -or $checks.Count -ne 3444 -or
    $summary.Count -ne 246 -or $types.Count -ne 14) { throw 'Размер таблицы' }
function Confirm-Wave64Fraction([string]$Text,[long]$N,[long]$D) {
    if ($D -eq 0) {
        if ($Text -ne '0') { throw 'Нулевой знаменатель' }
        return
    }
    if ($Text -notmatch '^(-?\d+)(?:/([1-9]\d*))?$') { throw 'Формат дроби' }
    $num = [long]$Matches[1]
    $den = if ($Matches[2]) { [long]$Matches[2] } else { 1L }
    if ($num*$D -ne $den*$N) { throw "Расхождение для $Text" }
}
$byLevel = @{}
$byPanel = @{}
$byCheck = @{}
foreach ($a in $summary) {
    $byPanel["$($a.method)|$($a.split)|$($a.fold)"] = $a
}
foreach ($a in $raw) {
    $k = "$($a.method)|$($a.split)|$($a.fold)|$($a.level)"
    if ($byLevel.ContainsKey($k)) { throw "Дубликат $k" }
    $byLevel[$k] = $a
    $p = [long]$a.TP
    $f = [long]$a.FP
    $n = [long]$a.FN
    Confirm-Wave64Fraction $a.precision $p ($p+$f)
    Confirm-Wave64Fraction $a.recall $p ($p+$n)
    Confirm-Wave64Fraction $a.f1 (2*$p) (2*$p+$f+$n)
    if ($a.TN -ne '') {
        Confirm-Wave64Fraction $a.fpr $f ($f+[long]$a.TN)
    } elseif ($a.fpr -ne '') { throw "Не определён TN для $k" }
}
foreach ($a in $raw) {
    if ($a.split -eq 'val' -or $a.fold -ne 'micro') { continue }
    foreach ($column in 'TP','FP','FN','TN','outside') {
        $total = 0L
        foreach ($j in 0..4) {
            $k = "$($a.method)|$($a.split)|$j|$($a.level)"
            if (!$byLevel.ContainsKey($k)) { throw "Нет строки $k" }
            $total += [long]$byLevel[$k].$column
        }
        if ($total -ne [long]$a.$column) { throw "Сумма $column" }
    }
}
foreach ($a in $checks) {
    $key = "$($a.method)|$($a.split)|$($a.fold)"
    $b = $byLevel["$key|$($a.metric.Split('_')[0])"]
    if (!$b -or !$byPanel.ContainsKey($key)) { throw "Нет панели $key" }
    foreach ($column in 'TP','FP','FN','TN','outside') {
        if ($a.$column -ne $b.$column) { throw "$key $column" }
    }
    $rule = $a.rule
    if ($a.value -ne $byPanel[$key].$rule) { throw "$key $rule" }
    $x,$y = [long[]]($a.threshold.Split('/'))
    if ($a.op -eq '>=') {
        $n = 2L*[long]$b.TP
        $d = $n+[long]$b.FP+[long]$b.FN
        $difference = $n*$y-$x*$d
        $need = [long][Math]::Ceiling(decimal (локальный архив)/(2*$y))
        if ($need -ne [long]$a.required_TP -or
            [Math]::Max(0L,($need-[long]$b.TP)) -ne [long]$a.missing_TP) {
            throw "Остаток TP $key $rule"
        }
    } elseif ($a.op -eq '<=') {
        $n = [long]$b.FP
        $d = $n+[long]$b.TN
        $difference = $x*$d-$n*$y
        $cap = [long][Math]::Floor(decimal (локальный архив)/$y)
        if ($cap -ne [long]$a.cap_FP -or
            [Math]::Max(0L,($n-$cap)) -ne [long]$a.excess_FP) {
            throw "Остаток FP $key $rule"
        }
    } else { throw $a.op }
    if (!$byCheck.ContainsKey($key)) { $byCheck[$key] = @{} }
    if ($byCheck[$key].ContainsKey($rule)) { throw "Дубль $key $rule" }
    $byCheck[$key][$rule] = ($difference -ge 0)
    if ($n -ne [long]$a.numerator -or $d -ne [long]$a.denominator -or
        ($difference -ge 0) -ne ($a.passed -eq 'True')) { throw "$key $rule" }
    Confirm-Wave64Fraction $a.value $n $d
    Confirm-Wave64Fraction $a.gap $difference ($d*$y)
}
foreach ($key in $byPanel.Keys) {
    $a = $byPanel[$key]
    $f = $byCheck[$key]
    $base = $f.D2 -and $f.D3 -and $f.D4 -and $f.D5 -and $f.D6
    $strict = $f.M1 -and $f.M2 -and $f.M3 -and $f.M4 -and $f.M5 -and $f.M6
    if ($f.Count -ne 14 -or
        ($base -and $f.D1) -ne ($a.pass_D -eq 'True') -or
        ($base -and $f['D1.1']) -ne ($a.pass_if_one -eq 'True') -or
        ($base -and $f['D1.IoU']) -ne ($a.pass_if_iou -eq 'True') -or
        $strict -ne ($a.pass_M1_M6 -eq 'True')) { throw $key }
}
foreach ($a in $types) {
    $b = $byLevel["$($a.method)|$($a.split)|$($a.fold)|iou"]
    if ($a.strict_TP -ne $b.TP) { throw 'Знаменатель точности типа' }
    Confirm-Wave64Fraction $a.accuracy ([long]$a.correct) ([long]$a.strict_TP)
}
$summary | Where-Object {
    $_.split -eq 'val' -or ($_.method -eq 'XGP-196' -and $_.split -like '*.T')
} | Format-Table method,split,fold,D1,'D1.1',M1,M2,M3,M4,M5,M6,pass_D,pass_M1_M6
$checks | Where-Object {
    $_.method -eq 'XGP-196' -and $_.fold -eq 'micro' -and $_.passed -eq 'False'
} | Format-Table split,rule,threshold,TP,FP,FN,TN,value,gap,missing_TP,excess_FP
```

В строке XGP-196, val, D2 должны быть TP 862, FP 1 091, FN 657, TN 2 354, F1 431/868 и недобор шести TP. В v7.T по M4 превышение порога составляет 1/4940. Матрицы val у XGP-196 и XGO-5 совпадают. Отдельную архивную таблицу по прошлым выпускам (локальный архив) нельзя добавлять к этим суммам.

## 3. Время, клиенты, регрессия и механические смеси

Блок связывает 92 вызова в samples.csv (локальный архив) с 22 строками times.csv (локальный архив) по версии Python и сценарию. Время процесса в таблице хранится отдельно. Лимит по максимальной длине поля нормирован на 1 000 знаков. Для 10 000 знаков нет отдельной ступени. Внутренние цели берутся только для применимых прогретых вызовов. Данные о CLI и средствах защиты читаются из двух разных протоколов.

```powershell
$times = @(Import-Csv -LiteralPath 'times.csv' -Encoding utf8)
$samples = @(Import-Csv -LiteralPath 'samples.csv' -Encoding utf8)
if ($times.Count -ne 22 -or $samples.Count -ne 92) { throw 'Число замеров' }
function Convert-Wave64Seconds([string]$Text) {
    [decimal]::Parse($Text,[Globalization.CultureInfo]::InvariantCulture)
}
$covered = 0
$withLimit = 0
foreach ($a in $times) {
    $matched = @($samples | Where-Object {
        $_.python -eq $a.python -and $_.scenario -eq $a.scenario
    })
    $cold = @($matched | Where-Object { $_.phase -eq 'cold' })
    $warm = @($matched | Where-Object { $_.phase -eq 'warm' } |
        Sort-Object -Property { Convert-Wave64Seconds $_.seconds })
    if ($a.complete -ne 'True' -or $cold.Count -ne 1 -or
        $cold[0].seconds -ne $a.cold_s -or $warm.Count -ne [int]$a.runs -or
        $warm[0].seconds -ne $a.warm_min_s -or $warm[-1].seconds -ne $a.warm_max_s -or
        $warm[int (локальный архив)/2)].seconds -ne $a.warm_median_s) {
        throw "Сводка времени $($a.scenario)"
    }
    foreach ($b in $matched) {
        if ($b.sha256 -ne $a.sha256 -or $b.limit_s -ne $a.limit_s) {
            throw 'Связь замера с итогом'
        }
        $seconds = Convert-Wave64Seconds $b.seconds
        $maxChars = [Math]::Max([int]$b.document,[int]$b.answer)
        if ($seconds*100000 -gt 3*$maxChars -or $b.linear_pass -ne 'True') {
            throw 'Превышение при линейном чтении'
        }
        $covered++
        if ($b.limit_s -ne '') {
            $withLimit++
            if ($seconds -gt (Convert-Wave64Seconds $b.limit_s) -or $b.passed -ne 'True') {
                throw 'Превышение прямого лимита'
            }
        }
    }
    if ($a.internal_s -ne '' -and
        ((Convert-Wave64Seconds $a.warm_max_s) -gt (Convert-Wave64Seconds $a.internal_s) -or
        $a.protocol_pass -ne 'True')) { throw 'Внутренний прогретый предел' }
}
if ($covered -ne 92 -or $withLimit -ne 80) { throw 'Неполный журнал' }
$times | Format-Table python,scenario,limit_s,cold_s,warm_max_s,runs
$clients = Read-Wave64Aggregate '../../work/w64/clientsnext/confirmation/complete.json'
$windows = Read-Wave64Aggregate '../../work/w64/regression/confirmation/summary.json'
$qemu = Read-Wave64Aggregate '../../work/w64/posix/confirmed/complete.json'
$mix = Read-Wave64Aggregate '../../work/w64/calibration/confirmation/metrics.json'
$mixReceipt = Read-Wave64Aggregate '../../work/w64/calibration/confirmation/summary.json'
$primary = $lock.products | Where-Object { $_.role -eq 'primary' }
if ($mixReceipt.archive_sha256 -ne $primary.zip_sha256) { throw 'Другой ZIP для M8' }
[pscustomobject]@{
    ClientPass=$clients.passed
    ClientTotal=$clients.total
    WindowsPass=$windows.totals.passed
    WindowsGuardError=$windows.totals.guard_error
    WindowsExit=$windows.pytest_exit
    QemuPass=$qemu.summary.successes
    QemuTotal=$qemu.summary.tests
    M8=$mix.protocol_passed
    Authorship=$mix.authorship_verified
}
foreach ($part in 'mechanical','synthetic_only') {
    foreach ($label in $mix[$part].Keys) {
        $s = $mix[$part][$label].total
        [pscustomobject]@{Panel=$part; Series=$label; N=$s.n; MAE=$s.mae; Max=$s.max_error; Above=$s.above}
    }
}
```

Ожидаются 585/585 клиентских проверок, 66 успешных узлов и 4 ошибки защиты Windows, 70/70 в QEMU. В M8 формальная проверка механических смесей пройдена. Установление авторства не подтверждено. Противоречащие механической трактовке дополнительные серии сохранены.

## 4. Вывести только общие счётчики M7

Блок использует уже существующий итоговый JSON. Не передавайте в консоль его полное содержимое. Ожидаются 21 успешный случай из 32, включая 8 чистых и 13 положительных, и 0 правильных типов среди 13 строгих совпадений.

```powershell
$m = (Read-Wave64Aggregate '../../work/w64/qualification/m7/result.json').result
[pscustomobject]@{
    Rows=$m.summary.rows
    Schema=$m.summary.schema
    Passed=$m.summary.passed
    CorrectClean=$m.summary.clean_pass
    CorrectPositive=$m.positive_pass
    CorrectType=$m.type_correct
    Matched=$m.type_denominator
    Missing=$m.missing
} | Format-List
Remove-Variable -Name m
```

## Источники для поиска причины расхождения

- Полный порядок и роли (локальный архив), отчёт по 44 сериям (локальный архив), [выбор двух вариантов](../../work/w64/review/plan.md).
- Пороговые строки (локальный архив), матрицы (локальный архив), сводка (локальный архив) и проверка типов (локальный архив).
- [Сводка клиентов](client-report/README.md), [четыре ошибки Windows](REGRESSION-NOTE.md), итог QEMU (локальный архив).
- [Условия договора и правила сопоставления](../wave63/REQUIREMENTS.md), история контрольных чисел (локальный архив), ограничения подтверждения (локальный архив).
