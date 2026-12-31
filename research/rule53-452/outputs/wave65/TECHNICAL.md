# Технические команды для квалификации rule53-vessel-2

[Предыдущие этапы](DEVELOPMENT.md) описывают обучение и сборку. Испытания начались после фиксации (локальный архив) 95b6080961caad666d487240e011f6dfdc00403e4f90e986f130b6f9482f64bd. Включены архивные команды этого этапа. Доступ к данным эти команды не предоставляют. Использовать только пересчёт с неизменёнными квитанциями из инструкции COMMANDS.md. Запуск команд ниже повторно не предусмотрен. Наличие каталога назначения или маркера старта запрещает его новое использование. Не удалять и не переименовывать такие каталоги. Не вносить изменений в утверждённую копию.

## Начальная среда каждого блока

Отдельный процесс PowerShell 7.4 или более новой версии. Локальное рабочее дерево и среда на указанной машине, все временные пути на F. Блоки приводятся по назначению, порядок и точные метки времени записаны в квитанциях. Таймер выполнен отдельно. Для полного C65.3 использовались доступные локальные браузер, системные компоненты и служба на loopback. Первичный отказ D65 по имени программы произошёл до какого-либо обращения к синтетическим входам. Сохранены обе версии и [основание исправления](../../work/w65/functional/path/plan.md). Уточнение проверяет хеш конкретного файла кода. Один прерванный допуск на чтении трёх документов контроллера сохранён как path/check.py.

~~~powershell
$ErrorActionPreference = 'Stop'
$base65 = 'F:\Smarty_Chumkov_work'
$session65 = Join-Path $base65 'work\w64\review\Session64.ps1'
if ((Get-FileHash -LiteralPath $session65).Hash -ne 'faaf1c9e4b3dd0a2f82d8d1e74d154c7585f36882951a3e10bc76484e6c57fca') { throw 'Session SHA' }
. $session65
$env:WORK65 = Join-Path $base65 'work\w65'
$env:OUT65 = Join-Path $base65 'outputs\wave65'
$w65 = $env:WORK65
$o65 = $env:OUT65
Set-Location -LiteralPath $w65
~~~

Однократная открытая проверка отделена. Её исполнитель — openonce65c.py с режимом confirm, параметрами SHA-256 регистрации 52451fb8baa9477fbaa9d7e687e815fae2d9f0276e2e296291e53c77015b5974, привязки 530794bf0019a40e6280c591316847fba1df8bd8a13eafb9d27d8d3cd93be411 и решения владельца 530a625824deced63221fc52d9abc82920640c017c53c44684328627fc7d25c1. Агрегированный журнал (локальный архив) фиксирует 4 фазы. Восстановление входов и повторные обращения программ к открытым val, M7, M8 и любым закрытым материалам из этой инструкции исключены.

## Закрепление сборки после проверки 10 фолдов

~~~powershell
Set-Location -LiteralPath $w65; & $py -B -u "$w65\freeze65.py" i9a 0169fcfd9f52317ce76386af6e049a4008e69e3a68c5bde8c1105de743bb3f01 vessel9 fd6b46105fdeef5650d2e025e61100702f21fea40a2d2627b14e8012f0c6bdaa vsl1 09b936ac7bafe918b1519f4c2aefb5d84d28727f4cf3ddb8d6aab204b4accf21 ea1d3d30998f62b06e37364e075306a6623d96c4b2cf5d6793c7fa1b52370d1a bc6c384e6d225209fce4acdf3fbfcaab6596170c021df60345a02b5c169518bc 1ab686e7f49835877e6941bb797680cc93ff97d1accc74e3f38961309d11ada6;if($LASTEXITCODE){throw "freeze65 failed $LASTEXITCODE"};
~~~

## Измерение времени в одиночном режиме

~~~powershell
if ((Get-FileHash -LiteralPath (Join-Path $w65 'qualification/release.json')).Hash -ne '95b6080961caad666d487240e011f6dfdc00403e4f90e986f130b6f9482f64bd'){throw 'not frozen'};$runner=Join-Path $w65 'timing/run65c.ps1';if((Get-FileHash -LiteralPath $runner).Hash -ne '36cde41a0419b05ae178bdc65549c2c6810274abfac20022eedfcc4fe14a63bd'){throw 'time controller'}; & $runner full --frozen --package package/integrated/i9a/copy-1 --zip-sha256 335b194cdf20fbffa7f1e9af79c437d336999e63e8093c1b766be0c9176a3024 --receipt-sha256 87037a47053604aa63395b3ec4605e155017a820e4b1a7a6a1ce5a7d129f5c11 --tag release01;if($LASTEXITCODE){throw 'timing failure'};
~~~

## Пять признаков в двух версиях CPython

~~~powershell
if ((Get-FileHash -LiteralPath (Join-Path $w65 'qualification/release.json')).Hash -ne '95b6080961caad666d487240e011f6dfdc00403e4f90e986f130b6f9482f64bd'){throw 'not frozen'};Set-Location -LiteralPath (Join-Path $w65 'featureaudit');$env:TEMP=$PWD.Path;$env:TMP=$PWD.Path;$env:TMPDIR=$PWD.Path;if ((Get-FileHash -LiteralPath 'audit_features65.py').Hash -ne 'de669da1aa917e732e0525fff7883ec186a47fefef47fb9bae4a6c1fbbf7cc40'){throw 'feature controller'};foreach ($exe65 in $env:PY10,$py){& $exe65 -B -I -S -X utf8 -u audit_features65.py --tag i9a --zip-sha 335b194cdf20fbffa7f1e9af79c437d336999e63e8093c1b766be0c9176a3024 --receipt-sha 87037a47053604aa63395b3ec4605e155017a820e4b1a7a6a1ce5a7d129f5c11;if($LASTEXITCODE){throw 'feature self-check failed'}};
~~~

## Шесть версий Python, два варианта порядка импорта

~~~powershell
if ((Get-FileHash -LiteralPath (Join-Path $w65 'qualification/release.json')).Hash -ne '95b6080961caad666d487240e011f6dfdc00403e4f90e986f130b6f9482f64bd'){throw 'not frozen'};. (Join-Path $w65 'broad/b1/SessionB65.ps1') -Seal '64d8cc63393b7ec5a651ab6601c0f7bf268824dfb18590c89f8141f03154ae25'; & $py -I -B -S -X utf8 -u .\run.py --source 'package/integrated/i9a/copy-1' --zip-sha 335b194cdf20fbffa7f1e9af79c437d336999e63e8093c1b766be0c9176a3024 --receipt-sha 87037a47053604aa63395b3ec4605e155017a820e4b1a7a6a1ce5a7d129f5c11 --tag release01;if($LASTEXITCODE){throw 'B65 failure'};
~~~

## Информативность пяти признаков на открытом train

~~~powershell
Set-Location -LiteralPath $w65; & $py -B -u "$w65\utility/report65.py" describe 58eff66822f12c00fca694dedd8ca3792aceb679db5f97f30ccdb978d6e51444 95b6080961caad666d487240e011f6dfdc00403e4f90e986f130b6f9482f64bd;if($LASTEXITCODE){throw "utility/report65 failed $LASTEXITCODE"};
~~~

## Исследование пяти каналов контекстной модели на открытом train

~~~powershell
Set-Location -LiteralPath $w65; & $py -B -u "$w65\utility/context/describe65.py" describe 735a71b4d62c3c9f1882b7cadfb2091f090a7d1dbb77a946832dab367b293ebe 95b6080961caad666d487240e011f6dfdc00403e4f90e986f130b6f9482f64bd 09b936ac7bafe918b1519f4c2aefb5d84d28727f4cf3ddb8d6aab204b4accf21;if($LASTEXITCODE){throw "utility/context/describe65 failed $LASTEXITCODE"};
~~~

## Первоначальная проверка имён внутри ZIP, отказ до старта

~~~powershell
if ((Get-FileHash -LiteralPath (Join-Path $w65 'qualification/release.json')).Hash -ne '95b6080961caad666d487240e011f6dfdc00403e4f90e986f130b6f9482f64bd'){throw 'not frozen'};
$ErrorActionPreference = 'Stop'
. 'F:\Smarty_Chumkov_work\work\w64\review\Session64.ps1' 6>$null
$dir = 'F:\Smarty_Chumkov_work\work\w65\functional'
Set-Location -LiteralPath $dir
foreach ($key in 'TMP','TEMP','TMPDIR','XDG_CACHE_HOME','PYTHONPYCACHEPREFIX','JOBLIB_TEMP_FOLDER','PIP_CACHE_DIR','APPDATA','LOCALAPPDATA','MPLCONFIGDIR','NUMBA_CACHE_DIR','HF_HOME','TORCH_HOME') {
    [Environment]::SetEnvironmentVariable($key,$dir,'Process')
}
foreach ($key in 'OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','BLIS_NUM_THREADS','MKL_NUM_THREADS','VECLIB_MAXIMUM_THREADS','NUMEXPR_NUM_THREADS') {
    [Environment]::SetEnvironmentVariable($key,'1','Process')
}
$env:PYTHONPATH = ''
$env:PYTHONDONTWRITEBYTECODE = '1'
$controllerSHA = 'c1efa188eb6e59249cebcccd6f01cadca8d1eb36451c1b2fa9a64a1e51194639'
if ((Get-FileHash -LiteralPath 'controller.json' -Algorithm SHA256).Hash -ne $controllerSHA) { throw 'Controller mismatch' }
$seal = Get-Content -LiteralPath 'controller.json' -Raw -Encoding utf8 | ConvertFrom-Json -AsHashtable
foreach ($leaf in $seal.files.Keys) {
    if ((Get-FileHash -LiteralPath $leaf -Algorithm SHA256).Hash -ne $seal.files[$leaf]) { throw $leaf }
}

$py=Join-Path $w65 'cp312/tools/python.exe';if ((Get-FileHash -LiteralPath $py).Hash -ne 'c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d'){throw '312 copy'};$frozenSHA='a4da7b5b5f5adcc82d495e354e4f35f354d4cddf95bbb41e9218c16358536360';
if ($frozenSHA -notmatch '^[0-9A-Fa-f]{64}$') { throw 'Frozen SHA required' }
& $py -B -I -S -X utf8 -u apply65.py --frozen --manifest-sha $frozenSHA
if ($LASTEXITCODE -ne 0) { throw 'Stopped. Inspect aggregate run state without retrying.' }
~~~

## Сверка дополнения по метаданным до однократного старта D65

~~~powershell
if ((Get-FileHash -LiteralPath (Join-Path $w65 'qualification/release.json')).Hash -ne '95b6080961caad666d487240e011f6dfdc00403e4f90e986f130b6f9482f64bd'){throw 'not frozen'};
$ErrorActionPreference = 'Stop'
. 'F:\Smarty_Chumkov_work\work\w64\review\Session64.ps1' 6>$null
$dir = 'F:\Smarty_Chumkov_work\work\w65\functional'
Set-Location -LiteralPath $dir
foreach ($key in 'TMP','TEMP','TMPDIR','XDG_CACHE_HOME','PYTHONPYCACHEPREFIX','JOBLIB_TEMP_FOLDER','PIP_CACHE_DIR','APPDATA','LOCALAPPDATA','MPLCONFIGDIR','NUMBA_CACHE_DIR','HF_HOME','TORCH_HOME') {
    [Environment]::SetEnvironmentVariable($key,$dir,'Process')
}
foreach ($key in 'OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','BLIS_NUM_THREADS','MKL_NUM_THREADS','VECLIB_MAXIMUM_THREADS','NUMEXPR_NUM_THREADS') {
    [Environment]::SetEnvironmentVariable($key,'1','Process')
}
$env:PYTHONPATH = ''
$env:PYTHONDONTWRITEBYTECODE = '1'
$controllerSHA = 'c1efa188eb6e59249cebcccd6f01cadca8d1eb36451c1b2fa9a64a1e51194639'
if ((Get-FileHash -LiteralPath 'controller.json' -Algorithm SHA256).Hash -ne $controllerSHA) { throw 'Controller mismatch' }
$seal = Get-Content -LiteralPath 'controller.json' -Raw -Encoding utf8 | ConvertFrom-Json -AsHashtable
foreach ($leaf in $seal.files.Keys) {
    if ((Get-FileHash -LiteralPath $leaf -Algorithm SHA256).Hash -ne $seal.files[$leaf]) { throw $leaf }
}

$py=Join-Path $w65 'cp312/tools/python.exe';if ((Get-FileHash -LiteralPath $py).Hash -ne 'c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d'){throw '312 copy'};$frozenSHA='a4da7b5b5f5adcc82d495e354e4f35f354d4cddf95bbb41e9218c16358536360';
if ($frozenSHA -notmatch '^[0-9A-Fa-f]{64}$') { throw 'Frozen SHA required' }
& $py -B -I -S -X utf8 -u path/metadata.py
if ($LASTEXITCODE -ne 0) {throw 'preflight only'}
~~~

## Единственное исполнение D65 с прежним общим start.json

~~~powershell
if ((Get-FileHash -LiteralPath (Join-Path $w65 'qualification/release.json')).Hash -ne '95b6080961caad666d487240e011f6dfdc00403e4f90e986f130b6f9482f64bd'){throw 'not frozen'};
$ErrorActionPreference = 'Stop'
. 'F:\Smarty_Chumkov_work\work\w64\review\Session64.ps1' 6>$null
$dir = 'F:\Smarty_Chumkov_work\work\w65\functional'
Set-Location -LiteralPath $dir
foreach ($key in 'TMP','TEMP','TMPDIR','XDG_CACHE_HOME','PYTHONPYCACHEPREFIX','JOBLIB_TEMP_FOLDER','PIP_CACHE_DIR','APPDATA','LOCALAPPDATA','MPLCONFIGDIR','NUMBA_CACHE_DIR','HF_HOME','TORCH_HOME') {
    [Environment]::SetEnvironmentVariable($key,$dir,'Process')
}
foreach ($key in 'OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','BLIS_NUM_THREADS','MKL_NUM_THREADS','VECLIB_MAXIMUM_THREADS','NUMEXPR_NUM_THREADS') {
    [Environment]::SetEnvironmentVariable($key,'1','Process')
}
$env:PYTHONPATH = ''
$env:PYTHONDONTWRITEBYTECODE = '1'
$controllerSHA = 'c1efa188eb6e59249cebcccd6f01cadca8d1eb36451c1b2fa9a64a1e51194639'
if ((Get-FileHash -LiteralPath 'controller.json' -Algorithm SHA256).Hash -ne $controllerSHA) { throw 'Controller mismatch' }
$seal = Get-Content -LiteralPath 'controller.json' -Raw -Encoding utf8 | ConvertFrom-Json -AsHashtable
foreach ($leaf in $seal.files.Keys) {
    if ((Get-FileHash -LiteralPath $leaf -Algorithm SHA256).Hash -ne $seal.files[$leaf]) { throw $leaf }
}

$py=Join-Path $w65 'cp312/tools/python.exe';if ((Get-FileHash -LiteralPath $py).Hash -ne 'c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d'){throw '312 copy'};$frozenSHA='a4da7b5b5f5adcc82d495e354e4f35f354d4cddf95bbb41e9218c16358536360';
if ($frozenSHA -notmatch '^[0-9A-Fa-f]{64}$') { throw 'Frozen SHA required' }
if ((Get-FileHash -LiteralPath 'path/ready.json').Hash -ne '4b9df7a1d5ede60e192242442111551413b1a32857e6e68b407abcf366086286') {throw 'preflight receipt'}
$extra65 = Get-Content -LiteralPath 'path/ready.json' -Raw -Encoding utf8 | ConvertFrom-Json -AsHashtable
if ($extra65.status -ne 'ready' -or $extra65.started -or $extra65.calls -ne 0 -or $extra65.inventory -ne 136 -or $extra65.rejected -ne 15) {throw 'preflight'}
foreach ($leaf in $extra65.files.Keys) {
    if ((Get-FileHash -LiteralPath $leaf).Hash -ne $extra65.files[$leaf]) {throw $leaf}
}
foreach ($leaf in 'start.json','failed.json','result.json','internal-groups.json') {
    if (Test-Path -LiteralPath $leaf) {throw 'consumed'}
}
& $py -B -I -S -X utf8 -u apply65d.py --frozen --manifest-sha $frozenSHA
if ($LASTEXITCODE -ne 0) { throw 'Stopped. Inspect aggregate run state without retrying.' }
~~~

## Отдельные вымышленные смеси MX65

~~~powershell
if ((Get-FileHash -LiteralPath (Join-Path $w65 'qualification/release.json')).Hash -ne '95b6080961caad666d487240e011f6dfdc00403e4f90e986f130b6f9482f64bd'){throw 'not frozen'};
$ErrorActionPreference = 'Stop'
. 'F:\Smarty_Chumkov_work\work\w64\review\Session64.ps1' 6>$null
$mx = 'F:\Smarty_Chumkov_work\work\w65\mixcheck'
Set-Location -LiteralPath $mx
foreach ($k in 'TMP','TEMP','TMPDIR','XDG_CACHE_HOME','PYTHONPYCACHEPREFIX','PIP_CACHE_DIR','JOBLIB_TEMP_FOLDER','APPDATA','LOCALAPPDATA','MPLCONFIGDIR','NUMBA_CACHE_DIR','HF_HOME','TORCH_HOME') {
    [Environment]::SetEnvironmentVariable($k,$mx,'Process')
}
foreach ($k in 'OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','BLIS_NUM_THREADS','MKL_NUM_THREADS','VECLIB_MAXIMUM_THREADS','NUMEXPR_NUM_THREADS') {
    [Environment]::SetEnvironmentVariable($k,'1','Process')
}
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONPATH = ''
$expected = 'c4f594343f8e33d8103459fa47710a3d20468b73867f076061266a8ef590e73e'
if ((Get-FileHash -Algorithm SHA256 -LiteralPath 'selfcheck-b.json').Hash -ne $expected) { throw 'Receipt mismatch' }
$seal = Get-Content -LiteralPath 'selfcheck-b.json' -Raw -Encoding utf8 | ConvertFrom-Json -AsHashtable
foreach ($name in $seal.files.Keys) {
    if ((Get-FileHash -Algorithm SHA256 -LiteralPath $name).Hash -ne $seal.files[$name]) { throw $name }
}

$archive=Join-Path $w65 'package/integrated/i9a/copy-1/spanver-0.2.3+rule53.zip';$frozenSHA='335b194cdf20fbffa7f1e9af79c437d336999e63e8093c1b766be0c9176a3024';
if (-not $archive -or $frozenSHA -notmatch '^[0-9a-fA-F]{64}$') { throw 'Frozen package and SHA-256 required' }
$reports = @{}
foreach ($tag in '310','312') {
    $p = if ($tag -eq '310') { $env:PY10 } else { $py }
    $out = "post-$tag.json"
    & $p -B -I -S -X utf8 -u run65.py --zip $archive --zip-sha $frozenSHA --out $out
    if ($LASTEXITCODE -ne 0) { throw "Blocked in $tag" }
    $r = Get-Content -LiteralPath $out -Raw -Encoding utf8 | ConvertFrom-Json
    if ($r.product.archive_sha256 -ne $frozenSHA -or $r.results.calls -ne 330 -or $r.official_m8 -ne $false) { throw "Invalid report $tag" }
    $reports[$tag] = $r
    $r.results.metrics.mechanical
    $r.results | Select-Object diagnostic_max_and_loo,diagnostic_group
}
if ($reports['310'].result_sha256 -ne $reports['312'].result_sha256) { throw 'Aggregate mismatch' }
~~~

## Статическая сверка C65.3 для короткого испытания

~~~powershell
if((Get-FileHash -LiteralPath (Join-Path $w65 'qualification/release.json')).Hash -ne '95b6080961caad666d487240e011f6dfdc00403e4f90e986f130b6f9482f64bd'){throw 'release'};$sidecar=Join-Path $w65 'clients/c653/SessionClients653.ps1';if((Get-FileHash -LiteralPath $sidecar -Algorithm SHA256).Hash -ne '9ab232d4ae56f9b5d1e89f4eadc60d6f50a2af8c91acc08d978c6312b1433b59'){throw 'unexpected controller'};. $sidecar;$dir65=Join-Path $w65 'package/integrated/i9a/copy-1'; & $py -I -B -S -X utf8 -u $clientTool65 inspect --zip (Join-Path $dir65 'spanver-0.2.3+rule53.zip') --zip-sha 335b194cdf20fbffa7f1e9af79c437d336999e63e8093c1b766be0c9176a3024 --approval (Join-Path $dir65 'approval.json') --approval-sha 67d363824243d86f77ed4f0df0e7b5e84258d943f4c6390ae9f6d8f6743350c2 --arms 'zip310,zip312' --suites 'direct' --tier quick;if($LASTEXITCODE){throw "C65.3 exit $LASTEXITCODE"};
~~~

## Короткое испытание ZIP

~~~powershell
if((Get-FileHash -LiteralPath (Join-Path $w65 'qualification/release.json')).Hash -ne '95b6080961caad666d487240e011f6dfdc00403e4f90e986f130b6f9482f64bd'){throw 'release'};$sidecar=Join-Path $w65 'clients/c653/SessionClients653.ps1';if((Get-FileHash -LiteralPath $sidecar -Algorithm SHA256).Hash -ne '9ab232d4ae56f9b5d1e89f4eadc60d6f50a2af8c91acc08d978c6312b1433b59'){throw 'unexpected controller'};. $sidecar;$dir65=Join-Path $w65 'package/integrated/i9a/copy-1'; & $py -I -B -S -X utf8 -u $clientTool65 run --zip (Join-Path $dir65 'spanver-0.2.3+rule53.zip') --zip-sha 335b194cdf20fbffa7f1e9af79c437d336999e63e8093c1b766be0c9176a3024 --approval (Join-Path $dir65 'approval.json') --approval-sha 67d363824243d86f77ed4f0df0e7b5e84258d943f4c6390ae9f6d8f6743350c2 --arms 'zip310,zip312' --suites 'direct' --tier quick --tag rq-vessel9;if($LASTEXITCODE){throw "C65.3 exit $LASTEXITCODE"};
~~~

## Статическая сверка C65.3 полной программы

~~~powershell
if((Get-FileHash -LiteralPath (Join-Path $w65 'qualification/release.json')).Hash -ne '95b6080961caad666d487240e011f6dfdc00403e4f90e986f130b6f9482f64bd'){throw 'release'};$sidecar=Join-Path $w65 'clients/c653/SessionClients653.ps1';if((Get-FileHash -LiteralPath $sidecar -Algorithm SHA256).Hash -ne '9ab232d4ae56f9b5d1e89f4eadc60d6f50a2af8c91acc08d978c6312b1433b59'){throw 'unexpected controller'};. $sidecar;$dir65=Join-Path $w65 'package/integrated/i9a/copy-1'; & $py -I -B -S -X utf8 -u $clientTool65 inspect --zip (Join-Path $dir65 'spanver-0.2.3+rule53.zip') --zip-sha 335b194cdf20fbffa7f1e9af79c437d336999e63e8093c1b766be0c9176a3024 --approval (Join-Path $dir65 'approval.json') --approval-sha 67d363824243d86f77ed4f0df0e7b5e84258d943f4c6390ae9f6d8f6743350c2 --arms 'zip310,zip312,exe' --suites 'direct,cli,http,gui' --tier full --exe 'F:\Smarty_Chumkov_work\work\w65\native\run-vessel9\spanver-0.2.3.exe' --exe-sha 15cdbb270a1c0b46fc01fbad84a8f479a9ac139039d786176abd5589bc52bb7f;if($LASTEXITCODE){throw "C65.3 exit $LASTEXITCODE"};
~~~

## Полный контроль ZIP и EXE

~~~powershell
if((Get-FileHash -LiteralPath (Join-Path $w65 'qualification/release.json')).Hash -ne '95b6080961caad666d487240e011f6dfdc00403e4f90e986f130b6f9482f64bd'){throw 'release'};$sidecar=Join-Path $w65 'clients/c653/SessionClients653.ps1';if((Get-FileHash -LiteralPath $sidecar -Algorithm SHA256).Hash -ne '9ab232d4ae56f9b5d1e89f4eadc60d6f50a2af8c91acc08d978c6312b1433b59'){throw 'unexpected controller'};. $sidecar;$dir65=Join-Path $w65 'package/integrated/i9a/copy-1'; & $py -I -B -S -X utf8 -u $clientTool65 run --zip (Join-Path $dir65 'spanver-0.2.3+rule53.zip') --zip-sha 335b194cdf20fbffa7f1e9af79c437d336999e63e8093c1b766be0c9176a3024 --approval (Join-Path $dir65 'approval.json') --approval-sha 67d363824243d86f77ed4f0df0e7b5e84258d943f4c6390ae9f6d8f6743350c2 --arms 'zip310,zip312,exe' --suites 'direct,cli,http,gui' --tier full --exe 'F:\Smarty_Chumkov_work\work\w65\native\run-vessel9\spanver-0.2.3.exe' --exe-sha 15cdbb270a1c0b46fc01fbad84a8f479a9ac139039d786176abd5589bc52bb7f --tag rf-vessel9;if($LASTEXITCODE){throw "C65.3 exit $LASTEXITCODE"};
~~~
