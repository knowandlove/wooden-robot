$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms
[pscustomobject]@{
    Remote = [System.Windows.Forms.SystemInformation]::TerminalServerSession
    Screens = @([System.Windows.Forms.Screen]::AllScreens | ForEach-Object {
        [pscustomobject]@{
            DeviceName = $_.DeviceName
            Primary = $_.Primary
            X = $_.Bounds.X
            Y = $_.Bounds.Y
            Width = $_.Bounds.Width
            Height = $_.Bounds.Height
        }
    })
} | ConvertTo-Json -Depth 3 -Compress
