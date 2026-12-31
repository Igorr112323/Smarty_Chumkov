#requires -Version 7.0
$ErrorActionPreference='Stop'
. 'F:\Smarty_Chumkov_work\outputs\wave63\context.ps1' 6>$null
$w64=Join-Path $fbase 'work\w64'
$xgg=Join-Path $w64 'xgg'
if((Resolve-Path -LiteralPath $xgg).Path -ne 'F:\Smarty_Chumkov_work\work\w64\xgg'){throw 'Unexpected study path'}
$env:WORK64=$w64
$env:PYTHONPATH="$w64;$w63\code;$libraryRoot\pythonlibLocal"
[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
Set-Location -LiteralPath $xgg
$tmpgg=Join-Path $xgg 'tmp'
[void][IO.Directory]::CreateDirectory($tmpgg)
if((Get-Item -LiteralPath $tmpgg).Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Unexpected alias'}
foreach($key in @('TMP','TEMP','TMPDIR','JOBLIB_TEMP_FOLDER','XDG_CACHE_HOME',
  'PYTHONPYCACHEPREFIX','PIP_CACHE_DIR','MPLCONFIGDIR','PYINSTALLER_CONFIG_DIR',
  'TORCH_HOME','TORCHINDUCTOR_CACHE_DIR','HF_HOME','HF_DATASETS_CACHE','NUMBA_CACHE_DIR',
  'LOCALAPPDATA','APPDATA')){
  [Environment]::SetEnvironmentVariable($key,$tmpgg,'Process')
}
