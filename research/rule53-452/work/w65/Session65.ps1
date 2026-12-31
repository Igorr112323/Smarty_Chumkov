# Usage from PowerShell 7. Only the local, open training stage of rule53.
$ErrorActionPreference='Stop'
$dep='F:\Smarty_Chumkov_work\work\w64\review\Session64.ps1'
if((Get-FileHash -LiteralPath $dep -Algorithm SHA256).Hash -ne 'faaf1c9e4b3dd0a2f82d8d1e74d154c7585f36882951a3e10bc76484e6c57fca'){throw 'Environment mismatch'}
. $dep
$w65=Join-Path $fbase 'work\w65'
$o65=Join-Path $fbase 'outputs\wave65'
$env:WORK65=$w65
$env:OUT65=$o65
if($w65 -ne 'F:\Smarty_Chumkov_work\work\w65' -or $env:TEMP -notlike 'F:\*'){throw 'Working directory'}
Set-Location -LiteralPath $w65
