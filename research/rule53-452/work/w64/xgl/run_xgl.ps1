#requires -Version 7.0
param([ValidateSet('test','fit','resume','verify')][string]$Stage='test')
$ErrorActionPreference='Stop'
if($PSScriptRoot -ne 'F:\Smarty_Chumkov_work\work\w64\xgl'){throw 'Unexpected XGL directory'}
. "$PSScriptRoot\context.ps1"
function Invoke-XglStep([string]$FileName,[string]$Action) {
    & $py -B -u -X utf8 $FileName $Action
    if($LASTEXITCODE){throw "XGL failed $FileName $Action"}
}
if($Stage -eq 'verify'){
    Invoke-XglStep '.\fitxgl.py' 'verify'
    return
}
if ($Stage -eq 'fit' -and (Test-Path -LiteralPath .\start.json)){throw 'An XGL fit was registered'}
if ($Stage -eq 'resume' -and !(Test-Path -LiteralPath .\start.json)){throw 'Use fit after synthetic verification'}
if ($Stage -ne 'resume'){
    Invoke-XglStep '.\guard.py' 'bootstrap'
    foreach($exe in @($py,$py10)) {
        & $exe -I -S -B -u -X utf8 .\selftest.py
        if($LASTEXITCODE){throw 'XGL isolated synthetic check failed'}
    }
    Invoke-XglStep '.\synthetic.py' 'test'
    Invoke-XglStep '.\extractxgl.py' 'test'
    if ($Stage -eq 'test'){return}
    Invoke-XglStep '.\fitxgl.py' 'begin'
}
foreach($pass in @('prepare','replay')){
    if(!(Test-Path -LiteralPath ".\$pass.json")){Invoke-XglStep '.\extractxgl.py' $pass}
}
if(!(Test-Path -LiteralPath .\complete.json)){Invoke-XglStep '.\fitxgl.py' 'continue'}
