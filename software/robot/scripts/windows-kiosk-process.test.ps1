$ErrorActionPreference = 'Stop'
$browser = 'C:\Program Files\Microsoft\Edge\Application\msedge.exe'
$profile = 'C:\Users\Test User\WoodenRobot\edge-profile'
# Substitute process records, never launch or terminate real browser processes.
$records = @(
        @{ ProcessId = 101; ExecutablePath = $browser; CommandLine = 'msedge.exe "--user-data-dir=' + $profile + '" --kiosk http://127.0.0.1:3000/face' },
        @{ ProcessId = 102; ExecutablePath = $browser; CommandLine = 'msedge.exe --user-data-dir="' + $profile + '" --kiosk http://127.0.0.1:3000/face' },
        @{ ProcessId = 103; ExecutablePath = $browser; CommandLine = 'msedge.exe --user-data-dir=' + $profile },
        @{ ProcessId = 104; ExecutablePath = $browser; CommandLine = 'msedge.exe "--user-data-dir=' + $profile + '-personal"' },
        @{ ProcessId = 105; ExecutablePath = 'C:\unrelated\msedge.exe'; CommandLine = 'msedge.exe "--user-data-dir=' + $profile + '"' },
        @{ ProcessId = 106; ExecutablePath = $browser; CommandLine = 'msedge.exe "--user-data-dir=' + $profile + '" --type=renderer' },
        @{ ProcessId = 107; ExecutablePath = $browser; CommandLine = 'msedge.exe --user-data-dir=C:\Personal' }
)
$records = $records | ForEach-Object { $_.ParentProcessId = 100; $_.CreationDate = [datetime]'2026-12-04T12:00:00Z'; [pscustomobject]$_ }
$global:RobotTestProcesses = $records
function global:Get-CimInstance {
    param($ClassName, $Filter)
    $global:RobotTestProcesses
}
$actual = & (Join-Path $PSScriptRoot 'windows-kiosk-process.ps1') -BrowserPath $browser -ProfilePath $profile | ConvertFrom-Json
if (($actual.pid -join ',') -ne '101,102,103') { throw "Unexpected kiosk owners: $($actual.pid -join ',')" }
if ($actual[0].parentPid -ne 100 -or -not $actual[0].created) { throw 'Missing process identity.' }
Write-Output 'PASS exact dedicated-profile owners; unrelated paths, profiles, and renderer processes excluded.'
