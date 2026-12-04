param(
    [Parameter(Mandatory = $true)][string]$BrowserPath,
    [Parameter(Mandatory = $true)][string]$ProfilePath
)
$ErrorActionPreference = 'Stop'
$profile = [regex]::Escape($ProfilePath)
# Chromium accepts the whole argument quoted, just the value quoted, or no quotes.
# Match the complete value; another profile sharing this prefix is unrelated.
$argument = '(?:^|\s)(?:"--user-data-dir=' + $profile + '"|--user-data-dir="' + $profile + '"|--user-data-dir=' + $profile + ')(?=\s|$)'
$matching = @(Get-CimInstance Win32_Process -Filter "Name='msedge.exe'" | Where-Object {
    $_.ExecutablePath -eq $BrowserPath -and
    $_.CommandLine -match $argument -and
    $_.CommandLine -notmatch '(?:^|\s)--type='
} | ForEach-Object {
    [pscustomobject]@{
        pid = [int]$_.ProcessId
        parentPid = [int]$_.ParentProcessId
        created = $_.CreationDate.ToUniversalTime().ToString('o')
    }
})
ConvertTo-Json -InputObject $matching -Compress
