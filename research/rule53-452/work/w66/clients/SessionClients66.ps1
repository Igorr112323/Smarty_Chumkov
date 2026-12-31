$c66=Join-Path $w66 'clients'
$env:PYTHONPATH=''
$env:PYTHONPYCACHEPREFIX=''
$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYTHONNOUSERSITE='1'
$env:PW_DIR63=Join-Path $w64 'clients\deps\node_modules'
$testTmp66=Join-Path $c66 'scratch'
if (!(Test-Path -LiteralPath $testTmp66 -PathType Container)) {throw 'Expected private temporary directory'}
foreach ($key in @('TEMP','TMP','TMPDIR','APPDATA','LOCALAPPDATA','XDG_CACHE_HOME','PIP_CACHE_DIR')) {
    [Environment]::SetEnvironmentVariable($key,$testTmp66,'Process')
}
$clientTool66=Join-Path $c66 'run66.py'
if ((Get-FileHash -LiteralPath $clientTool66 -Algorithm SHA256).Hash -ne 'a3ef49ddead9de6768bc1d31764e7548b4f1737740087774a0cf8ad714daff86') {throw 'C66.1 controller changed'}
Set-Location -LiteralPath $w66
