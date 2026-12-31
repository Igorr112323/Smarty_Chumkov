$ErrorActionPreference='Stop'
$ns66='F:\Smarty_Chumkov_work\work\w66\Session66.ps1'
if((Get-FileHash -LiteralPath $ns66).Hash -ne '0d0f0ed6f8201e1d2f296ed007a610b34c7aab475e05203ba5a8cd7a6129ddb5'){throw 'Session'}
. $ns66
$bin66=$env:PY10
$nat66=Join-Path $w66 'native'
$d66=Join-Path $nat66 'double452.py'
$t66=Join-Path $nat66 'trial66.py'
if((Get-FileHash -LiteralPath $d66).Hash -ne '06ce7264473f561505af474b7ec5380b7a43b83eb6691373c7670543070c39b2'){throw 'native'}
if((Get-FileHash -LiteralPath $t66).Hash -ne '1adbf574f477da5403fd003f75aa840f6832c0676cbf53e9e27dba098e97de0e'){throw 'tester'}
if($bin66 -ne 'F:\Smarty_Chumkov_work\resources\build310\tools\python.exe' -or (Get-FileHash -LiteralPath $bin66).Hash -ne '3cce33d75d6fdae4e004d0bdf149320b3147482a9caf370079dcb9c191a1b260'){throw 'CP310'}
$env:PYTHONPATH=''
$env:PYTHONPYCACHEPREFIX=''
$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYTHONNOUSERSITE='1'
$tmpN66=Join-Path $nat66 'scratch'
if(!(Test-Path -LiteralPath $tmpN66 -PathType Container) -or ((Get-Item -LiteralPath $tmpN66).Attributes -band [System.IO.FileAttributes]::ReparsePoint)){throw 'temp'}
foreach($v in 'TEMP','TMP','TMPDIR','APPDATA','LOCALAPPDATA','XDG_CACHE_HOME','PIP_CACHE_DIR','HOME','USERPROFILE'){
    [Environment]::SetEnvironmentVariable($v,$tmpN66,'Process')
}
Set-Location -LiteralPath $nat66
