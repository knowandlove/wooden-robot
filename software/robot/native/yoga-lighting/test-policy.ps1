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
Confirm ($policy::MatchesIdentity('app','CN=publisher','app_family','app','CN=publisher','app_family')) 'exact identity accepted'
Confirm (-not $policy::MatchesIdentity('app','CN=publisher','app_family','app.attacker','CN=publisher','app_family')) 'package prefix rejected'
Confirm (-not $policy::MatchesIdentity('app','CN=publisher','app_family','app','CN=other','app_family')) 'different publisher rejected'
Confirm (-not $policy::MatchesIdentity('app','CN=publisher','app_family','app','CN=publisher','app_other')) 'different family rejected'
Confirm (-not $policy::MatchesIdentity('app','CN=publisher','app_family','App','CN=publisher','app_family')) 'noncanonical identity rejected'
Confirm (-not $policy::MatchesIdentity('','','','','','')) 'empty identity rejected'
[xml]$package = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'AppxManifest.xml') -Raw
[xml]$app = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'app.manifest') -Raw
$identity = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'store-identity.json') -Raw | ConvertFrom-Json
Confirm ($package.Package.Identity.ProcessorArchitecture -eq 'x64') 'native architecture declared'
Confirm ($null -eq $app.SelectSingleNode('//*[local-name()="msix"]')) 'no sparse executable identity'
Confirm ($null -eq $package.SelectSingleNode('//*[local-name()="AllowExternalContent"]')) 'full package only'
Confirm ($package.Package.Applications.Application.GetAttribute('RuntimeBehavior','http://schemas.microsoft.com/appx/manifest/uap/windows10/10') -eq 'packagedClassicApp') 'full classic app runtime'
Confirm ($package.Package.Applications.Application.Id -eq $identity.applicationId) 'fixed application ID'
Confirm ($package.Package.Applications.Application.Executable -eq $identity.executable) 'fixed executable'
Confirm ($package.SelectSingleNode('//*[local-name()="AppExtension"]').Name -eq 'com.microsoft.windows.lighting') 'background lighting extension declared'
Confirm ($package.SelectSingleNode('//*[local-name()="ExecutionAlias"]').Alias -eq $identity.executable) 'fixed execution alias'
Confirm ($package.SelectSingleNode('//*[local-name()="AppExecutionAlias"]').GetAttribute('Subsystem','http://schemas.microsoft.com/appx/manifest/uap/windows10/10') -eq 'console') 'alias supports redirected console streams'
Confirm ($package.SelectNodes('//*[local-name()="Capability"]').Count -eq 1 -and $package.SelectSingleNode('//*[local-name()="Capability"]').Name -eq 'runFullTrust') 'only necessary desktop restricted capability'
Confirm ($package.Package.Applications.Application.VisualElements.GetAttribute('AppListEntry') -ne 'none') 'visible Start entry'
Confirm ($identity.packageFamilyName.StartsWith($identity.packageName + '_',[StringComparison]::Ordinal)) 'public package family belongs to configured name'
[pscustomobject]@{ policyChecksPassed=$checks; hardwareAccessed=$false; helperExecuted=$false } | ConvertTo-Json -Compress
