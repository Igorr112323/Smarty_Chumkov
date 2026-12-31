$ErrorActionPreference = 'Stop'
$sess66='F:\Smarty_Chumkov_work\work\w65\Session65.ps1'
if ((Get-FileHash -LiteralPath $sess66 -Algorithm SHA256).Hash -ne '5bed2376f0ce61cce43ecb858edae888cbb5cada022194ef38e20b8a83b0fa7a') {throw 'Session'}
. $sess66
$w66=Join-Path $fbase 'work\w66'
$o66=Join-Path $fbase 'outputs\wave66'
$env:WORK66=$w66
$env:OUT66=$o66
Set-Location -LiteralPath $w66
if ($w66 -ne 'F:\Smarty_Chumkov_work\work\w66' -or $env:TEMP -notlike 'F:\*') {throw 'Wrong paths'}
