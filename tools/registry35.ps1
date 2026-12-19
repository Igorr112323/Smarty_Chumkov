# Disposable GitHub-hosted Windows runner only. No traces or registry names are exported.
param([string]$Exe = 'out/shipped/spanver.exe')
$ErrorActionPreference='Stop'
if ($env:GITHUB_ACTIONS -ne 'true' -or $env:RUNNER_ENVIRONMENT -ne 'github-hosted') {
    throw 'Run only on a disposable GitHub-hosted Windows machine'
}
$name='SpanverTest'+[guid]::NewGuid().ToString('N')
$folder=Join-Path $env:RUNNER_TEMP $name
$null=New-Item -ItemType Directory -Path $folder
$file=Join-Path $folder 'spanver.exe'
Copy-Item -LiteralPath $Exe -Destination $file
$trace=Join-Path $folder 'registry.etl'
$uri='http://127.0.0.1:18765'
$services=@(Get-Service | Select-Object -ExpandProperty Name)
$started=$false
$parent=$null
$ids=@()
try {
    try {
        logman start $name -o $trace -p 'Microsoft-Windows-Kernel-Registry' 0xffffffffffffffff 5 -bs 256 -nb 64 256 -ets
        if ($LASTEXITCODE) { throw 'Cannot start trace' }
        $started=$true
        $parent=Start-Process -FilePath $file -WorkingDirectory $folder -ArgumentList 'serve','--port','18765' -WindowStyle Hidden -PassThru
        $ready=$false
        for ($i=0;$i -lt 80;$i++) {
            try {
                $ready=(Invoke-RestMethod "$uri/health" -NoProxy -TimeoutSec 2).backend -eq 'compact'
                if ($ready) {break}
            } catch { Start-Sleep -Milliseconds 150 }
            if ($parent.HasExited) {throw 'Unexpected early exit'}
        }
        if (!$ready) { throw 'No HTTP response' }
        $ids=@(Get-Process -Name spanver | Where-Object {$_.Path -eq $file} | ForEach-Object {$_.Id})
        if ($ids.Count -lt 2 -or $ids -notcontains $parent.Id) { throw 'Launcher and child required' }
        $homePage=Invoke-WebRequest $uri -NoProxy
        if ($homePage.Content -notmatch 'id="annotated"') {throw 'Missing web UI'}
        $body=@{answer='Рейс в 16 часов.';document='Рейс в 15 часов.'}|ConvertTo-Json
        $result=Invoke-RestMethod "$uri/verify" -NoProxy -Method Post -ContentType 'application/json' -Body ([Text.Encoding]::UTF8.GetBytes($body))
        if ($result.spans[0].start -ne 7 -or $result.spans[0].end -ne 8) {throw 'Bad coordinates'}
    } finally {
        try {
            if ($parent) {
                Get-Process -Name spanver -ErrorAction SilentlyContinue | Where-Object {
                    $_.Path -eq $file -and $_.Id -ne $parent.Id
                } | Stop-Process
                if (!$parent.WaitForExit(15000)) {throw 'Launcher did not exit'}
            }
        } finally {
            if ($started) {
                logman stop $name -ets
                if ($LASTEXITCODE) {throw 'Cannot flush trace'}
            }
        }
    }
    $added=@(Get-Service | Where-Object {$_.Name -notin $services}).Count
    $counts=@{}
    $operations=@()
    $buckets=@('AppCompatFlags','MuiCache','Console','Services','BAM','Internet Settings','Cryptography',
        'Explorer','Windows Error Reporting','Compatibility Assistant','SideBySide','SoftwareDistribution',
        'CodeIdentifiers','Nls','LanguageProfile','WinSock','CurrentControlSet','Classes','Control Panel',
        'International','Windows NT','Windows','Microsoft','Environment','Policies','Software','System')
    $byProcess=@{}
    $writes=0
    $readCount=0
    $other=0
    # ETL is read sequentially. Retain only counters for the private copy's PIDs.
    Get-WinEvent -Path $trace -Oldest | ForEach-Object {
        if ($_.ProviderName -eq 'Microsoft-Windows-Kernel-Registry' -and $_.ProcessId -in $ids) {
            $id=[int]$_.Id
            $counts["$id"]++
            $byProcess["$($_.ProcessId)"]++
            if ($id -in 1,3,5,6,11,12,15) {
                $writes++
                # Log fixed categories only. Never log names, paths, captured bytes or values.
                $p=$_.Properties
                $op=@{id=$id;launcher=($_.ProcessId -eq $parent.Id)}
                $key=''
                if ($id -eq 1) {
                    $key="$($p[4].Value)\$($p[5].Value)"
                    $op.status=[long]$p[2].Value
                    $op.disposition=[long]$p[3].Value
                } elseif ($id -in 5,11) {
                    $key=[string]$p[4].Value
                    $op.status=[long]$p[1].Value
                    $op.type=[long]$p[2].Value
                    if ($id -eq 5) {
                        $op.size=[long]$p[3].Value
                        $op.previousSize=[long]$p[9].Value
                        $op.fullCapture=($p[6].Value -eq $p[3].Value -and $p[10].Value -eq $p[9].Value)
                        $op.identical=($op.fullCapture -and $op.size -eq $op.previousSize -and
                            $p[8].Value -eq $p[2].Value -and
                            [System.Linq.Enumerable]::SequenceEqual([byte[]]$p[7].Value,[byte[]]$p[11].Value))
                    }
                }
                $op.bucket='other'
                foreach ($bucket in $buckets) {
                    if ($key.IndexOf($bucket,[StringComparison]::OrdinalIgnoreCase) -ge 0) {
                        $op.bucket=$bucket
                        break
                    }
                }
                $operations+=$op
            }
            elseif ($id -in 2,4,7,8,9,10,13,14) {$readCount++}
            else {$other++}
        }
    }
    $record=@{exe=(Get-FileHash -LiteralPath $file).Hash;processes=$ids.Count;observed=$byProcess.Count;
        events=$counts;reads=$readCount;possible_writes=$writes;other=$other;new_services=$added;operations=$operations;
        os=[System.Environment]::OSVersion.VersionString;ui=$true;verify=$true}
    Write-Output ('REGISTRY35 '+($record|ConvertTo-Json -Depth 4 -Compress))
    if (!$readCount -or $writes -or $other -or $added -or $ids.Count -ne $byProcess.Count) {
        throw 'Write, unknown event, new service or incomplete coverage'
    }
} finally {
    if (Test-Path -LiteralPath $trace) {Remove-Item -LiteralPath $trace}
}
