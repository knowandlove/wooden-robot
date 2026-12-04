# Windows hub setup

The Lenovo Yoga Mini runs the robot core, web app, and physical face on
Windows. The hub/aux-bot decision in `../../DECISIONS.md` supersedes the earlier
Pi-only deployment plan. Real GPT-Live audio is optional; camera and other hardware
controls remain simulated. The face works without an API key.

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

Open `%LOCALAPPDATA%\WoodenRobot\Robot Controls.url` for controls. The launcher
creates this private pairing shortcut, exchanges its fragment for an HttpOnly
local session cookie, and removes the fragment from the address bar. The shortcut
contains a pairing credential: do not share it, paste it in chat, or commit it.
The launcher waits for both core and web
health checks, then opens `/face` full-screen in a dedicated Edge profile. Check
that the face is upright, fills the 7-inch screen with a pure black (`#000000`)
background and no taskbar, and reacts when you insert a cartridge in the dashboard.
Voice displays a small initial disclosure and connection/end messages when enabled.

For app-only verification during Remote Desktop, use
`.\scripts\start-windows-hub.ps1 -NoKiosk`. Stop that run before starting the
physical face. Remote Desktop replaces the visible display layout; a successful
remote preview does not verify the HDMI display.

This setup binds both services to localhost. No firewall rule or admin approval
is needed. Phone/LAN access is not enabled by this launcher.

## Enable GPT-Live voice

On this PC, edit this file locally:

```text
C:\Users\jason\AppData\Local\WoodenRobot\voice.env
```

Its portable location is `%LOCALAPPDATA%\WoodenRobot\voice.env`. The file is outside
the checkout. Paste the API key after `OPENAI_API_KEY=` in that file, never in chat,
a terminal command, a browser form, or the repository. The non-secret settings are:

```dotenv
OPENAI_API_KEY=
ROBOT_VOICE_DAILY_MINUTES=20
ROBOT_VOICE_IDLE_SECONDS=30
ROBOT_VOICE_SESSION_MINUTES=5
ROBOT_VOICE_TIMEZONE=America/Phoenix
```

The server rereads the file for new sessions and budget checks; the face refreshes
availability every five seconds. No restart is needed after saving the key or
changing the daily minutes cap. The timezone determines the daily reset. Setting
the daily allowance to `0` disables new conversations.

Tap anywhere on the physical face to begin an **AI voice** conversation. The face
discloses that microphone audio goes to OpenAI. Allow Edge's microphone prompt on
`http://127.0.0.1:3000`; use Windows' default microphone and speaker, and check their
selection and levels in **Settings → System → Sound**. A denied permission or
unavailable audio device leaves voice stopped. No session opens until a tap, and
there is no automatic voice reconnect. Tap again to end, or mute in robot controls.

The server creates `gpt-live-1.1` using `POST /v1/live/sessions`. The browser uses
WebRTC for audio and the server keeps authenticated control of session closure.
No API key enters the page. This feature is enabled by the paired Windows launcher;
a normal `npm run dev`/`npm start` remains a simulator with voice disabled.

Listening, thinking, and speaking animate the eyes. The conversation closes after
**30 seconds of quiet**, measured from actual microphone input and audible output,
rather than transcript events. It also closes on mute, page hiding/navigation, or
lost connection. A **5-minute reservation** limits each conversation; the server
starts closing ten seconds before that limit to allow confirmation. The default
daily cap is **20 session minutes**. A started provider session has a **15-second
minimum charge**, so brief taps still consume allowance. Paid standby is never kept
open all day.

The local ledger, `%LOCALAPPDATA%\WoodenRobot\data\voice-usage.json`, reserves
session minutes before contacting OpenAI and refunds unused time only when usage
and closure are confirmed. An uncertain provider result keeps the reservation and
disables new voice sessions until the provider session and usage are reconciled.
Preserve the ledger; deleting it resets accounting and bypasses the guard. This
guard is not a guaranteed dollar cap: provider charges, lost-response edge cases,
and any other applications using the same API account need separate accounting.
An unsupported tool/delegation request closes the session; no extra backend model
or tool is invoked in this version.

The app does not save microphone recordings or voice transcripts, and requests
provider session storage off. The API key and pairing shortcut should remain
private to this Windows account. Keep Smart App Control enabled; report any
specific blocked file instead of changing security settings.

Jason confirmed audible GPT-Live replies on the physical Yoga on 4 Dec 2026,
after the Chromium playback fix. Microphone permission, live provider connection,
browser input/output activity, confirmed session closure and usage accounting were
verified. The successful session ended on unsupported backend delegation; it does
not independently verify the physical quiet trigger. The 30-second quiet timeout
and tap-to-end cleanup pass automated tests. Repeat the physical audio/quiet check
after changing browser or sound-device configuration.

For silent replies, authenticated `/api/voice/status` includes temporary audio
diagnostics: browser connection/playback state, received byte/energy counters,
whether input/output activity was detected, and the session's stop reason.
These values contain no audio, transcripts, device IDs or credentials and are
not saved to disk. Provider activity flags alone do not prove audible speech;
compare them with the browser's output activity and the physical speaker check.
Chromium can report zero received energy while the muted WebRTC playback driver
feeds audible Web Audio output; `hadOutput` is the relevant local signal.

## Separate OpenAI project for the robot

Jason requested a separate project and key so the robot's monthly limit applies
to its own work. In the [OpenAI dashboard](https://platform.openai.com/settings/):

1. Create a project named **Wooden Robot**, then select it.
2. In this project's **Limits**, set **$40/month** and turn on **Enforce a hard
   limit**. This suggested ceiling covers 31 days at $1/day voice plus the approved
   $0.25/day reasoning allowance. Optional alerts at $20 and $30 provide notice.
3. Under this project's **Members**, create a service account called **yoga-hub**.
   Its key belongs to this project. Enable `gpt-live-1.1` model access; the bounded
   reasoning increment initially uses `gpt-6-luna` when explicitly enabled.
4. Replace only `OPENAI_API_KEY=` in
   `C:\Users\jason\AppData\Local\WoodenRobot\voice.env` with this new key. Do not
   paste it into chat, commands or Git. No admin API key is needed. Do not revoke
   an old shared key that other work still uses.

Project spend enforcement affects that project; organization limits and shared
credit balance still apply across projects. Enforcement can lag slightly, and
alerts alone do not stop requests. Keep the existing 20-minute application guard
and the approved separate reasoning guard as well. Account setup and the new key
have not been verified by writing these instructions.
[Project setup](https://help.openai.com/en/articles/9186755-managing-projects-in-the-api-platform),
[spend limits](https://developers.openai.com/api/docs/guides/spend-limits)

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
npm.cmd run test:voice-browser
npm.cmd run test:local-access
```

Launcher tests verify display selection and that both production listeners close
after normal shutdown and forced termination of their parent. Browser tests use
temporary data; the separate voice browser suite mocks every API and audio device
and starts no core. Set `CHROMIUM_PATH` to the installed Edge executable if needed.
Physical display placement and a real login still need the
local-desktop check above.
