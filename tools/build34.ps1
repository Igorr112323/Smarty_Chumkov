param([string]$Python = 'python')
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)
$env:PYTHONHASHSEED='0'
$env:PYTHONUTF8='1'
$env:SOURCE_DATE_EPOCH='1767225600'
$env:PYINSTALLER_CONFIG_DIR=(Join-Path (Get-Location).Path 'out/pyiconfig')
$env:PYTHONPATH=(Get-Location).Path
function Invoke-SpanverBuildStep {
    & $Python @args
    if ($LASTEXITCODE -ne 0) { throw "Build step failed with status $LASTEXITCODE" }
}
Invoke-SpanverBuildStep -c "import sys,importlib.metadata as im; assert sys.version_info[:3]==(3,10,11) and sys.maxsize>2**32 and im.version('pyinstaller')=='6.11.1' and im.version('pyinstaller-hooks-contrib')=='2025.1'"
Invoke-SpanverBuildStep tools/build_package.py --out out/portable
Invoke-SpanverBuildStep tools/verify_package.py --directory out/portable
foreach($folder in 'candidate','shipped') {
    Invoke-SpanverBuildStep -m PyInstaller --clean --noconfirm --onefile --console --noupx --name spanver --paths . --collect-data spanver --exclude-module torch --exclude-module transformers --exclude-module numpy --exclude-module sklearn --exclude-module pyarrow --exclude-module onnxruntime --exclude-module tokenizers --exclude-module scipy --specpath out/exe-spec --workpath out/exe-build --distpath "out/$folder" tools/exe_entry.py
}
Invoke-SpanverBuildStep tools/exe_smoke.py --exe out/shipped/spanver.exe --compare out/candidate/spanver.exe --output out/shipped/exe.json
Invoke-SpanverBuildStep -m tools.check34 out/shipped/spanver.exe
