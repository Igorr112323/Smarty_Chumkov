# Narrow, read-only diagnosis on a disposable worker. Do not change logging,
# execution settings or OS state. No names, paths or registry data in results.
param([string]$Exe = 'out/shipped/spanver.exe')
$ErrorActionPreference='Stop'
if ($env:GITHUB_ACTIONS -ne 'true' -or $env:RUNNER_ENVIRONMENT -ne 'github-hosted') {
    throw 'Requires a disposable GitHub-hosted runner'
}
$name='SpanverComparison'+[guid]::NewGuid().ToString('N')
$folder=Join-Path $env:RUNNER_TEMP $name
$null=New-Item -ItemType Directory -Path $folder
$file=Join-Path $folder 'spanver.exe'
Copy-Item -LiteralPath $Exe -Destination $file
$trace=Join-Path $folder 'comparison.etl'
$runtime=(Get-Command python.exe -CommandType Application | Select-Object -First 1).Source
$stock=Join-Path $env:SystemRoot 'System32\where.exe'
$sid=[System.Security.Principal.WindowsIdentity]::GetCurrent().User.Value

function Get-TestSnapshot([string]$Image) {
    $suffix=[IO.Path]::GetFullPath($Image).Substring(2)
    $snapshot=@{}
    foreach ($location in 'bam\State','dam\State','bam','dam') {
        $handle=$null
        try {
            $handle=[Microsoft.Win32.Registry]::LocalMachine.OpenSubKey(
                "SYSTEM\CurrentControlSet\Services\$location\UserSettings\$sid",$false)
            if (!$handle) {continue}
            $snapshot[$location]=''
            foreach ($item in $handle.GetValueNames()) {
                if (!$item.EndsWith($suffix,[StringComparison]::OrdinalIgnoreCase)) {continue}
                $value=$handle.GetValue($item)
                if ($value -is [byte[]]) {$snapshot[$location]=[Convert]::ToHexString($value)}
            }
        } catch [System.Security.SecurityException] {continue}
        catch [UnauthorizedAccessException] {continue}
        finally {if ($handle) {$handle.Dispose()}}
    }
    return $snapshot
}

function Compare-TestSnapshot($Before,$After) {
    $result=@()
    foreach ($key in $After.Keys) {
        $result+=@{area=$key;beforeBytes=([string]$Before[$key]).Length/2;
                   afterBytes=$After[$key].Length/2;changed=($Before.ContainsKey($key) -and $Before[$key] -ne $After[$key])}
    }
    return $result
}

# Keep the interpreter alive across both trace boundaries. A known read verifies
# coverage independently of whether the package itself touches the registry.
$helper=Join-Path $folder 'exercise.py'
@'
from pathlib import Path
import time, os, sys, winreg
root=Path(__file__).parent
def wait_for(flag):
    deadline=time.monotonic()+75
    while not (root/flag).exists():
        if time.monotonic()>deadline:raise TimeoutError(flag)
        time.sleep(.04)
(root/'ready').touch()
wait_for('go')
with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,r'SOFTWARE\Microsoft\Windows NT\CurrentVersion',0,winreg.KEY_READ) as key:
    winreg.QueryValueEx(key,'CurrentBuildNumber')
sys.path.insert(0,os.getcwd())
from spanver.product import verify
for _ in range(8):
    result=verify('Рейс в 16 часов.','Рейс в 15 часов.')
    assert [(s['start'],s['end']) for s in result['spans']]==[(7,8)]
    assert verify('В библиотеке показывают книги. '*30,'Открыта выставка в городском читальном зале. '*24)['meta']['backend']=='compact'
    assert verify('Читатели возвращают книги вечером.','Библиотека открыта с девяти до семи. '*18)['meta']['backend']=='compact'
(root/'tested').touch()
wait_for('release')
'@ | Set-Content -LiteralPath $helper -Encoding utf8
$records=[ordered]@{}
$lookup=@{}
$images=@{}
function Add-TestProcess([string]$Label,$Proc,[string]$Image) {
    $lookup[[int]$Proc.Id]=$Label
    $images[$Label]=$Image
    $records[$Label]=@{events=0;reads=0;unknown=0;setValues=@();info=@();create=@();otherChanges=0}
}
function Wait-TestSignal([string]$Flag) {
    for ($i=0;$i -lt 240;$i++) {
        if (Test-Path -LiteralPath (Join-Path $folder $Flag)) {return}
        if ($live.HasExited) {throw 'Interpreter exited before test signal'}
        Start-Sleep -Milliseconds 80
    }
    throw 'Interpreter timed out'
}
$started=$false
$live=$null
$server=$null
$worker=$null
$warmFolder=Join-Path $folder 'service-test'
$null=New-Item -ItemType Directory -Path $warmFolder
$warmFile=Join-Path $warmFolder 'spanver.exe'
Copy-Item -LiteralPath $file -Destination $warmFile
$base='http://127.0.0.1:18766'
$httpChecks=0
try {
    try {
        $live=Start-Process -FilePath $runtime -WindowStyle Hidden -PassThru -ArgumentList '-I','-S','-B',('"'+$helper+'"') -WorkingDirectory (Get-Location).Path
        Wait-TestSignal 'ready'
        $server=Start-Process -FilePath $warmFile -WindowStyle Hidden -PassThru -ArgumentList 'serve','--port','18766' -WorkingDirectory $warmFolder
        $ready=$false
        for ($i=0;$i -lt 100;$i++) {
            try {
                if ((Invoke-RestMethod "$base/health" -NoProxy -TimeoutSec 2).backend -eq 'compact') {
                    $ready=$true
                    break
                }
            } catch {Start-Sleep -Milliseconds 100}
        }
        $children=@(Get-Process -Name spanver | Where-Object {$_.Path -eq $warmFile -and $_.Id -ne $server.Id})
        if (!$ready -or $children.Count -ne 1 -or $server.HasExited) {throw 'Expected a live server and its launcher'}
        $worker=$children[0]
        Add-TestProcess 'warmLauncher' $server $warmFile
        Add-TestProcess 'warmServer' $worker $warmFile
        $startTicks=$worker.TotalProcessorTime.Ticks
        Add-TestProcess 'inProcess' $live $runtime
        logman start $name -o $trace -p 'Microsoft-Windows-Kernel-Registry' 0xffffffffffffffff 5 -bs 256 -nb 64 256 -ets
        if ($LASTEXITCODE) {throw 'Cannot start trace'}
        $started=$true
        $null=New-Item -ItemType File -Path (Join-Path $folder 'go')
        Wait-TestSignal 'tested'
        foreach ($sample in @(
            @{answer='Рейс в 16 часов.';document='Рейс в 15 часов.'},
            @{answer=('В библиотеке показывают книги. '*30);document=('Открыта выставка в городском читальном зале. '*24)},
            @{answer='Читатели возвращают книги вечером.';document=('Библиотека открыта с девяти до семи. '*18)}
        )) {
            $body=[Text.Encoding]::UTF8.GetBytes(($sample|ConvertTo-Json))
            for ($i=0;$i -lt 8;$i++) {
                $response=Invoke-RestMethod "$base/verify" -NoProxy -Method Post -ContentType 'application/json' -Body $body
                if ($response.meta.answer_len -ne $sample.answer.Length -or $response.meta.backend -ne 'compact') {throw 'HTTP verification failed'}
                if ($sample.answer.Length -eq 16 -and ($response.spans[0].start -ne 7 -or $response.spans[0].end -ne 8)) {throw 'Bad coordinates'}
                $httpChecks++
            }
        }
        $worker.Refresh()
        $cpuMs=($worker.TotalProcessorTime.Ticks-$startTicks)/10000
        if ($cpuMs -le 0 -or $server.HasExited -or $worker.HasExited) {throw 'Warm process did not execute'}
        foreach ($control in @(
            @{label='system';image=$stock;options=@('/?')},
            @{label='emptyPython';image=$runtime;options=@('-I','-S','-B','-c','pass')},
            @{label='launcherFirst';image=$file;options=@('--version')},
            @{label='launcherRepeat';image=$file;options=@('--version')}
        )) {
            $pre=Get-TestSnapshot $control.image
            $proc=Start-Process -FilePath $control.image -ArgumentList $control.options -WorkingDirectory $folder -WindowStyle Hidden -PassThru
            if (!$proc.WaitForExit(30000)) {throw 'Control timeout'}
            if ($lookup.ContainsKey([int]$proc.Id)) {throw 'Ambiguous PID reuse'}
            Add-TestProcess $control.label $proc $control.image
            $post=Get-TestSnapshot $control.image
            $records[$control.label].snapshot=@(Compare-TestSnapshot $pre $post)
            $records[$control.label].exit=$proc.ExitCode
        }
    } finally {
        try {
            if ($started) {
                logman stop $name -ets
                if ($LASTEXITCODE) {throw 'Cannot flush trace'}
            }
        } finally {
            if ($server) {
                Get-Process -Name spanver -ErrorAction SilentlyContinue | Where-Object {
                    $_.Path -eq $warmFile -and $_.Id -ne $server.Id
                } | Stop-Process
                if (!$server.WaitForExit(15000)) {throw 'Warm launcher failed to exit'}
            }
            $null=New-Item -ItemType File -Path (Join-Path $folder 'release')
            if ($live -and !$live.WaitForExit(10000)) {throw 'Interpreter failed to exit'}
        }
    }
    Get-WinEvent -Path $trace -Oldest | ForEach-Object {
        if ($_.ProviderName -ne 'Microsoft-Windows-Kernel-Registry' -or !$lookup.ContainsKey([int]$_.ProcessId)) {return}
        $label=$lookup[[int]$_.ProcessId]
        $r=$records[$label]
        $r.events++
        $p=$_.Properties
        $id=[int]$_.Id
        if ($id -eq 5) {
            $key=[string]$p[4].Value
            $entry=[string]$p[5].Value
            $area='unknown'
            foreach ($word in 'bam','dam','MuiCache','AppCompatFlags','Services','Control Panel','Explorer','CurrentVersion') {
                if ($key -match ('(^|\\)'+[Regex]::Escape($word)+'(\\|$)')) {$area=$word;break}
            }
            $r.setValues+=@{status=[long]$p[1].Value;type=[long]$p[2].Value;bytes=[long]$p[3].Value;
                previous=[long]$p[9].Value;area=$area;hasKey=!!$key;
                imageNamed=$entry.EndsWith($images[$label].Substring(2),[StringComparison]::OrdinalIgnoreCase)}
        } elseif ($id -eq 11) {$r.info+=@{status=[long]$p[1].Value;class=[long]$p[2].Value}}
        elseif ($id -eq 1) {$r.create+=@{status=[long]$p[2].Value;disposition=[long]$p[3].Value}}
        elseif ($id -in 2,4,7,8,9,10,13,14) {$r.reads++}
        elseif ($id -in 3,6,12,15) {$r.otherChanges++}
        else {$r.unknown++}
    }
    $report=@{sha=(Get-FileHash -LiteralPath $file).Hash;os=[Environment]::OSVersion.VersionString;tests=$records;verifiedCalls=24}
    $report.warmHttp=$httpChecks
    $report.warmCpuMs=$cpuMs
    Write-Output ('REGISTRY36 '+($report|ConvertTo-Json -Depth 8 -Compress))
    if ($live.ExitCode -ne 0 -or !$records.inProcess.reads) {throw 'No process coverage'}
    foreach ($key in $records.Keys) {
        $r=$records[$key]
        # A warmed server may have no events. The interpreter's known read is
        # the positive control. HTTP count and CPU delta confirm active PIDs.
        if (!$r.events -and $key -notin 'warmServer','warmLauncher') {throw 'Control trace missing'}
        if ($key -in 'system','emptyPython') {continue}
        if ($r.unknown -or $r.otherChanges -or $r.setValues.Count -or $r.info.Count -or $r.create.Count) {
            throw 'Unresolved registry activity or incomplete trace. See REGISTRY36.'
        }
    }
} finally {
    if (Test-Path -LiteralPath $trace) {Remove-Item -LiteralPath $trace}
}
