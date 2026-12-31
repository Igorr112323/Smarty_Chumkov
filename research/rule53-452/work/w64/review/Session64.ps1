# Offline working context for wave 64. Dot-source this file in Windows PowerShell.
$ErrorActionPreference='Stop'
$context63='F:\Smarty_Chumkov_work\outputs\wave63\context.ps1'
if((Get-FileHash -LiteralPath $context63 -Algorithm SHA256).Hash -ne '4afc048c7b796063767ffe30e5f5b6ce8b42a42fb9c00821ff6a0d09dfb3abe3'){ throw 'context.ps1 changed' }
$env:COPYFROM63='C:/UsersLocal/LOCAL_PROFILE/Documents\Codex\2026-12-26\https-github-com-igorr112323-smarty-chumkov'
. $context63 6>$null
$lib=$libraryRoot
$w64=Join-Path $fbase 'work\w64'
$o64=Join-Path $fbase 'outputs\wave64'
$env:WORK64=$w64
$env:OUT64=$o64
$env:PYTHONPATH="$w64;$w63\code;$lib\pythonlibLocal"
[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
Set-Location -LiteralPath $w64
if ((Get-FileHash -LiteralPath "$w64\plan.md" -Algorithm SHA256).Hash -ne 'b67ba8c166ed2832ef48ed3595a070a45ac79923a1b5c2b396aa7ee7d232bf14') { throw 'Unexpected plan hash' }
if ($env:WORK64 -ne 'F:\Smarty_Chumkov_work\work\w64' -or $env:TMP -notlike 'F:\*' -or $env:TEMP -notlike 'F:\*') { throw 'Requires drive F' }
