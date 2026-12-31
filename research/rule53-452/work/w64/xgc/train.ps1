#requires -Version 7.0
$ErrorActionPreference='Stop'
$rootXgc='F:\Smarty_Chumkov_work\work\w64\xgc'
if($PSScriptRoot -ne $rootXgc){throw 'Check XGC path'}
$expectedXgc=@{
    'context.ps1'='61aff57be002ef2f298aac75bbb190d929d92debf1a135df26dc54fba609a04e'
    'plan.md'='8e3a19440747673b6c817827f39927d366867b3a73ddef6371e4e2c8a89f054e'
    'registration.json'='ff9aa316d583769585ada675379a396c408a9ca6bfb3ac53aa6dec9fdbc7b55c'
    'register.py'='2fba515db279f24fc9074f3b8f3c41dc9c94dac178cc619bafcf9c2c20abcce9'
    'fitxgc.py'='ac74c130308b2dcd00c7b261f66e0538989bd5f97aff93ab686d4488ffe5e536'
    'checkxgc.py'='96353b90c5a6d4c0bfec79127ab1d27d750e949f28790e28df8bceb9529044b6'
    'test_graph.py'='6c85b197abe3db93ea1dc80bc34fd3f61036e0db0e175635c802bfbc560be327'
    'xgc64.py'='bfaf20d475f849ba0e3fc1785050f06117d4e6e8538c0247a0c74beb8092b715'
    'synthetic.json'='e1e0b8b80eb149ccdf5ad5da5ccc9104975e859120a661e1fef21e9a867ff2ca'
}
foreach($itemXgc in $expectedXgc.GetEnumerator()){
    $pathXgc=Join-Path $rootXgc $itemXgc.Key
    if((Get-FileHash -LiteralPath $pathXgc -Algorithm SHA256).Hash -ne $itemXgc.Value){
        throw ('Check XGC hash '+$itemXgc.Key)
    }
}
. "$rootXgc\context.ps1"
& $py -B register.py verify
if($LASTEXITCODE){throw 'XGC preregistration failed'}
foreach($itemXgc in @('start.json','train-log.txt','train-errors.txt','training.json','results.json','lock.json','complete.json')){
    if(Test-Path -LiteralPath (Join-Path $rootXgc $itemXgc)){throw 'Keep the existing XGC work'}
}
& $py -B -u fitxgc.py fit 1> "$rootXgc\train-log.txt" 2> "$rootXgc\train-errors.txt"
if($LASTEXITCODE){throw ('XGC inspect train-errors.txt, exit '+$LASTEXITCODE)}
Get-Content -LiteralPath "$rootXgc\train-log.txt" -Tail 1
