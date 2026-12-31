#requires -Version 7.0
. 'F:\Smarty_Chumkov_work\work\w64\review\Session64.ps1'
$w65=Join-Path $fbase 'work\w65'
$cprobe=Join-Path $w65 'coldprobe'
$env:CP65_PY10=$py10
$env:WORK65=$w65
$env:PYTHONPATH=''
$env:PYTHONPYCACHEPREFIX=''
$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYTHONNOUSERSITE='1'
$probeTmp=Join-Path $cprobe 'scratch'
if (!(Test-Path -LiteralPath $probeTmp -PathType Container) -or ((Get-Item -LiteralPath $probeTmp).Attributes -band [System.IO.FileAttributes]::ReparsePoint)) {throw 'Missing temporary folder'}
foreach ($v in 'TEMP','TMP','TMPDIR','APPDATA','LOCALAPPDATA','XDG_CACHE_HOME','PIP_CACHE_DIR') {
    [Environment]::SetEnvironmentVariable($v,$probeTmp,'Process')
}
Set-Location -LiteralPath $cprobe
