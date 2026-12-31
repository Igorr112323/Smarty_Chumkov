#requires -Version 7.0
# In a fresh PowerShell session. Process environment only.
$ErrorActionPreference='Stop'
. 'F:\Smarty_Chumkov_work\outputs\wave63\context.ps1' 6>$null
$w64=Join-Path $fbase 'work\w64'
$xgn=Join-Path $w64 'xgn'
if((Resolve-Path -LiteralPath $xgn).Path -ne 'F:\Smarty_Chumkov_work\work\w64\xgn'){throw 'Use the XGN study on F'}
$env:WORK64=$w64
$env:OUT64=Join-Path $fbase 'outputs\wave64'
$env:PYTHONPATH="$w64;$w63\code;$libraryRoot\pythonlibLocal"
[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
Set-Location -LiteralPath $xgn
$tmpx=Join-Path $xgn 'tmp'
if(!(Test-Path -LiteralPath $tmpx -PathType Container)){[void][IO.Directory]::CreateDirectory($tmpx)}
foreach($key in @('TMP','TEMP','TMPDIR','JOBLIB_TEMP_FOLDER','XDG_CACHE_HOME',
  'PYTHONPYCACHEPREFIX','PIP_CACHE_DIR','MPLCONFIGDIR','PYINSTALLER_CONFIG_DIR',
  'TORCH_HOME','TORCHINDUCTOR_CACHE_DIR','HF_HOME','HF_DATASETS_CACHE','NUMBA_CACHE_DIR',
  'LOCALAPPDATA','APPDATA')){
  [Environment]::SetEnvironmentVariable($key,$tmpx,'Process')
}
foreach($taskKey in @('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','VECLIB_MAXIMUM_THREADS','NUMEXPR_NUM_THREADS','BLIS_NUM_THREADS')) {
  [Environment]::SetEnvironmentVariable($taskKey,'1','Process')
}
$env:PYTHONDONTWRITEBYTECODE='1'
Write-Host 'XGN ready. Only open train and synthetic material. Completed studies are immutable.'
