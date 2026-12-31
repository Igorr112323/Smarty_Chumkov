$broadRoot66=Join-Path $w66 'broad'
$broadTools66=Join-Path $broadRoot66 'b2'
$env:PYTHONPATH=''
$env:PYTHONPYCACHEPREFIX=''
$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYTHONNOUSERSITE='1'
$env:BROAD66_SHA='a15710d33922b6b83b7deb7ee3986b0cb5cff81785a7b8e0bea2fb8463eb9905'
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
