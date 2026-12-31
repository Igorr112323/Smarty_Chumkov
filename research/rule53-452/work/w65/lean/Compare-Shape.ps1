#requires -Version 7.0
$ErrorActionPreference='Stop'
. "$PSScriptRoot/SessionL2.ps1"
if ((Get-FileHash -LiteralPath './shape65.py' -Algorithm SHA256).Hash -ne '2608598784813282f043907200a0d972ddcba86cd7e212001f865eb97b548498') {throw 'Shape inspector integrity'}
$a=& $py10 -I -B -S -X utf8 ./shape65.py
if ($LASTEXITCODE -ne 0) {throw 'CP310 shape failed'}
$b=& $py -I -B -S -X utf8 ./shape65.py
if ($LASTEXITCODE -ne 0) {throw 'CP312 shape failed'}
$body='['+$a+','+$b+']'
$body | & $py -I -B -S -X utf8 ./compare65.py
if ($LASTEXITCODE -ne 0) {throw 'Matrix comparison failed'}
