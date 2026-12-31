#requires -Version 7.0
# Only source_train() feeds input strings into the in-memory verification stage.
param([switch]$VerifyOnly)
$ErrorActionPreference='Stop'
$scriptLocation=$PSScriptRoot
. 'F:\Smarty_Chumkov_work\outputs\wave63\context.ps1'
$env:WORK64='F:\Smarty_Chumkov_work\work\w64'
$folder=Join-Path $env:WORK64 'xw'
if ($scriptLocation -ne $folder){ throw 'Unexpected XW folder' }
Set-Location -LiteralPath $folder
foreach ($pythonRuntime in @($py,$py10)) {
    & $pythonRuntime -I -B -S -u -X utf8 .\selftest_xw.py
    if ($LASTEXITCODE){throw 'XW synthetic verification failed'}
}
if (!$VerifyOnly) {
    & $py -B -u -X utf8 .\fit_xw.py
    if ($LASTEXITCODE) { throw 'XW training failed' }
}
$payload = & $py -B -X utf8 .\payload_xw.py --in-memory-verifier
if ($LASTEXITCODE -or $payload -isnot [string] -or $payload.Length -lt 10) { throw 'Train verification payload failed' }
try {
    foreach ($pythonRuntime in @($py,$py10)) {
        $payload | & $pythonRuntime -I -B -S -u -X utf8 .\check_xw.py
        if ($LASTEXITCODE){throw 'XW verification failed'}
    }
} finally {$payload=$null}
& $py -B -S -u -X utf8 .\complete_xw.py
if ($LASTEXITCODE){throw 'XW finalization failed'}
