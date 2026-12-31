#requires -Version 7.0
$ErrorActionPreference='Stop'
. "$PSScriptRoot/SessionL3.ps1"
$a=& $py10 -I -B -S -X utf8 ./cross3b.py --make
if ($LASTEXITCODE) {throw 'CP310 auxiliary'}
$b=& $py -I -B -S -X utf8 ./cross3b.py --make
if ($LASTEXITCODE) {throw 'CP312 auxiliary'}
@($a,$b) | & $py -I -B -S -X utf8 ./cross3b.py --compare
if ($LASTEXITCODE) {throw 'Auxiliary comparison'}
