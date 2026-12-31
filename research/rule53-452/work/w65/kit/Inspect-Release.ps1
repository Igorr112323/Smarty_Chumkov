#requires -Version 7.4
# Check hashes and the ZIP interior in memory, without executing either program.
$ErrorActionPreference = 'Stop'
$zip65 = Join-Path $PSScriptRoot 'spanver-0.2.3+rule53.zip'
$exe65 = Join-Path $PSScriptRoot 'spanver-0.2.3.exe'
$members65 = Join-Path $PSScriptRoot 'members.json'
$SHA65 = [ordered]@{
    'spanver-0.2.3+rule53.zip' = '335b194cdf20fbffa7f1e9af79c437d336999e63e8093c1b766be0c9176a3024'
    'spanver-0.2.3.exe' = '15cdbb270a1c0b46fc01fbad84a8f479a9ac139039d786176abd5589bc52bb7f'
    'members.json' = '687a33c4b1be421b8d47d0476b0842d2dd2354c8db75121658366e9e7db634b9'
    'SHA256SUMS.txt' = '06e322b1b65564b3b227be6198b5ba06c833183d037339a2e19c6bc8661105b6'
}
foreach ($n65 in $SHA65.Keys) {
    $p65 = Join-Path $PSScriptRoot $n65
    $file65 = Get-Item -LiteralPath $p65
    if (($file65.Attributes -band [IO.FileAttributes]::ReparsePoint) -or ($file65.PSIsContainer)) { throw "Unexpected file $n65" }
    if ((Get-FileHash -LiteralPath $p65 -Algorithm SHA256).Hash -ne $SHA65[$n65]) { throw "SHA $n65" }
}
if ((Get-Item -LiteralPath $zip65).Length -ne 585900) { throw 'ZIP size' }
if ((Get-Item -LiteralPath $exe65).Length -ne 6656885) { throw 'EXE size' }
$expected65 = Get-Content -LiteralPath $members65 -Raw -Encoding UTF8 | ConvertFrom-Json -AsHashtable
if ($expected65.Count -ne 136) { throw 'Manifest count' }
$seen65 = [Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
$sumBytes65 = [long]0
$container65 = [IO.Compression.ZipFile]::OpenRead($zip65)
try {
    if ($container65.Entries.Count -ne 136) { throw 'Member count' }
    foreach ($entry65 in $container65.Entries) {
        $key65 = $entry65.FullName
        if (-not $seen65.Add($key65) -or -not $expected65.Contains($key65)) { throw "Path $key65" }
        $stream65 = $entry65.Open()
        try {
            $digest65 = [Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($stream65))
        } finally {
            $stream65.Dispose()
        }
        if ($digest65 -ne $expected65[$key65]) { throw "Member SHA $key65" }
        $sumBytes65 += $entry65.Length
    }
} finally {
    $container65.Dispose()
}
[pscustomobject]@{
    Variant = 'rule53-vessel-2'
    ZipBytes = (Get-Item -LiteralPath $zip65).Length
    ExeBytes = (Get-Item -LiteralPath $exe65).Length
    ExpandedBytes = $sumBytes65
    Members = $seen65.Count
    HashesVerified = $true
    Executed = $false
    Acceptance = $false
}
