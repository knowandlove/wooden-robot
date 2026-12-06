# Private child of the paired, loopback-only Yoga demo. Never run in a terminal:
# stdout contains live sensor readings and must be an in-memory Node pipe.
# No sensor recordings, network, permission prompts, report-interval writes or
# light control. Add-Type may use temporary compiler files containing code only.
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [ValidateRange(1, 2147483647)]
    [int]$ParentProcessId,
    [ValidateRange(1, 300)]
    [int]$DurationSeconds = 300
)

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$WarningPreference = 'SilentlyContinue'
$InformationPreference = 'SilentlyContinue'
Set-StrictMode -Version Latest

# Refuse accidental interactive use. The parent also discards stderr and never
# copies this pipe into logs, model context, the robot event bus, or telemetry.
if (-not [Console]::IsOutputRedirected) { exit 2 }

$clock = [Diagnostics.Stopwatch]::StartNew()
$shakeCounter = $null
$parentProcess = $null
$presenceSensor = $null
$accelerometer = $null
$presenceCapability = $null

function Write-Frame($Frame) {
    $line = ConvertTo-Json -InputObject $Frame -Depth 5 -Compress
    if ($line.Length -gt 4096) { throw 'frame-limit' }
    [Console]::Out.WriteLine($line)
    [Console]::Out.Flush()
}

function Await-WinRT($Operation, [Type]$ResultType) {
    $method = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
        $_.Name -eq 'AsTask' -and $_.IsGenericMethod -and
        $_.GetGenericArguments().Count -eq 1 -and $_.GetParameters().Count -eq 1 -and
        $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
    } | Select-Object -First 1
    $task = $method.MakeGenericMethod($ResultType).Invoke($null, @($Operation))
    if (-not $task.Wait(4000)) { throw 'device-timeout' }
    return $task.Result
}

function Find-Devices([string]$Selector) {
    return @(Await-WinRT ([Windows.Devices.Enumeration.DeviceInformation]::FindAllAsync($Selector)) ([Windows.Devices.Enumeration.DeviceInformationCollection]))
}

function Get-ReadingAge($Timestamp) {
    try {
        $age = ([DateTimeOffset]::UtcNow - [DateTimeOffset]$Timestamp).TotalMilliseconds
        # A future/invalid native timestamp must not be labelled a fresh reading.
        if ([double]::IsNaN($age) -or [double]::IsInfinity($age) -or $age -lt -1000) { return $null }
        return [long][Math]::Min(300001, [Math]::Max(0, $age))
    } catch { return $null }
}

function Empty-Presence([string]$Reason) {
    return @{ state = 'Unknown'; distanceMm = $null; ageMs = $null; stale = $true; reason = $Reason }
}

function Empty-Acceleration([string]$Reason) {
    return @{ x = $null; y = $null; z = $null; ageMs = $null; stale = $true; reason = $Reason }
}

try {
    # Keeping this Process instance prevents a recycled PID from extending the
    # worker's lifetime after its owner exits. Node also kills it on lease loss.
    $parentProcess = [Diagnostics.Process]::GetProcessById($ParentProcessId)
    if ($parentProcess.HasExited) { exit 0 }
    Add-Type -AssemblyName System.Runtime.WindowsRuntime
    $null = [Windows.Devices.Enumeration.DeviceInformation, Windows.Devices.Enumeration, ContentType=WindowsRuntime]
    $null = [Windows.Devices.Enumeration.DeviceInformationCollection, Windows.Devices.Enumeration, ContentType=WindowsRuntime]
    $api = [Windows.Foundation.Metadata.ApiInformation, Windows.Foundation, ContentType=WindowsRuntime]

    $capabilities = @{
        type = 'capabilities'; version = 1
        presence = @{ available = $false; access = 'Unknown'; reason = 'api-unavailable' }
        accelerometer = @{
            available = $false; minimumReportIntervalMs = $null; currentReportIntervalMs = $null
            shakenSubscribed = $false; shakenReason = 'sensor-unavailable'; reason = 'api-unavailable'
        }
        lighting = @{ available = $false; deviceCount = 0; reason = 'api-unavailable' }
    }

    $presenceStage = 'api-check'
    try {
        if ($api::IsTypePresent('Windows.Devices.Sensors.HumanPresenceSensor')) {
            $presenceType = [Windows.Devices.Sensors.HumanPresenceSensor, Windows.Devices.Sensors, ContentType=WindowsRuntime]
            $presenceStage = 'access-check'
            $presenceCapability = [Windows.Security.Authorization.AppCapabilityAccess.AppCapability, Windows.Security.Authorization.AppCapabilityAccess, ContentType=WindowsRuntime]::Create('humanPresence')
            $access = [string]$presenceCapability.CheckAccess()
            $capabilities.presence.access = $access
            $capabilities.presence.reason = 'access-denied'
            if ($access -eq 'Allowed') {
                $presenceStage = 'device-enumeration'
                $devices = @(Find-Devices ($presenceType::GetDeviceSelector()))
                $capabilities.presence.reason = 'no-device'
                if ($devices.Count -gt 0) {
                    $presenceStage = 'sensor-open'
                    $presenceSensor = Await-WinRT ($presenceType::FromIdAsync($devices[0].Id)) $presenceType
                    if ($null -ne $presenceSensor) {
                        $presenceStage = 'capability-read'
                        $capabilities.presence.available = $true
                        $capabilities.presence.reason = $null
                        $capabilities.presence.isPresenceSupported = [bool]$presenceSensor.IsPresenceSupported
                        $capabilities.presence.isEngagementSupported = [bool]$presenceSensor.IsEngagementSupported
                        $capabilities.presence.minimumDistanceMm = $presenceSensor.MinDetectableDistanceInMillimeters
                        $capabilities.presence.maximumDistanceMm = $presenceSensor.MaxDetectableDistanceInMillimeters
                    }
                }
            }
        }
    } catch {
        $capabilities.presence.reason = 'initialization-failed'
        # Diagnostic metadata only: never copy exception messages or device IDs.
        $failure = $_.Exception
        for ($depth = 0; $depth -lt 3 -and $null -ne $failure.InnerException; $depth++) { $failure = $failure.InnerException }
        $capabilities.presence.failureStage = $presenceStage
        $capabilities.presence.failureType = $failure.GetType().Name
        $capabilities.presence.failureHresult = $failure.HResult
        $capabilities.presence.timedOut = ($_.FullyQualifiedErrorId -eq 'device-timeout')
    }

    try {
        if ($api::IsTypePresent('Windows.Devices.Sensors.Accelerometer')) {
            $accelerometer = [Windows.Devices.Sensors.Accelerometer, Windows.Devices.Sensors, ContentType=WindowsRuntime]::GetDefault()
            $capabilities.accelerometer.reason = 'no-device'
            if ($null -ne $accelerometer) {
                $capabilities.accelerometer.available = $true
                $capabilities.accelerometer.reason = $null
                $capabilities.accelerometer.minimumReportIntervalMs = $accelerometer.MinimumReportInterval
                $capabilities.accelerometer.currentReportIntervalMs = $accelerometer.ReportInterval
                $capabilities.accelerometer.shakenReason = 'event-unavailable'
                if ($api::IsEventPresent('Windows.Devices.Sensors.Accelerometer', 'Shaken')) {
                    try {
                        # Use ordinary C# WinRT event syntax: PS5.1's event
                        # adapter refuses WinRT. Only existing OS/.NET metadata
                        # is referenced; no SDK, download or policy bypass.
                        $capabilities.accelerometer.shakenReason = 'event-bridge-unavailable'
                        $runtimeDirectory = [Runtime.InteropServices.RuntimeEnvironment]::GetRuntimeDirectory()
                        $metadataDirectory = Join-Path $env:SystemRoot 'System32\WinMetadata'
                        $references = @(
                            (Join-Path $metadataDirectory 'Windows.Devices.winmd'),
                            (Join-Path $metadataDirectory 'Windows.Foundation.winmd'),
                            (Join-Path $runtimeDirectory 'System.Runtime.dll'),
                            (Join-Path $runtimeDirectory 'System.Runtime.WindowsRuntime.dll'),
                            (Join-Path $runtimeDirectory 'System.Runtime.InteropServices.WindowsRuntime.dll')
                        )
                        # WinMD files are compiler metadata, not ordinary .NET
                        # assemblies. -ReferencedAssemblies tries to load them
                        # first and fails with 0x80131047 in Windows PowerShell.
                        $compilerParameters = New-Object System.CodeDom.Compiler.CompilerParameters
                        $compilerParameters.GenerateInMemory = $true
                        $compilerParameters.ReferencedAssemblies.AddRange([string[]]$references)
                        $bridgeSource = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'yoga-shaken.cs') -Raw
                        Add-Type -TypeDefinition $bridgeSource -CompilerParameters $compilerParameters
                        $capabilities.accelerometer.shakenReason = 'event-subscription-unavailable'
                        $shakeCounter = [YogaShakeBridge]::new($accelerometer)
                        # Subscription success does not prove that this driver
                        # emits a shake event, nor that a case tap triggers it.
                        $capabilities.accelerometer.shakenSubscribed = $true
                        $capabilities.accelerometer.shakenReason = $null
                    } catch { }
                }
            }
        }
    } catch { $capabilities.accelerometer.reason = 'initialization-failed' }

    try {
        if ($api::IsTypePresent('Windows.Devices.Lights.LampArray')) {
            $lampType = [Windows.Devices.Lights.LampArray, Windows.Devices.Lights, ContentType=WindowsRuntime]
            $lamps = @(Find-Devices ($lampType::GetDeviceSelector()))
            $capabilities.lighting.deviceCount = [Math]::Min(100, $lamps.Count)
            $capabilities.lighting.reason = 'no-device'
            if ($lamps.Count -gt 0) { $capabilities.lighting.reason = 'control-not-enabled' }
            # Intentionally never acquire a LampArray or change colors/settings.
        }
    } catch { $capabilities.lighting.reason = 'enumeration-failed' }

    Write-Frame $capabilities
    $shakeCount = 0
    $acceleration = Empty-Acceleration 'no-reading'
    $nextSnapshotMs = $clock.ElapsedMilliseconds
    $nextAccelerationMs = $clock.ElapsedMilliseconds

    while ($clock.ElapsedMilliseconds -lt ($DurationSeconds * 1000)) {
        if ($parentProcess.HasExited) { break }

        # Read at most 10 times/second without changing the driver's existing
        # interval. This is observation frequency, not a hardware sample-rate claim.
        if ($clock.ElapsedMilliseconds -ge $nextAccelerationMs) {
            $nextAccelerationMs = $clock.ElapsedMilliseconds + 100
            $acceleration = Empty-Acceleration 'sensor-unavailable'
            if ($null -ne $accelerometer) {
                try {
                    $reading = $accelerometer.GetCurrentReading()
                    $acceleration = Empty-Acceleration 'no-reading'
                    if ($null -ne $reading) {
                        $values = @([double]$reading.AccelerationX, [double]$reading.AccelerationY, [double]$reading.AccelerationZ)
                        foreach ($value in $values) {
                            if ([double]::IsNaN($value) -or [double]::IsInfinity($value) -or [Math]::Abs($value) -gt 1000) { throw 'invalid-reading' }
                        }
                        $age = Get-ReadingAge $reading.Timestamp
                        $stale = ($null -eq $age -or $age -gt 3000)
                        $reason = $null
                        if ($stale) { $reason = 'stale-reading' }
                        $acceleration = @{
                            x = [Math]::Round($values[0], 4); y = [Math]::Round($values[1], 4); z = [Math]::Round($values[2], 4)
                            ageMs = $age; stale = $stale; reason = $reason
                        }
                    }
                } catch { $acceleration = Empty-Acceleration 'read-failed' }
            }
        }

        if ($clock.ElapsedMilliseconds -ge $nextSnapshotMs) {
            $nextSnapshotMs = $clock.ElapsedMilliseconds + 1000
            $presence = Empty-Presence 'sensor-unavailable'
            if ($null -ne $presenceSensor -and $null -ne $presenceCapability) {
                try {
                    # Revocation clears the snapshot immediately; no cached
                    # presence or distance is sent after access is withdrawn.
                    if ([string]$presenceCapability.CheckAccess() -ne 'Allowed') {
                        $presence = Empty-Presence 'access-denied'
                    } else {
                        $reading = $presenceSensor.GetCurrentReading()
                        $presence = Empty-Presence 'no-reading'
                        if ($null -ne $reading) {
                            $state = [string]$reading.Presence
                            if ($state -notin @('Unknown', 'Present', 'NotPresent')) { $state = 'Unknown' }
                            $distance = $null
                            if ($null -ne $reading.DistanceInMillimeters) { $distance = [uint32]$reading.DistanceInMillimeters }
                            $age = Get-ReadingAge $reading.Timestamp
                            $stale = ($null -eq $age -or $age -gt 3000)
                            $reason = $null
                            if ($stale) { $reason = 'stale-reading' }
                            # A significant-change sensor can retain an old
                            # timestamp while stable. Expose its age, not a claim
                            # that an old Present/NotPresent report is live.
                            $presence = @{ state = $state; distanceMm = $distance; ageMs = $age; stale = $stale; reason = $reason }
                        }
                    }
                } catch { $presence = Empty-Presence 'read-failed' }
            }
            if ($null -ne $shakeCounter) { $shakeCount = [Math]::Min(1000000, $shakeCounter.Count) }
            Write-Frame @{
                type = 'snapshot'; version = 1; elapsedMs = $clock.ElapsedMilliseconds
                presence = $presence; accelerometer = $acceleration
                shaken = @{ count = $shakeCount; lastAgeMs = $null }
            }
        }
        Start-Sleep -Milliseconds 25
    }
} catch {
    # No exception messages or native device identifiers leave this worker.
    try { Write-Frame @{ type = 'error'; version = 1; reason = 'worker-failed' } } catch { }
} finally {
    if ($null -ne $shakeCounter) { try { $shakeCounter.Dispose() } catch { } }
    $shakeCounter = $null
    $presenceSensor = $null
    $accelerometer = $null
    $presenceCapability = $null
    if ($null -ne $parentProcess) { $parentProcess.Dispose() }
}
