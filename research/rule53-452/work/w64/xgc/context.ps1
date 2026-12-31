$ErrorActionPreference='Stop'
. 'F:\Smarty_Chumkov_work\outputs\wave63\context.ps1' 6>$null
$W=Join-Path $fbase 'work\w64'
$D=Join-Path $W 'xgc'
$env:WORK64=$W
$env:OUT64=Join-Path $fbase 'outputs\wave64'
$env:PYTHONPATH="$W;$w63\code;$libraryRoot\pythonlibLocal"
[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
Set-Location -LiteralPath $D
$env:TEMP=Join-Path $D 'scratch'
if (!(Test-Path -LiteralPath $env:TEMP)){[void][IO.Directory]::CreateDirectory($env:TEMP)}
$env:TMP=$env:TEMP
$env:TMPDIR=$env:TEMP
$env:JOBLIB_TEMP_FOLDER=$env:TEMP
$env:PYTHONPYCACHEPREFIX=$env:TEMP
$env:XDG_CACHE_HOME=$env:TEMP
$env:MPLCONFIGDIR=$env:TEMP
$env:NUMBA_CACHE_DIR=$env:TEMP
$env:TORCH_HOME=$env:TEMP
$env:TORCHINDUCTOR_CACHE_DIR=$env:TEMP
$env:HF_HOME=$env:TEMP
$env:HF_DATASETS_CACHE=$env:TEMP
$env:PIP_CACHE_DIR=$env:TEMP
$env:PYINSTALLER_CONFIG_DIR=$env:TEMP
$env:LOCALAPPDATA=$env:TEMP
$env:APPDATA=$env:TEMP
$env:JOB_WORK=$D
$env:JOB_OUT=$D
if($env:OMP_NUM_THREADS -ne '1' -or $env:OPENBLAS_NUM_THREADS -ne '1' -or $env:MKL_NUM_THREADS -ne '1'){throw 'Use one thread'}
