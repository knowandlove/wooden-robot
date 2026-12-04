[CmdletBinding()]
param(
    [switch]$ManualRunVerified,
    [switch]$Remove
)
$ErrorActionPreference = 'Stop'
$startup = [Environment]::GetFolderPath('Startup')
$shortcutPath = Join-Path $startup 'Wooden Robot Hub.lnk'
$shell = New-Object -ComObject WScript.Shell
$description = 'Wooden Robot hub startup v1'
if (Test-Path -LiteralPath $shortcutPath) {
    $existing = $shell.CreateShortcut($shortcutPath)
    if ($existing.Description -ne $description) { throw "Refusing to replace an unrelated shortcut: $shortcutPath" }
}
if ($Remove) {
    if (Test-Path -LiteralPath $shortcutPath) { Remove-Item -LiteralPath $shortcutPath }
    Write-Output 'Automatic startup removed. App data and the current running app are preserved.'
    return
}
if (-not $ManualRunVerified) { throw 'First run the hub by hand and verify the face on the physical display. Then rerun with -ManualRunVerified.' }
Add-Type -AssemblyName System.Windows.Forms
if ([System.Windows.Forms.SystemInformation]::TerminalServerSession) { throw 'Install from the local PC desktop after checking its physical face, not Remote Desktop.' }
$matching = @([System.Windows.Forms.Screen]::AllScreens | Where-Object { $_.Bounds.Width -eq 1024 -and $_.Bounds.Height -eq 600 })
if ($matching.Count -ne 1) { throw 'Set exactly one physical display to 1024x600 and 100% scale before enabling startup.' }
$node = (Get-Command node.exe -ErrorAction Stop).Source
$launcher = Join-Path $PSScriptRoot 'start-windows-hub.ps1'
foreach ($port in @(3000, 4100)) {
    $state = Invoke-RestMethod -Uri "http://127.0.0.1:$port/api/state" -TimeoutSec 3
    if ($state.simulator -ne $true) { throw "The robot simulator is not ready on port $port." }
}
$shortcut = $shell.CreateShortcut($shortcutPath)
$shortcut.TargetPath = (Get-Process -Id $PID).Path
$shortcut.Arguments = '-NoProfile -NonInteractive -WindowStyle Hidden -File "' + $launcher + '" -NodePath "' + $node + '"'
$shortcut.WorkingDirectory = Split-Path $PSScriptRoot -Parent
$shortcut.Description = $description
$shortcut.WindowStyle = 7
$shortcut.Save()
Write-Output "Installed current-user login startup: $shortcutPath"
Write-Output 'No administrator rights, saved password, autologin, firewall change, or security-policy change was used.'
