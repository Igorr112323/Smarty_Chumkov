#requires -Version 7.0
# Only source_train() feeds input strings into the in-memory verification stage.
param([switch]$VerifyOnly)
$ErrorActionPreference='Stop'
$scriptLocation=$PSScriptRoot
. 'F:\Smarty_Chumkov_work\outputs\wave63\context.ps1'
$env:WORK64='F:\Smarty_Chumkov_work\work\w64'
$folder=Join-Path $env:WORK64 'xtb'
if ($scriptLocation -ne $folder){ throw 'Unexpected XT folder' }
Set-Location -LiteralPath $folder
if (!$VerifyOnly) {
    & $py -B -u -X utf8 .\fit_xt.py
    if ($LASTEXITCODE) { throw 'XT training failed' }
}
$payload = & $py -B -X utf8 .\payload_xt.py --in-memory-verifier
if ($LASTEXITCODE -or $payload -isnot [string] -or $payload.Length -lt 10) { throw 'Train verification payload failed' }
try {
    foreach ($pythonRuntime in @($py,$py10)) {
        $payload | & $pythonRuntime -I -B -S -u -X utf8 .\check_xt.py
        if ($LASTEXITCODE){throw 'XT verification failed'}
    }
} finally {$payload=$null}
& $py -B -S -u -X utf8 .\complete_xt.py
if ($LASTEXITCODE){throw 'XT finalization failed'}
