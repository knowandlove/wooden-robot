# Windows hub setup

The Lenovo Yoga Mini runs the simulator core, web app, and physical face on
Windows. The hub/aux-bot decision in `../../DECISIONS.md` supersedes the earlier
Pi-only deployment plan. USB device mapping and real audio/camera integration
remain separate work; this setup needs no passwords or API keys.

## Check before installing

Use the existing PowerShell 7 (`pwsh`) host for these commands, with its normal
execution policy, rather than opening Windows PowerShell 5.1:

```powershell
& "$env:USERPROFILE\.cache\codex-runtimes\codex-primary-runtime\dependencies\native\powershell\pwsh.exe" -NoProfile
```

That is the already installed Microsoft-signed host on this PC. If its path no
longer exists, check the installed host before continuing; do not change policy.
In that PowerShell 7 window:

```powershell
git --version
node --version
npm.cmd --version
```

Node must be at least 22.13. Edge is used from its existing Windows installation.
The PowerShell host must already permit local scripts under its normal policy.
If a prerequisite is missing, report it before installing it. Do not disable
Smart App Control, change execution policy, unblock files, or run as administrator
to force a blocked component through. A security block needs its exact event and
file identified first; request a trusted, signed version from its publisher.

## Build and try by hand

From `software/robot` in the checkout:

```powershell
npm.cmd ci
npm.cmd run build
.\scripts\windows-displays.ps1
```

Use the **physical PC desktop**, not Remote Desktop. In Windows **Settings →
System → Display**, extend the desktop to the face display and set that display
to **1024 × 600**, landscape, **100% scale**. The launcher requires exactly one
display with those bounds and will wait if it is absent or ambiguous. It does not
silently put the face on another monitor or change your Windows display settings.

```powershell
.\scripts\start-windows-hub.ps1
```

Open `http://127.0.0.1:3000` for controls. The launcher waits for both core and web
health checks, then opens `/face` full-screen in a dedicated Edge profile. Check
that the face is upright, fills the 7-inch screen without a taskbar or status
labels, and reacts when you insert a cartridge in the dashboard.

For app-only verification during Remote Desktop, use
`.\scripts\start-windows-hub.ps1 -NoKiosk`. Stop that run before starting the
physical face. Remote Desktop replaces the visible display layout; a successful
remote preview does not verify the HDMI display.

This setup binds both services to localhost. No firewall rule or admin approval
is needed. Phone/LAN access is not enabled by this launcher.

## Enable login startup after the manual check

Only after the physical face works, run the following. Registration can be done
from the local desktop or Remote Desktop after that manual check; the launcher
still waits for the physical local display before opening the kiosk.

```powershell
.\scripts\install-windows-startup.ps1 -ManualRunVerified
```

This creates **Wooden Robot Hub.lnk** in your own Startup folder. It pins the
current Node and PowerShell paths, starts after this account signs in, and uses the same tested
launcher. It does not configure Windows autologin or start before login. No
administrator rights or stored credentials are required. Verify once by signing
out and back in when ready; this closes your other apps, so do it yourself.

The supervisor restarts the app after an unexpected exit and retries the face
when the display becomes available. The face's screen wake lock asks Windows to
keep its display awake while visible; Windows policy can still deny this.

## Stop, remove, and update

```powershell
# Stop only this managed app and its dedicated kiosk:
.\scripts\start-windows-hub.ps1 -Stop

# Remove automatic startup; preserve app data:
.\scripts\install-windows-startup.ps1 -Remove
```

Alt+F4 closes the face temporarily; the supervisor reopens it. Use `-Stop` to keep
it closed. Personal Edge windows are not targeted.

Data, the dedicated Edge profile, and logs live in
`%LOCALAPPDATA%\WoodenRobot`, outside Git. Read `hub.log`,
`launcher.stdout.log`, and `launcher.stderr.log` when diagnosing startup. Keep the
checkout, Node, and PowerShell installations at the same paths. Before updating, stop the hub,
pull/review the intended branch without discarding local changes, then rerun
`npm.cmd ci` and `npm.cmd run build`, and start it again. Rerun the startup
installer if the checkout, Node, or PowerShell path moves. On this PC, Windows
PowerShell 5.1 defaults to `Restricted`, while the existing Microsoft-signed
PowerShell 7 bundled with Codex allows local scripts under `RemoteSigned`. Use
that permitted host with its current policy; no execution-policy override is
included. Its path is pinned in the shortcut, so check startup again after a Codex
runtime update. `ROBOT_POWERSHELL` passes the selected executable to the monitor
probe; it is a path, not a credential.

If the supervisor was forcibly terminated but its dedicated Edge window survived,
the next launch refuses that existing profile and reports its PID. Close the robot
face with Alt+F4, then start again. The launcher will not kill an existing browser
whose process it did not launch.

## Validation

```powershell
npm.cmd test
npm.cmd run build
node --test scripts/windows-hub.test.mjs
npm.cmd run test:browser
```

Launcher tests verify display selection and that both production listeners close
after normal shutdown and forced termination of their parent. Browser tests use
temporary data. Physical display placement and a real login still need the
local-desktop check above.
