#requires -Version 7.0
. 'F:/Smarty_Chumkov_work/work/w64/review/Session64.ps1'
$w65=Join-Path $fbase 'work\w65'
$lean=Join-Path $w65 'lean3'
$env:WORK65=$w65
$env:PYTHONPATH=''
$env:PYTHONPYCACHEPREFIX=''
$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYTHONNOUSERSITE='1'
$scratchL3=Join-Path $lean 'scratch'
if (!(Test-Path -LiteralPath $scratchL3 -PathType Container) -or ((Get-Item -LiteralPath $scratchL3).Attributes -band [System.IO.FileAttributes]::ReparsePoint)) {throw 'Private lean3 folder'}
foreach ($v in 'TEMP','TMP','TMPDIR','APPDATA','LOCALAPPDATA','XDG_CACHE_HOME','PIP_CACHE_DIR') {
    [Environment]::SetEnvironmentVariable($v,$scratchL3,'Process')
}
Set-Location -LiteralPath $lean
