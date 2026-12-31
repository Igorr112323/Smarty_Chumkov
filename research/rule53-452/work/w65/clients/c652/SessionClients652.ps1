#requires -Version 7.0
# Dot-source in a clean PowerShell session. No product or controller starts here.
. 'F:/Smarty_Chumkov_work/work/w64/review/Session64.ps1'
$w65=Join-Path $fbase 'work\w65'
$env:WORK65=$w65
$c65=Join-Path $w65 'clients\c652'
$archive65=Join-Path $w65 'portable\base02\copy-1\spanver-0.2.3+rule53.zip'
$baseDigest65='ce8f49fbac53deb014b01cfa1e20877f6cd415cc890d494ea9267d47d0458a5b'
$env:PYTHONPATH=''
$env:PYTHONPYCACHEPREFIX=''
$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYTHONNOUSERSITE='1'
$env:PW_DIR63=Join-Path $w64 'clients\deps\node_modules'
$testTmp65=Join-Path $c65 'scratch'
if (!(Test-Path -LiteralPath $testTmp65 -PathType Container)) {throw 'Expected private temporary directory'}
foreach ($key in @('TEMP','TMP','TMPDIR','APPDATA','LOCALAPPDATA','XDG_CACHE_HOME','PIP_CACHE_DIR')) {
    [Environment]::SetEnvironmentVariable($key,$testTmp65,'Process')
}
$clientTool65=Join-Path $c65 'run65.py'
if ((Get-FileHash -LiteralPath $clientTool65 -Algorithm SHA256).Hash -ne '81e34c3c5eaef870818e307660ecbcfebfa6da11651298ab83bdc2918ad44505') {throw 'C65.2 controller changed'}
Set-Location -LiteralPath $w65
