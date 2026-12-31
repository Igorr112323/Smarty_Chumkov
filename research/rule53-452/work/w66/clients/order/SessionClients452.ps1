$c66=Join-Path $w66 'clients\order'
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
if ((Get-FileHash -LiteralPath $clientTool66 -Algorithm SHA256).Hash -ne '11ba693025bf1718d05860ce723f803ec652c1702683d12486ac11c72e724aef') {throw 'C66.2 controller changed'}
Set-Location -LiteralPath $w66
