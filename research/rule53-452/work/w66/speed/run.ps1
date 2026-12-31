param([Parameter(Mandatory)][ValidateSet('baseline','develop','trial','compare')] [string] $Stage)
$ErrorActionPreference='Stop'
if ($PWD.Path -ne "$w66\speed") {throw 'outside speed'}
function Invoke-TechnicalProbe([string]$Tree,[string]$Kind,[int]$Number,[string]$Interpreter,[string]$Tag) {
  $name=if($Tree -eq '../origin'){'origin'}else{'candidate'}
  $prefix=Join-Path $PWD.Path "$Stage-$Tag-$name-$Kind-$Number"
  if((Test-Path -LiteralPath "$prefix.json") -or (Test-Path -LiteralPath "$prefix.txt")){throw "already ran $prefix"}
  $opts=@('-I','-B','-S','-X','utf8')
  if($Kind -eq 'import'){$opts+=@('-X','importtime')}
  & $Interpreter @opts .\probe66.py $Tree $Kind $Number 1>"$prefix.json" 2>"$prefix.txt"
  if($LASTEXITCODE){Get-Content -LiteralPath "$prefix.txt" -Tail 16; throw "exit $LASTEXITCODE"}
  $value = Get-Content -LiteralPath "$prefix.json" -Raw | ConvertFrom-Json
  if ($Kind -eq 'checks') {Write-Output "$Tag $name checks $($value.checks.Count)"; return}
  Write-Output "$Tag $name $Kind $Number cold $($value.cold_ms) warm $($value.median) spans $($value.spans)"
}
if ($Stage -in 'baseline','trial'){
  $tree = if($Stage -eq 'baseline'){'../origin'}else{'candidate'}
  foreach($kind in 'import','profile') {foreach($i in 0..3){Invoke-TechnicalProbe $tree $kind $i $py '312'}}
}else{
  foreach($tag in '310','312'){
    $binary=if ($tag -eq '310'){$py10}else{$py}
    if($Stage -eq 'develop'){
      foreach($tree in '../origin','candidate'){Invoke-TechnicalProbe $tree 'checks' 0 $binary $tag}
    }else{
      foreach($i in 0..3){
        $trees=if($i%2){@('candidate','../origin')}else{@('../origin','candidate')}
        foreach($tree in $trees){Invoke-TechnicalProbe $tree 'plain' $i $binary $tag}
      }
    }
  }
}