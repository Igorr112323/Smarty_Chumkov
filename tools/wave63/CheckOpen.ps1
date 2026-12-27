#requires -Version 7.0
# Only for the retained F: laboratory. The portable read-only entry point is verify63.py.
[CmdletBinding()]
param(
    [ValidateSet('Steps','Recount','Build','Inputs','Replay','Folds','Contrasts')]
    [string] $Task = 'Steps',
    [ValidatePattern('^[a-z0-9]{1,10}$')]
    [string] $Run = 'run02'
)
$ErrorActionPreference='Stop'
if($Run -cnotmatch '^[a-z0-9]{1,10}$'){throw 'Use a new lowercase run identifier'}
$ctx=Join-Path $PSScriptRoot 'context.ps1'
if((Get-FileHash -Algorithm SHA256 -LiteralPath $ctx).Hash -ne '4afc048c7b796063767ffe30e5f5b6ce8b42a42fb9c00821ff6a0d09dfb3abe3'){throw 'Environment setup changed'}
. $ctx
function Assert-StudyDigest([string]$FilePath,[string]$Digest) {
    if((Get-FileHash -LiteralPath $FilePath -Algorithm SHA256).Hash -ne $Digest){
        throw "SHA-256 mismatch in $FilePath"
    }
}
function Assert-NewRunDirectory([string]$Leaf){
    if($Leaf -cnotmatch '^[a-z0-9]+63-[a-z0-9]{1,10}$'){throw 'Unexpected directory'}
    $proposed=Join-Path $fbase "work\$Leaf"
    if(Test-Path -LiteralPath $proposed){throw "Choose a new -Run. Nothing will be replaced at $proposed"}
    return $proposed
}
function Assert-StudyProcess([int]$ExitCode,[string]$Name){
    if($ExitCode -ne 0){throw "Nonzero exit in $Name ($ExitCode)"}
}
if($Task -eq 'Steps'){
    Assert-StudyDigest "$w63\code\stepsaudit63.py" '952b531f180771b376d630ab5ac559b709fbddcb83cb109e50aa9009b279b333'
    & $py -B -X utf8 code/stepsaudit63.py
    Assert-StudyProcess $LASTEXITCODE 'steps'
}
if($Task -eq 'Recount'){
    Assert-StudyDigest "$w63\code\liveaudit63.py" 'f335b7e6862657273297248718457fed60b7815f8ad53681c11f592364fecdff'
    foreach($scope in @('events','folds')){
        $expectedRecord=Get-Content -Raw -Encoding utf8 -LiteralPath "$kit63\evidence\audit\check-$scope.json" | ConvertFrom-Json -AsHashtable
        $lines=& $py -B -X utf8 code/liveaudit63.py $scope
        Assert-StudyProcess $LASTEXITCODE $scope
        $receipt=($lines | Select-Object -Last 1) | ConvertFrom-Json -AsHashtable
        if ($receipt.Count -ne $expectedRecord.Count -or $receipt.predictor_calls -ne 0){throw 'Unexpected receipt'}
        foreach($field in $expectedRecord.Keys){
            if(-not $receipt.Contains($field)){throw "Missing $field"}
            if($field -cne 'utc' -and $receipt[$field] -cne $expectedRecord[$field]){throw "Difference in $field"}
        }
        Write-Output "$scope matched $($receipt.public_pair_evaluations) observations in $($receipt.response_groups) groups"
    }
}
if($Task -eq 'Build'){
    $packs=Assert-NewRunDirectory "source63-$Run"
    $win=Assert-NewRunDirectory "rebuild63-$Run"
    Assert-StudyDigest "$kit63\tools\zipbuild63.py" '905827fa232a0afe98435c7a24b119ab37865777b7197fdb789d5abc34ff16b5'
    Assert-StudyDigest "$kit63\tools\nativebuild63.py" 'dd76371f3c6f1e8bccd494e4a32c4bc020f36253dedc7c93756139ade2b9e1c0'
    & $py -I -B -S -X utf8 "$kit63\tools\zipbuild63.py" $py10 "$kit63\source\compact" $packs
    Assert-StudyProcess $LASTEXITCODE 'ZIP'
    $hash='6feed4cf7f5adcb7fa6acf872a08b3318408467948f488ca8f292e59e7da71aa'
    $zip=Join-Path $packs 'spanver-0.4.0.zip'
    Assert-StudyDigest $zip $hash
    Assert-StudyDigest "$packs\Q-18651.zip" '65d73bcebef1cf9aea93c21d5161e291e99d1c301cd5b18b3f0e85dc19a33707'
    & $py10 -I -B -S -X utf8 "$kit63\tools\nativebuild63.py" $py10 $zip $hash "$kit63\tools\exe_entry.py" $win
    Assert-StudyProcess $LASTEXITCODE 'EXE'
    Assert-StudyDigest "$win\dist\spanver.exe" 'dc7f0a736b6c7f786b30cf749432ed58e096bc716c897ac38f500adf06ce50e3'
    Write-Output "Identical archives in $packs and executable in $win\dist"
}
if($Task -eq 'Inputs'){
    $id="inputs63-$Run"
    [void](Assert-NewRunDirectory $id)
    Assert-StudyDigest "$w63\code\inputs63.py" '32910bdcc842b7632c74489077b8db7743de12c2e8483b818126cfdf08067b73'
    $env:PYTHONPATH="$env:BDEPS63\packages;$env:LIB62\pythonlibLocal"
    & $py -B -X utf8 code/inputs63.py $id
    Assert-StudyProcess $LASTEXITCODE 'input matrices'
}
if($Task -eq 'Replay'){
    $id="replay63-$Run"
    [void](Assert-NewRunDirectory $id)
    Assert-StudyDigest "$w63\code\refit63.py" '60a479d019ed8804780d1cca2134b2d5019025e26846d0e5f569096436205744'
    Assert-StudyDigest "$w63\code\reissue63.py" '41ccdc5b6ff87a8af828eedc34898a37f8777a8e06d4da52ac4c4fea0c4ac743'
    $steps63='A B C D E F FACTS G H J L PRIOR K FACTORY M N O Q RTEACH R SLEARN S T U V W X Y ZTEACH Z AA AC AD AE AF AG AH AI'.Split(' ')
    & $py -B -X utf8 code/refit63.py $id new @steps63
    Assert-StudyProcess $LASTEXITCODE 'replay'
    & $py -B -X utf8 code/reissue63.py $id
    Assert-StudyProcess $LASTEXITCODE 'archives'
    & $py -B -X utf8 code/reissue63.py $id check
    Assert-StudyProcess $LASTEXITCODE 'archive comparison'
}
if($Task -eq 'Folds'){
    $id="paths63-$Run"
    [void](Assert-NewRunDirectory $id)
    Assert-StudyDigest "$w63\code\pathfit63.py" 'bda9ec92a9e1b73b86c78b4afc1d1ad48529c89f93e5f1adf3f5c104f1714e6a'
    Assert-StudyDigest "$w63\code\pathfull63.py" '8202568a3a3188589a243bdfe6ac3e994d80501c42bb086fe834c1b4f13de831'
    & $py -B -X utf8 code/pathfit63.py $id new
    Assert-StudyProcess $LASTEXITCODE 'comparators'
    & $py -B -X utf8 code/pathfull63.py $id "suite-$Run" new
    Assert-StudyProcess $LASTEXITCODE 'full open paths'
}
if($Task -eq 'Contrasts'){
    $id="contrasts63-$Run"
    [void](Assert-NewRunDirectory $id)
    Assert-StudyDigest "$w63\code\pairrun63.py" 'd1c2d75c5f143b55287dea90f7b85e498b3d0edcce3b1b3c6e5bc60e95524c7d'
    & $py -I -B -S -X utf8 code/pairrun63.py $id new
    Assert-StudyProcess $LASTEXITCODE 'artificial inputs'
}
Write-Output "Completed $Task. No new acceptance decision."
