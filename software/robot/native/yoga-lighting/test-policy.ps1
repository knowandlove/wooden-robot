# Hardware-free checks. Loads only LightingPolicy.cs, never Program or LampArray.
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
Add-Type -TypeDefinition (Get-Content -LiteralPath (Join-Path $PSScriptRoot 'LightingPolicy.cs') -Raw)
$policy = [WoodenRobot.YogaLighting.LightingPolicy]
$checks = 0
function Confirm([bool]$Condition, [string]$Description) {
    if (-not $Condition) { throw "Policy check failed: $Description" }
    $script:checks++
}
Confirm ($policy::MatchesRing(6127,25305,24,'Scene')) 'observed ring fingerprint'
Confirm (-not $policy::MatchesRing(6128,25305,24,'Scene')) 'reject different vendor'
Confirm (-not $policy::MatchesRing(6127,25306,24,'Scene')) 'reject different product'
Confirm (-not $policy::MatchesRing(6127,25305,23,'Scene')) 'reject different lamp count'
Confirm (-not $policy::MatchesRing(6127,25305,24,'Keyboard')) 'reject other device kind'
Confirm ($policy::LeaseActive(4999,0)) 'live lease'
Confirm (-not $policy::LeaseActive(5000,0)) 'expired lease cannot renew'
Confirm (-not $policy::LeaseActive(300000,299999)) 'lifetime cannot renew'
Confirm (-not $policy::LeaseActive(1,2)) 'future ping rejected'
foreach ($name in @('blue','amber','green','off')) {
    $id = 0; $colour = ''
    Confirm ($policy::TryColourCommand("colour 1 $name",[ref]$id,[ref]$colour)) 'fixed palette accepted'
    Confirm ($id -eq 1 -and $colour -eq $name) 'parsed fixed command'
}
foreach ($line in @('colour 0 blue','colour -1 blue','colour +1 blue','colour 01 blue','colour 2147483648 blue','colour 1 red','colour 1 Blue','colour  1 blue','colour 1 blue extra','colour 1 blue;stop',('x' * 81))) {
    $id = 0; $colour = ''
    Confirm (-not $policy::TryColourCommand($line,[ref]$id,[ref]$colour)) 'reject noncanonical command'
}
Confirm ($policy::UpdateInterval(5) -eq 200) 'rate cap exceeds device minimum'
Confirm ($policy::UpdateInterval(1000) -eq 1000) 'slower device respected'
foreach ($invalid in @(-1,[double]::NaN,[double]::PositiveInfinity,60001)) {
    $rejected = $false
    try { $null = $policy::UpdateInterval($invalid) } catch { $rejected = $true }
    Confirm $rejected 'reject invalid interval'
}
Confirm ($policy::Brightness -eq 0.20) 'brightness ceiling'
Confirm ($policy::LifetimeMs -eq 300000 -and $policy::LeaseMs -eq 5000) 'bounded lifetime constants'
[xml]$package = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'AppxManifest.xml') -Raw
[xml]$app = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'app.manifest') -Raw
Confirm ($package.Package.Identity.Name -eq $policy::PackageName) 'package name matches runtime gate'
Confirm ($app.assembly.msix.packageName -eq $package.Package.Identity.Name) 'embedded package name matches'
Confirm ($app.assembly.msix.publisher -eq $package.Package.Identity.Publisher) 'publisher matches'
Confirm ($app.assembly.msix.applicationId -eq $package.Package.Applications.Application.Id) 'application identity matches'
Confirm ($package.Package.Applications.Application.Extensions.Extension.AppExtension.Name -eq 'com.microsoft.windows.lighting') 'background lighting extension declared'
[pscustomobject]@{ policyChecksPassed=$checks; hardwareAccessed=$false; helperExecuted=$false } | ConvertTo-Json -Compress
