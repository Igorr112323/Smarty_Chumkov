#requires -Version 7.0
param([ValidateSet('test','fit','verify')][string]$Stage='test')
$ErrorActionPreference='Stop'
if($PSScriptRoot -ne 'F:\Smarty_Chumkov_work\work\w64\xgg'){throw 'Use registered XGG folder'}
. "$PSScriptRoot\context.ps1"
foreach($exe in @($py,$py10)) {
    & $exe -I -S -B -u -X utf8 .\selftest_xgg.py
    if($LASTEXITCODE){throw 'Isolated synthetic failure'}
}
& $py -B -u -X utf8 .\synthetic_xgg.py
if($LASTEXITCODE){throw 'Synthetic grid failure'}
if ($Stage -ne 'test') {
    if ($Stage -eq 'fit' -and (Test-Path -LiteralPath .\start.json)){throw 'An XGG fit is already registered'}
    & $py -B -u -X utf8 .\fit_xgg.py $Stage
    if($LASTEXITCODE){throw 'XGG pipeline stopped'}
}
