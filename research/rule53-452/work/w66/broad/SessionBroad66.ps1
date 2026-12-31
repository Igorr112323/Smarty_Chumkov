$broadRoot66=Join-Path $w66 'broad'
$broadTools66=Join-Path $broadRoot66 'b1'
$env:PYTHONPATH=''
$env:PYTHONPYCACHEPREFIX=''
$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYTHONNOUSERSITE='1'
$env:BROAD66_SHA='62552f5da0ed07eee91b2abb38bf9df1010063f47e68ecf78c1c0fd638854b64'
$dump66=Join-Path $broadTools66 'controller.json'
if ((Get-FileHash -LiteralPath $dump66).Hash -ne $env:BROAD66_SHA) {throw 'B66.1'}
$deps66=Get-Content -Raw -LiteralPath $dump66 | ConvertFrom-Json -AsHashtable
foreach ($k in $deps66.Keys) {
    if ($k -notmatch '^[A-Za-z0-9]+[.](py|json)$') {throw 'Controller member name'}
    $dep66=Join-Path $broadTools66 $k
    if (((Get-Item -LiteralPath $dep66).Attributes -band [IO.FileAttributes]::ReparsePoint) -or (Get-FileHash -LiteralPath $dep66).Hash -ne $deps66[$k]) {throw "Controller SHA $k"}
}
foreach ($key in @('TEMP','TMP','TMPDIR','APPDATA','LOCALAPPDATA','XDG_CACHE_HOME','PIP_CACHE_DIR')) {
    [Environment]::SetEnvironmentVariable($key,(Join-Path $broadRoot66 'scratch'),'Process')
}
if ((Get-FileHash -LiteralPath $py).Hash -ne 'c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d') {throw 'CPython 3.12.14'}
Set-Location -LiteralPath $broadTools66
