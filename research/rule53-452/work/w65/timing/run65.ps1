# Explicit invocation only. time65b always refuses reused tags.
$ErrorActionPreference = 'Stop'
$timingArguments = @($args)
$timingRoot = 'F:\Smarty_Chumkov_work\work\w65\timing'
if ([IO.Path]::GetFullPath($PSScriptRoot) -ine $timingRoot) { throw 'timing root' }
$timingSession = 'F:\Smarty_Chumkov_work\work\w64\review\Session64.ps1'
if ((Get-FileHash -LiteralPath $timingSession).Hash -ine 'faaf1c9e4b3dd0a2f82d8d1e74d154c7585f36882951a3e10bc76484e6c57fca') { throw 'Session64 SHA' }
. $timingSession
$ErrorActionPreference = 'Stop'
$timingPython = 'C:/UsersLocal/LOCAL_PROFILE/.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
$timingProgram = Join-Path $timingRoot 'time65b.py'
if ((Get-FileHash -LiteralPath $timingProgram).Hash -ine 'f98445ee2fcea7c5529abf3f65bab19d8fcc5c63db37f82dae67c81dd23257e2') { throw 'time65b SHA' }
if ((Get-FileHash -LiteralPath $timingPython).Hash -ine 'c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d') { throw 'Python SHA' }
$env:TEMP = Join-Path $timingRoot 'scratch'
$env:TMP = $env:TEMP
$env:TMPDIR = $env:TEMP
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONPYCACHEPREFIX = Join-Path $env:TEMP 'pycache'
& $timingPython -I -B -S -X utf8 $timingProgram @timingArguments
if ($LASTEXITCODE -ne 0) { throw "time65b exit code $LASTEXITCODE" }
