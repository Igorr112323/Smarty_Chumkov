#requires -Version 7.0
# Offline training and two sequential, isolated replays. No train text is written to disk.
$ErrorActionPreference='Stop'
$programFolder=$PSScriptRoot
. 'F:\Smarty_Chumkov_work\outputs\wave63\context.ps1'
$env:WORK64='F:\Smarty_Chumkov_work\work\w64'
$folder=Join-Path $env:WORK64 'xg'
if ($programFolder -ne $folder) { throw 'Unexpected XG location' }
Set-Location -LiteralPath $folder
& $py -B -u -X utf8 .\fit_xg.py
if ($LASTEXITCODE) { throw 'XG training failed' }
$payload = & $py -B -X utf8 .\payload_xg.py --local-verification-pipe
if ($LASTEXITCODE -or $payload -isnot [string] -or $payload.Length -lt 10) { throw 'Input validation failed' }
try {
    foreach ($interpreter in @($py,$py10)) {
        $payload | & $interpreter -I -S -B -u -X utf8 .\check_xg.py
        if ($LASTEXITCODE) { throw 'Standalone verification failed' }
    }
} finally { $payload=$null }
& $py -S -B -u -X utf8 .\complete_xg.py
if ($LASTEXITCODE) { throw 'Cannot finalize XG' }
