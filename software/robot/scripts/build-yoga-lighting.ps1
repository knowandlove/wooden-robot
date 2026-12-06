# Preparation only: uses installed Framework compiler and approved SDK MakeAppx.
# Never executes, installs, registers, signs, downloads, trusts a certificate,
# changes policy/settings/drivers, or submits to the Store.
[CmdletBinding()]
param(
    [string]$IdentityPath,
    [switch]$Package,
    [switch]$ValidationOnly,
    [string]$MakeAppxPath
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$robotRoot = Split-Path -Parent $PSScriptRoot
$source = Join-Path $robotRoot 'native\yoga-lighting'
$output = Join-Path $robotRoot 'build\yoga-lighting'
$framework = Join-Path $env:SystemRoot 'Microsoft.NET\Framework64\v4.0.30319'
$compiler = Join-Path $framework 'csc.exe'
$metadata = Join-Path $env:SystemRoot 'System32\WinMetadata'
if (-not (Test-Path -LiteralPath $compiler)) { throw 'Installed Windows Framework compiler not found. Nothing installed.' }
if (-not $IdentityPath) { $IdentityPath = Join-Path $source 'store-identity.json' }
$identity = Get-Content -LiteralPath $IdentityPath -Raw | ConvertFrom-Json
$required = @('packageName','publisher','publisherDisplayName','displayName','packageFamilyName','applicationId','executable','version')
if (@($identity.PSObject.Properties.Name).Count -ne $required.Count) { throw 'Identity metadata has unexpected fields.' }
foreach ($key in $required) {
    $value = $identity.PSObject.Properties[$key]
    if ($null -eq $value -or $value.Value -isnot [string] -or [string]::IsNullOrWhiteSpace($value.Value) -or
        $value.Value.Length -gt 512 -or $value.Value -match '[\x00-\x1F\x7F]') { throw 'Invalid public identity metadata.' }
}
if ($identity.packageName -notmatch '^[A-Za-z0-9][A-Za-z0-9.-]{2,49}$' -or
    $identity.publisher -notmatch '^CN=' -or
    $identity.packageFamilyName -notmatch ('^' + [regex]::Escape($identity.packageName) + '_[a-z0-9]{13}$') -or
    $identity.applicationId -ne 'LightHelper' -or $identity.executable -ne 'RobotYogaLighting.exe' -or
    $identity.version -notmatch '^[1-9][0-9]{0,4}\.[0-9]{1,5}\.[0-9]{1,5}\.0$') {
    throw 'Identity must be the exact Partner Center package metadata with fixed helper names and a Store version ending in .0.'
}
foreach ($part in $identity.version.Split('.')) {
    if ([int]$part -gt 65535) { throw 'Version component exceeds MSIX bounds.' }
}
if ($ValidationOnly) {
    $identity.packageName = 'WoodenRobot.YogaLighting'
    $identity.publisher = 'CN=WoodenRobot-Unconfigured-Preparation'
    $identity.publisherDisplayName = 'Unconfigured preparation'
    $identity.packageFamilyName = 'WoodenRobot.YogaLighting_unconfigured0'
}
if ($Package -and -not $ValidationOnly -and $identity.publisher -eq 'CN=WoodenRobot-Unconfigured-Preparation') {
    throw 'A Store package needs actual Partner Center identity. Use -ValidationOnly for placeholder checks.'
}
if ($Package) {
    if (-not $MakeAppxPath) {
        $tool = Get-Command makeappx.exe -ErrorAction SilentlyContinue
        if ($tool) { $MakeAppxPath = $tool.Source }
    }
    if (-not $MakeAppxPath -or -not (Test-Path -LiteralPath $MakeAppxPath -PathType Leaf)) {
        throw 'Windows SDK MakeAppx is missing. Ask before installing build tools; nothing installed.'
    }
}
# Fresh output avoids accidentally packaging stale files. Nothing is deleted.
$layout = Join-Path $output ('full-msix-layout-' + [Guid]::NewGuid().ToString('N'))
foreach ($folder in @($output, $layout, (Join-Path $layout 'Assets'), (Join-Path $layout 'public'))) {
    $null = New-Item -ItemType Directory -Path $folder -Force
}
[xml]$packageManifest = Get-Content -LiteralPath (Join-Path $source 'AppxManifest.xml') -Raw
$packageManifest.Package.Identity.SetAttribute('Name', $identity.packageName)
$packageManifest.Package.Identity.SetAttribute('Publisher', $identity.publisher)
$packageManifest.Package.Identity.SetAttribute('Version', $identity.version)
$packageManifest.Package.Properties.DisplayName = $identity.displayName
$packageManifest.Package.Properties.PublisherDisplayName = $identity.publisherDisplayName
$packageManifest.Package.Applications.Application.VisualElements.SetAttribute('DisplayName', $identity.displayName)
$packageManifest.Package.Applications.Application.Extensions.Extension[0].AppExtension.SetAttribute('DisplayName', $identity.displayName)
$packageManifest.Save((Join-Path $layout 'AppxManifest.xml'))
[xml]$applicationManifest = Get-Content -LiteralPath (Join-Path $source 'app.manifest') -Raw
$applicationManifest.assembly.assemblyIdentity.SetAttribute('version', $identity.version)
$manifestPath = Join-Path $output 'app.manifest'
$applicationManifest.Save($manifestPath)

# Only public Partner Center metadata is embedded. Escape it as C# literals.
function CSharpLiteral([string]$Value) {
    return '"' + $Value.Replace('\', '\\').Replace('"', '\"') + '"'
}
$generated = @(
    'using System.Reflection;',
    ('[assembly: AssemblyTitle(' + (CSharpLiteral $identity.displayName) + ')]'),
    ('[assembly: AssemblyProduct(' + (CSharpLiteral $identity.displayName) + ')]'),
    ('[assembly: AssemblyCompany(' + (CSharpLiteral $identity.publisherDisplayName) + ')]'),
    '[assembly: AssemblyDescription("Paired local Yoga lighting companion")]',
    ('[assembly: AssemblyVersion(' + (CSharpLiteral $identity.version) + ')]'),
    ('[assembly: AssemblyFileVersion(' + (CSharpLiteral $identity.version) + ')]'),
    'namespace WoodenRobot.YogaLighting { internal static class BuildIdentity {'
)
foreach ($mapping in @(@('PackageName','packageName'), @('Publisher','publisher'), @('PackageFamilyName','packageFamilyName'),
        @('ApplicationId','applicationId'), @('Version','version'), @('DisplayName','displayName'))) {
    $generated += 'internal const string ' + $mapping[0] + ' = ' + (CSharpLiteral $identity.($mapping[1])) + ';'
}
$generated += '} }'
$generatedPath = Join-Path $output 'BuildIdentity.cs'
[System.IO.File]::WriteAllLines($generatedPath, $generated, (New-Object System.Text.UTF8Encoding $false))

# Simple ring branding generated locally; no screen or sensor data is used.
Add-Type -AssemblyName System.Drawing
foreach ($asset in @(@('StoreLogo.png', 50), @('Square150x150Logo.png', 150), @('Square44x44Logo.png', 44))) {
    $size = [int]$asset[1]
    $bitmap = New-Object System.Drawing.Bitmap $size, $size
    $graphics = [System.Drawing.Graphics]::FromImage($bitmap)
    $pen = New-Object System.Drawing.Pen ([System.Drawing.Color]::FromArgb(0, 190, 140)), ([single]($size * 0.12))
    try {
        $graphics.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
        $graphics.Clear([System.Drawing.Color]::Black)
        $graphics.DrawEllipse($pen, [single]($size * 0.2), [single]($size * 0.2), [single]($size * 0.6), [single]($size * 0.6))
        $bitmap.Save((Join-Path (Join-Path $layout 'Assets') $asset[0]), [System.Drawing.Imaging.ImageFormat]::Png)
    } finally { $pen.Dispose(); $graphics.Dispose(); $bitmap.Dispose() }
}
[System.IO.File]::WriteAllText((Join-Path (Join-Path $layout 'public') 'lighting.txt'), 'Robot Yoga Lighting extension. No network endpoint.')
$references = @(
    (Join-Path $metadata 'Windows.Devices.winmd'),
    (Join-Path $metadata 'Windows.Foundation.winmd'),
    (Join-Path $metadata 'Windows.UI.winmd'),
    (Join-Path $metadata 'Windows.ApplicationModel.winmd'),
    (Join-Path $framework 'System.Runtime.dll'),
    (Join-Path $framework 'System.Runtime.WindowsRuntime.dll'),
    (Join-Path $framework 'System.Runtime.InteropServices.WindowsRuntime.dll'),
    (Join-Path $framework 'System.Drawing.dll'),
    (Join-Path $framework 'System.Windows.Forms.dll'),
    (Join-Path $framework 'System.Web.Extensions.dll')
)
foreach ($reference in $references) {
    if (-not (Test-Path -LiteralPath $reference)) { throw 'Required installed Windows metadata is missing. Nothing installed.' }
}
$executable = Join-Path $layout 'RobotYogaLighting.exe'
$arguments = @('/nologo', '/target:winexe', '/platform:x64', '/optimize+', '/warnaserror+', "/out:$executable", "/win32manifest:$manifestPath")
$arguments += $references | ForEach-Object { "/reference:$_" }
$arguments += @($generatedPath, (Join-Path $source 'LightingPolicy.cs'), (Join-Path $source 'Program.cs'),
    (Join-Path $source 'IdentityInformation.cs'), (Join-Path $source 'StatusWindow.cs'))
& $compiler @arguments
if ($LASTEXITCODE -ne 0) { throw 'Native helper compilation failed.' }
[System.IO.File]::WriteAllText((Join-Path $layout 'RobotYogaLighting.exe.config'), '<?xml version="1.0" encoding="utf-8"?><configuration><startup><supportedRuntime version="v4.0" sku=".NETFramework,Version=v4.8" /></startup></configuration>')
$buildMetadata = [ordered]@{
    packageName = $identity.packageName; publisher = $identity.publisher; packageFamilyName = $identity.packageFamilyName
    publisherDisplayName = $identity.publisherDisplayName; displayName = $identity.displayName
    applicationId = $identity.applicationId; executable = $identity.executable; version = $identity.version
    protocolVersion = 1; executionAlias = 'RobotYogaLighting.exe'; layout = $layout; validationOnly = [bool]$ValidationOnly
}
$metadataName = if ($ValidationOnly) { 'build-metadata.validation-only.json' } else { 'build-metadata.json' }
$packagePath = $null
$packageHash = $null
if ($Package) {
    $packageName = if ($ValidationOnly) { 'RobotYogaLighting.full.validation-only.msix' } else { 'RobotYogaLighting.store-unsigned.msix' }
    $packagePath = Join-Path $output $packageName
    $freshPackage = Join-Path $output ('prepared-' + [Guid]::NewGuid().ToString('N') + '.msix')
    # Full package: every runtime asset is inside, with semantic validation on.
    & $MakeAppxPath pack /d $layout /p $freshPackage
    if ($LASTEXITCODE -ne 0) { throw 'Full MSIX preparation failed.' }
    $packageHash = (Get-FileHash -LiteralPath $freshPackage -Algorithm SHA256).Hash
    # Replace the convenient upload filename only after validation succeeds.
    # Metadata records the immutable build path and hash so a failed later build
    # cannot present new identity metadata beside an old upload artifact.
    Copy-Item -LiteralPath $freshPackage -Destination $packagePath -Force
    $buildMetadata['package'] = $freshPackage
    $buildMetadata['packageSha256'] = $packageHash
}
$buildMetadata | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $output $metadataName) -Encoding UTF8
[pscustomobject]@{
    compiled = $true; executable = $executable; packagePrepared = [bool]$Package; package = $packagePath
    packageSha256 = $packageHash
    validationOnly = [bool]$ValidationOnly; executed = $false; installed = $false; signed = $false; submitted = $false
} | ConvertTo-Json -Compress
