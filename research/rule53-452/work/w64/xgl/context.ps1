#requires -Version 7.0
$ErrorActionPreference='Stop'
. 'F:\Smarty_Chumkov_work\outputs\wave63\context.ps1' 6>$null
$w64=Join-Path $fbase 'work\w64'
$xgl=Join-Path $w64 'xgl'
if((Resolve-Path -LiteralPath $xgl).Path -ne 'F:\Smarty_Chumkov_work\work\w64\xgl'){throw 'Unexpected study path'}
$env:WORK64=$w64
$env:PYTHONPATH="$w64;$w63\code;$libraryRoot\pythonlibLocal"
[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
Set-Location -LiteralPath $xgl
$tmpgl=Join-Path $xgl 'tmp'
[void][IO.Directory]::CreateDirectory($tmpgl)
if((Get-Item -LiteralPath $tmpgl).Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Unexpected alias'}
foreach($key in @('TMP','TEMP','TMPDIR','JOBLIB_TEMP_FOLDER','XDG_CACHE_HOME',
  'PYTHONPYCACHEPREFIX','PIP_CACHE_DIR','MPLCONFIGDIR','PYINSTALLER_CONFIG_DIR',
  'TORCH_HOME','TORCHINDUCTOR_CACHE_DIR','HF_HOME','HF_DATASETS_CACHE','NUMBA_CACHE_DIR',
  'LOCALAPPDATA','APPDATA')){
  [Environment]::SetEnvironmentVariable($key,$tmpgl,'Process')
}

$env:RAYON_NUM_THREADS='1'
$env:OMP_DYNAMIC='FALSE'
$env:TOKENIZERS_PARALLELISM='false'
$env:HF_HUB_DISABLE_TELEMETRY='1'
$env:TORCHINDUCTOR_COMPILE_THREADS='1'
$env:TORCH_NUM_THREADS='1'
$env:VECLIB_MAXIMUM_THREADS='1'
$env:KMP_BLOCKTIME='0'
