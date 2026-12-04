[CmdletBinding()]
param(
    [switch]$NoKiosk,
    [switch]$Stop,
    [string]$NodePath
)
$ErrorActionPreference = 'Stop'
if (-not $NodePath) { $NodePath = (Get-Command node.exe -ErrorAction Stop).Source }
$runner = Join-Path $PSScriptRoot 'windows-hub.mjs'
if ($Stop) {
    & $NodePath $runner --stop
    exit $LASTEXITCODE
}
$stateRoot = Join-Path ([Environment]::GetFolderPath('LocalApplicationData')) 'WoodenRobot'
New-Item -ItemType Directory -Path $stateRoot -Force | Out-Null
$lockPath = Join-Path $stateRoot 'hub.lock.json'
if (Test-Path -LiteralPath $lockPath) {
    $lock = Get-Content -LiteralPath $lockPath -Raw | ConvertFrom-Json
    if (Get-Process -Id $lock.pid -ErrorAction SilentlyContinue) {
        throw 'A managed hub is already running. Stop it with -Stop before starting another.'
    }
}
$arguments = @('"' + $runner + '"')
if ($NoKiosk) { $arguments += '--no-kiosk' }
$previousPowerShell = $env:ROBOT_POWERSHELL
try {
    # Reuse this host with its existing policy; do not fall back to a restricted host.
    $env:ROBOT_POWERSHELL = (Get-Process -Id $PID).Path
    $process = Start-Process -FilePath $NodePath -ArgumentList $arguments -WindowStyle Hidden -PassThru `
        -RedirectStandardOutput (Join-Path $stateRoot 'launcher.stdout.log') `
        -RedirectStandardError (Join-Path $stateRoot 'launcher.stderr.log')
} finally {
    $env:ROBOT_POWERSHELL = $previousPowerShell
}
Write-Output "Hub launcher PID $($process.Id). Logs: $stateRoot"
