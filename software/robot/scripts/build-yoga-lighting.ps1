# Preparation only: compile with the existing Windows Framework compiler.
# Does not run the helper, install/register a package, sign, create/trust a
# certificate, download tools, or alter policy/settings/drivers.
[CmdletBinding()]
param(
    [ValidateNotNullOrEmpty()]
    [string]$Publisher = 'CN=WoodenRobot-Unconfigured-Preparation',
    [switch]$Package,
    [string]$MakeAppxPath
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$robotRoot = Split-Path -Parent $PSScriptRoot
$source = Join-Path $robotRoot 'native\yoga-lighting'
$output = Join-Path $robotRoot '.next\yoga-lighting'
$identityRoot = Join-Path $output 'identity'
$runtimeRoot = Join-Path $output 'runtime'
$framework = Join-Path $env:SystemRoot 'Microsoft.NET\Framework64\v4.0.30319'
$compiler = Join-Path $framework 'csc.exe'
$metadata = Join-Path $env:SystemRoot 'System32\WinMetadata'
if (-not (Test-Path -LiteralPath $compiler)) { throw 'Installed Windows Framework compiler not found. Nothing installed.' }
if ($Package -and $Publisher -eq 'CN=WoodenRobot-Unconfigured-Preparation') {
    throw 'Packaging needs the actual approved signing publisher. The preparation placeholder cannot be packaged.'
}
if ($Publisher.Length -gt 512 -or $Publisher -notmatch '^CN=') { throw 'Publisher must be the signing certificate subject beginning CN=.' }
if ($Package) {
    if (-not $MakeAppxPath) {
        $tool = Get-Command makeappx.exe -ErrorAction SilentlyContinue
        if ($tool) { $MakeAppxPath = $tool.Source }
    }
    if (-not $MakeAppxPath -or -not (Test-Path -LiteralPath $MakeAppxPath -PathType Leaf)) {
        throw 'Windows SDK MakeAppx is missing. Ask before installing build tools; nothing installed.'
    }
}
foreach ($folder in @($output, $identityRoot, $runtimeRoot, (Join-Path $identityRoot 'Assets'), (Join-Path $identityRoot 'public'))) {
    $null = New-Item -ItemType Directory -Path $folder -Force
}

# XML APIs escape the publisher; it is never interpolated into shell commands.
[xml]$packageManifest = Get-Content -LiteralPath (Join-Path $source 'AppxManifest.xml') -Raw
$packageManifest.Package.Identity.SetAttribute('Publisher', $Publisher)
$packageManifest.Save((Join-Path $identityRoot 'AppxManifest.xml'))
[xml]$applicationManifest = Get-Content -LiteralPath (Join-Path $source 'app.manifest') -Raw
$applicationManifest.assembly.msix.SetAttribute('publisher', $Publisher)
$manifestPath = Join-Path $output 'app.manifest'
$applicationManifest.Save($manifestPath)

# Generated app identity assets contain no input, captured screen or sensor data.
Add-Type -AssemblyName System.Drawing
foreach ($asset in @(@('StoreLogo.png', 50), @('Square150x150Logo.png', 150), @('Square44x44Logo.png', 44))) {
    $size = [int]$asset[1]
    $bitmap = New-Object System.Drawing.Bitmap $size, $size
    $graphics = [System.Drawing.Graphics]::FromImage($bitmap)
    $pen = New-Object System.Drawing.Pen ([System.Drawing.Color]::FromArgb(0, 190, 140)), ([single]($size * 0.12))
    try {
        $graphics.Clear([System.Drawing.Color]::Black)
        $graphics.DrawEllipse($pen, [single]($size * 0.2), [single]($size * 0.2), [single]($size * 0.6), [single]($size * 0.6))
        $bitmap.Save((Join-Path (Join-Path $identityRoot 'Assets') $asset[0]), [System.Drawing.Imaging.ImageFormat]::Png)
    } finally { $pen.Dispose(); $graphics.Dispose(); $bitmap.Dispose() }
}
[System.IO.File]::WriteAllText((Join-Path (Join-Path $identityRoot 'public') 'lighting.txt'), 'Robot Yoga Lighting identity extension. No network endpoint.')

$references = @(
    (Join-Path $metadata 'Windows.Devices.winmd'),
    (Join-Path $metadata 'Windows.Foundation.winmd'),
    (Join-Path $metadata 'Windows.UI.winmd'),
    (Join-Path $framework 'System.Runtime.dll'),
    (Join-Path $framework 'System.Runtime.WindowsRuntime.dll'),
    (Join-Path $framework 'System.Runtime.InteropServices.WindowsRuntime.dll')
)
foreach ($reference in $references) {
    if (-not (Test-Path -LiteralPath $reference)) { throw 'Required installed Windows metadata is missing. Nothing installed.' }
}
$executable = Join-Path $runtimeRoot 'RobotYogaLighting.exe'
$arguments = @('/nologo', '/target:exe', '/platform:x64', '/optimize+', '/warnaserror+', "/out:$executable", "/win32manifest:$manifestPath")
$arguments += $references | ForEach-Object { "/reference:$_" }
$arguments += @((Join-Path $source 'LightingPolicy.cs'), (Join-Path $source 'Program.cs'))
& $compiler @arguments
if ($LASTEXITCODE -ne 0) { throw 'Native helper compilation failed.' }
[System.IO.File]::WriteAllText((Join-Path $runtimeRoot 'RobotYogaLighting.exe.config'), '<?xml version="1.0" encoding="utf-8"?><configuration><startup><supportedRuntime version="v4.0" sku=".NETFramework,Version=v4.8" /></startup></configuration>')
# Assets are also available at the external application location after deployment.
Copy-Item -LiteralPath (Join-Path $identityRoot 'Assets') -Destination $runtimeRoot -Recurse -Force

if ($Package) {
    # /nv is Microsoft's documented sparse-package option: referenced app files
    # live in ExternalLocation. This does not bypass signatures or SAC.
    & $MakeAppxPath pack /o /d $identityRoot /nv /p (Join-Path $output 'RobotYogaLighting.unsigned.msix')
    if ($LASTEXITCODE -ne 0) { throw 'Identity package preparation failed.' }
}
[pscustomobject]@{
    compiled = $true
    executable = $executable
    packagePrepared = [bool]$Package
    signingPublisherConfigured = ($Publisher -ne 'CN=WoodenRobot-Unconfigured-Preparation')
    executed = $false
    installed = $false
    signed = $false
} | ConvertTo-Json -Compress
