# Read-only capability inventory. Never print live presence or motion readings.
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Devices.Enumeration.DeviceInformation, Windows.Devices.Enumeration, ContentType=WindowsRuntime]
$null = [Windows.Devices.Enumeration.DeviceInformationCollection, Windows.Devices.Enumeration, ContentType=WindowsRuntime]
$api = [Windows.Foundation.Metadata.ApiInformation, Windows.Foundation, ContentType=WindowsRuntime]

function Await-WinRT($Operation, [Type]$ResultType) {
    $method = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
        $_.Name -eq 'AsTask' -and $_.IsGenericMethod -and
        $_.GetGenericArguments().Count -eq 1 -and $_.GetParameters().Count -eq 1 -and
        $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
    } | Select-Object -First 1
    $task = $method.MakeGenericMethod($ResultType).Invoke($null, @($Operation))
    if (-not $task.Wait(10000)) { throw 'Windows device enumeration timed out.' }
    return $task.Result
}
function Find-Devices([string]$Selector) {
    return @(Await-WinRT ([Windows.Devices.Enumeration.DeviceInformation]::FindAllAsync($Selector)) ([Windows.Devices.Enumeration.DeviceInformationCollection]))
}
function Safe-Error($Record) {
    # No raw native messages: those may contain identifying device paths.
    return @{ error = $Record.Exception.GetType().Name; hresult = $Record.Exception.HResult }
}
$result = [ordered]@{ platform = 'Windows'; readOnly = $true }
try {
    $type = [Windows.Devices.Sensors.HumanPresenceSensor, Windows.Devices.Sensors, ContentType=WindowsRuntime]
    $devices = Find-Devices ($type::GetDeviceSelector())
    $result.presence = @{ api = $true; deviceCount = $devices.Count }
    try {
        $capability = [Windows.Security.Authorization.AppCapabilityAccess.AppCapability, Windows.Security.Authorization.AppCapabilityAccess, ContentType=WindowsRuntime]::Create('humanPresence')
        $result.presence.access = [string]$capability.CheckAccess()
    } catch { $result.presence.accessCheck = Safe-Error $_ }
} catch { $result.presence = Safe-Error $_ }
try {
    $type = [Windows.Devices.Sensors.Accelerometer, Windows.Devices.Sensors, ContentType=WindowsRuntime]
    $sensor = $type::GetDefault()
    $result.accelerometer = @{ api = $true; available = ($null -ne $sensor) }
    if ($null -ne $sensor) {
        $result.accelerometer.minimumReportIntervalMs = $sensor.MinimumReportInterval
        $result.accelerometer.currentReportIntervalMs = $sensor.ReportInterval
        $result.accelerometer.shakenEventDeclared = $api::IsEventPresent('Windows.Devices.Sensors.Accelerometer', 'Shaken')
    }
} catch { $result.accelerometer = Safe-Error $_ }
try {
    $type = [Windows.Devices.Lights.LampArray, Windows.Devices.Lights, ContentType=WindowsRuntime]
    $devices = Find-Devices ($type::GetDeviceSelector())
    $result.lighting = @{ api = $true; deviceCount = $devices.Count }
} catch { $result.lighting = Safe-Error $_ }
try {
    $sensor = [Windows.Devices.Sensors.SimpleOrientationSensor, Windows.Devices.Sensors, ContentType=WindowsRuntime]::GetDefault()
    $result.orientation = @{ available = ($null -ne $sensor) }
} catch { $result.orientation = Safe-Error $_ }
$result | ConvertTo-Json -Depth 5 -Compress
