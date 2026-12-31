#requires -Version 7.0
# Dot-source a clean shell. No build, product start or changes to inputs.
$sessionNative65='F:/Smarty_Chumkov_work/work/w64/review/Session64.ps1'
if ((Get-FileHash -LiteralPath $sessionNative65).Hash -ne 'faaf1c9e4b3dd0a2f82d8d1e74d154c7585f36882951a3e10bc76484e6c57fca') {throw 'Session64 identity'}
. $sessionNative65
$w65=Join-Path $fbase 'work\w65'
$n65=Join-Path $w65 'native'
$env:WORK65=$w65
$native65=Join-Path $n65 'double65.py'
if ((Get-FileHash -LiteralPath $native65).Hash -ne 'ff3f5452beb58c7220f45541c872863d20752485b8124390a8215039de587eb2') {throw 'N65 controller changed'}
if ($py10 -ne 'F:\Smarty_Chumkov_work\resources\build310\tools\python.exe' -or (Get-FileHash -LiteralPath $py10).Hash -ne '3cce33d75d6fdae4e004d0bdf149320b3147482a9caf370079dcb9c191a1b260') {throw 'CP310 identity'}
$env:PYTHONPATH=''
$env:PYTHONPYCACHEPREFIX=''
$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYTHONNOUSERSITE='1'
$tmpNative65=Join-Path $n65 'scratch'
if (!(Test-Path -LiteralPath $tmpNative65 -PathType Container) -or ((Get-Item -LiteralPath $tmpNative65).Attributes -band [System.IO.FileAttributes]::ReparsePoint)) {throw 'Private temporary path'}
foreach ($v in 'TEMP','TMP','TMPDIR','APPDATA','LOCALAPPDATA','XDG_CACHE_HOME','PIP_CACHE_DIR') {
    [Environment]::SetEnvironmentVariable($v,$tmpNative65,'Process')
}
Set-Location -LiteralPath $n65
