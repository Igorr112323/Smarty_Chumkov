#requires -Version 7.0
# In a fresh PowerShell session. Process environment only.
$ErrorActionPreference='Stop'
. 'F:\Smarty_Chumkov_work\outputs\wave63\context.ps1' 6>$null
$w64=Join-Path $fbase 'work\w64'
$xgf=Join-Path $w64 'xgf'
if((Resolve-Path -LiteralPath $xgf).Path -ne 'F:\Smarty_Chumkov_work\work\w64\xgf'){throw 'Use the XGF study on F'}
$env:WORK64=$w64
$env:OUT64=Join-Path $fbase 'outputs\wave64'
$env:PYTHONPATH="$w64;$w63\code;$libraryRoot\pythonlibLocal"
[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
Set-Location -LiteralPath $xgf
$tmpx=Join-Path $xgf 'tmp'
if(!(Test-Path -LiteralPath $tmpx -PathType Container)){[void][IO.Directory]::CreateDirectory($tmpx)}
foreach($key in @('TMP','TEMP','TMPDIR','JOBLIB_TEMP_FOLDER','XDG_CACHE_HOME',
  'PYTHONPYCACHEPREFIX','PIP_CACHE_DIR','MPLCONFIGDIR','PYINSTALLER_CONFIG_DIR',
  'TORCH_HOME','TORCHINDUCTOR_CACHE_DIR','HF_HOME','HF_DATASETS_CACHE','NUMBA_CACHE_DIR',
  'LOCALAPPDATA','APPDATA')){
  [Environment]::SetEnvironmentVariable($key,$tmpx,'Process')
}
Write-Host 'XGF ready. Only open train and synthetic material. Completed studies are immutable.'
