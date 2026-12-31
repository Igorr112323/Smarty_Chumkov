#requires -Version 7.0
$ErrorActionPreference='Stop'
. 'F:\Smarty_Chumkov_work\work\w64\xgn\context.ps1' 6>$null
$p81=Join-Path $xgn 'p81'
if((Resolve-Path -LiteralPath $p81).Path -ne 'F:\Smarty_Chumkov_work\work\w64\xgn\p81'){throw 'Expected p81 on F'}
Set-Location -LiteralPath $p81
$tmp81=Join-Path $p81 'tmp'
if(!(Test-Path -LiteralPath $tmp81 -PathType Container)){[void][IO.Directory]::CreateDirectory($tmp81)}
foreach($key in @('TMP','TEMP','TMPDIR','JOBLIB_TEMP_FOLDER','XDG_CACHE_HOME',
  'PYTHONPYCACHEPREFIX','PIP_CACHE_DIR','MPLCONFIGDIR','PYINSTALLER_CONFIG_DIR',
  'TORCH_HOME','TORCHINDUCTOR_CACHE_DIR','HF_HOME','HF_DATASETS_CACHE','NUMBA_CACHE_DIR',
  'LOCALAPPDATA','APPDATA')){
  [Environment]::SetEnvironmentVariable($key,$tmp81,'Process')
}
Write-Host 'XGN-81. Local projection only. No fit, external access or final evaluation.'
