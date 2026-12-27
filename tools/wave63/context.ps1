#requires -Version 7.0
# Dot-source in a new PowerShell session. No change to global configuration.
param(
    [string] $WorkingBase = 'F:\Smarty_Chumkov_work',
    [string] $Python312 = (Join-Path $env:USERPROFILE '.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe')
)
$ErrorActionPreference='Stop'
$fbase=(Resolve-Path -LiteralPath $WorkingBase).Path
if([System.IO.Path]::GetPathRoot($fbase) -ne 'F:\'){throw 'Use the separate F: working copy'}
$w63=Join-Path $fbase 'work\w63'
$kit63=Join-Path $fbase 'outputs\wave63'
$rp=Join-Path $fbase 'work\repo'
$py10=Join-Path $fbase 'resources\build310\tools\python.exe'
$py=(Resolve-Path -LiteralPath $Python312).Path
$libraryRoot=Join-Path $fbase 'resources\libraries'
$oldWave=Join-Path $fbase 'resources\waves'
$oldOpen=Join-Path $fbase 'resources\open'
$expected=Get-Content -LiteralPath "$kit63\evidence\audit\environmentF.json" -Raw -Encoding utf8|ConvertFrom-Json
foreach($pair in @(@($py,$expected.python312_exe),@($py10,$expected.python310_exe))){
    if((Get-FileHash -Algorithm SHA256 -LiteralPath $pair[0]).Hash -ne $pair[1]){throw 'Unexpected interpreter'}
}
if((Get-FileHash -Algorithm SHA256 -LiteralPath "$w63\frozen.json").Hash -ne '77e099a302724d751f5b99fd56e23c715b8121b51ae4a43f72d1826c2f1673fa'){throw 'Check the frozen configuration'}
if((Get-FileHash -Algorithm SHA256 -LiteralPath "$w63\plans\reproduction\plan.md").Hash -ne '6e7a06c42a9e033b6dcc14ba837559e8652fac5731018e3839efdca7aa70c1be'){throw 'Check the registered plan'}
$env:PYTHONPATH="$libraryRoot\pythonlibLocal"
$env:PYTHONIOENCODING='utf-8'
$env:PYTHONUTF8='1'
$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYTHONNOUSERSITE='1'
$env:PYTHONUNBUFFERED='1'
$env:PYTHONHASHSEED='0'
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD='1'
$env:TMP="$fbase\scratch\tmp"
$env:TEMP=$env:TMP
$env:TMPDIR=$env:TMP
$env:JOBLIB_TEMP_FOLDER=$env:TMP
$env:LOCALAPPDATA="$fbase\scratch\local"
$env:APPDATA="$fbase\scratch\app"
$env:XDG_CACHE_HOME="$fbase\scratch\cache"
$env:PIP_CACHE_DIR="$env:XDG_CACHE_HOME\pip"
$env:PYTHONPYCACHEPREFIX="$env:XDG_CACHE_HOME\pyc"
$env:PYINSTALLER_CONFIG_DIR="$env:XDG_CACHE_HOME\pyinstaller"
$env:HF_HOME="$env:XDG_CACHE_HOME\hf"
$env:TORCH_HOME="$env:XDG_CACHE_HOME\torch"
$env:TORCHINDUCTOR_CACHE_DIR="$env:XDG_CACHE_HOME\torchinductor"
$env:HF_DATASETS_CACHE="$env:XDG_CACHE_HOME\datasets"
$env:NUMBA_CACHE_DIR="$env:XDG_CACHE_HOME\numba"
$env:MPLCONFIGDIR="$env:XDG_CACHE_HOME\mpl"
$env:OMP_NUM_THREADS='1'
$env:OPENBLAS_CORETYPE='Haswell'
$env:OPENBLAS_NUM_THREADS='1'
$env:MKL_NUM_THREADS='1'
$env:NUMEXPR_NUM_THREADS='1'
$env:GIT_NO_LAZY_FETCH='1'
$env:GIT_OPTIONAL_LOCKS='0'
$env:GIT_TERMINAL_PROMPT='0'
$env:GIT_ALLOW_PROTOCOL='file'
$env:HF_HUB_OFFLINE='1'
$env:TRANSFORMERS_OFFLINE='1'
$env:HF_HUB_DISABLE_TELEMETRY='1'
$env:USE_TF='0'
$env:USE_FLAX='0'
$env:USE_TORCH='1'
$env:TOKENIZERS_PARALLELISM='false'
$env:PYTORCH_ENABLE_MPS_FALLBACK='0'
$env:WORK63=$w63
$env:KIT63=$kit63
$env:ROOT_PROJECT=$rp
$env:OLD_DEV=$oldOpen
$env:LOCAL_WAVES=$oldWave
$env:JOB_WORK=$w63
$env:JOB_OUT="$fbase\outputs"
$env:BASE62=$env:JOB_OUT
$env:RUN62="$w63\audit"
$env:LIB62=$libraryRoot
$env:W60_TMP="$w63\refit"
$env:W60_ROOT="$w63\refit\pkg"
$env:W61_DEV=$oldOpen
$env:W61_CODE="$oldWave\wave61"
$env:W61_PREV="$oldWave\wave60"
$env:W61_ZIP="$fbase\outputs\baseline\spanver-0.2.3.zip"
$env:REPO63="$w63\code"
$env:PY10=$py10
$env:BERT63="$fbase\resources\public-models\rubert-tiny2"
$env:BDEPS63="$fbase\resources\accelerated"
$node63=(Get-Command -Name node -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1)
if ($node63) { $env:NODE63=$node63.Source }
$env:LINUX63="$fbase\resources\linux-matrix"
$py11="$fbase\work\minors63-01\3.11.9\tools\python.exe"
$py14="$fbase\work\minors63-01\3.14.11\tools\python.exe"
$env:PY14=$py14
$env:PW_DIR63="$w63\publication\book\node_modules"
$env:WEBENGINE63="$fbase\resources\web-tests\chromium_headless_shell-1234\chrome-headless-shell-win64\chrome-headless-shell.exe"
if ($env:EVIDENCE63 -or $env:ISOLATION63 -or $env:PLANS63 -or $env:SEMANTIC_RESULTS_DIR) {
    throw 'Use a fresh session without study overrides'
}
foreach ($location in @($w63,$rp,$kit63,$env:TMP,$env:XDG_CACHE_HOME,$env:PYTHONPATH,$env:W61_ZIP)){
    if(!(Test-Path -LiteralPath $location)){throw "Missing $location"}
}
Set-Location -LiteralPath $w63
Write-Host 'F copy ready. Only the documented open checks are in scope.'

