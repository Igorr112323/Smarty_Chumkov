#requires -Version 7.0
param([Parameter(Mandatory)][ValidatePattern('^[a-f0-9]{64}$')][string]$Seal)
$ErrorActionPreference='Stop'
$session='F:/Smarty_Chumkov_work/work/w64/review/Session64.ps1'
if ((Get-FileHash -LiteralPath $session -Algorithm SHA256).Hash -ne 'faaf1c9e4b3dd0a2f82d8d1e74d154c7585f36882951a3e10bc76484e6c57fca') {throw 'Unknown session'}
. $session
$baseBroad=Join-Path $fbase 'work/w65/broad'
$scriptBroad=$PSScriptRoot
$localBroad=Join-Path $baseBroad 'scratch'
if ((Split-Path -Parent $scriptBroad) -ne $baseBroad -or (Split-Path -Leaf $scriptBroad) -notmatch '^b[1-9]$') {throw 'Unexpected B65 root'}
foreach($d in $baseBroad,$localBroad,$scriptBroad) {
    $o=Get-Item -LiteralPath $d
    if (!$o.PSIsContainer -or ($o.Attributes -band [IO.FileAttributes]::ReparsePoint)) {throw 'Unsafe directory'}
}
foreach ($k in 'TEMP','TMP','TMPDIR','APPDATA','LOCALAPPDATA','XDG_CACHE_HOME','PIP_CACHE_DIR') {
    [Environment]::SetEnvironmentVariable($k,$localBroad,'Process')
}
$env:WORK65=Join-Path $fbase 'work/w65'
$env:PYTHONPATH=''
$env:PYTHONPYCACHEPREFIX=''
$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYTHONNOUSERSITE='1'
$manifestBroad=Join-Path $scriptBroad 'controller.json'
if ((Get-FileHash -LiteralPath $manifestBroad -Algorithm SHA256).Hash -ne $Seal) {throw 'Controller seal'}
$bundleBroad=Get-Content -LiteralPath $manifestBroad -Raw -Encoding utf8 | ConvertFrom-Json -AsHashtable
foreach ($k in $bundleBroad.Keys) {
    if ($k -notmatch '^[A-Za-z0-9]+[.](py|json|ps1)$') {throw 'Controller member name'}
    $fileBroad=Join-Path $scriptBroad $k
    if (((Get-Item -LiteralPath $fileBroad).Attributes -band [IO.FileAttributes]::ReparsePoint) -or (Get-FileHash -LiteralPath $fileBroad -Algorithm SHA256).Hash -ne $bundleBroad[$k]) {throw "Controller SHA $k"}
}
if ($py -ne 'C:/UsersLocal/LOCAL_PROFILE/.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' -or (Get-FileHash -LiteralPath $py -Algorithm SHA256).Hash -ne 'c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d') {throw 'CPython 3.12.14'}
$env:BROAD65_SHA=$Seal.ToLowerInvariant()
Set-Location -LiteralPath $scriptBroad
