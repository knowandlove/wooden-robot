# Certification draft — not ready to submit

The text below describes prepared source, not a verified installed Store build.
Package validation cannot prove background light ownership or physical colours.
Smart App Control remains on; no test certificate, Developer Mode or security bypass
is authorized. The unsigned executable's no-argument status/help window was launched
as the normal user and inspected at 640 × 422, maximized at 1024 × 552, and on the
larger Remote Desktop display at 2560 × 1392. It reported the expected missing installed
identity, touched no hardware, and closed normally.
No matching helper Code Integrity event 3077 or 3033 was found in the 40-minute check;
there is no evidence that SAC blocked this launch. A signed, installed runtime test
remains open.

The genuine capture is `software/robot/build/yoga-lighting/status-window-large.png`
(not committed), 2560 × 1392 pixels and 225,892 bytes. The original JPEG capture was
re-encoded as PNG without resizing, overlays or fabricated content. Its SHA-256 is
`9CB812DDEC2D9A92CE0E6ACF1A7191ACABB5F1272A3E1FC37746E3A13866AF72`.
This meets the Store's PNG/dimension requirements and is available for review, not
uploaded. Suggested caption: **Status and requirements before installation.** It
accurately shows the missing installed identity; replace it with an installed capture
if Microsoft requires one. The older small JPEG preview is not the submission asset.
A screenshot does not establish signed-package operation.
[Microsoft screenshot requirements](https://learn.microsoft.com/en-us/windows/apps/publish/publish-your-app/msix/screenshots-and-images).

The executable's `--identity` path also ran with a minimal environment and redirected
stdout, exited with code 0, and returned protocol 1 plus the expected public metadata
and `hasPackageIdentity=false`. This verifies the identity diagnostic only; it does
not prove package-specific alias activation or installed lighting operation.

Partner Center Properties and Pricing & availability are saved as complete. Properties
declare Utilities & tools, no personal-information collection, public repository/support
links and no OneDrive app-data backup. The age questionnaire's sections are filled, but
**Preview ratings** has not been clicked and no rating has been generated or saved.
The IARC publisher-name/email disclosure and any terms await Jason's approval. No package
or screenshot has been uploaded, and no certification submission has been sent.

## Restricted capability justification: runFullTrust

This is a packaged Windows desktop companion running at the signed-in user's medium
integrity level. It uses Windows.Devices.Lights.LampArray to control a supported Lenovo
Yoga ring while the user's paired local robot page is in the foreground. The package
declares the com.microsoft.windows.lighting extension for supported background control.
The desktop process communicates with the local robot server through private redirected
process pipes and monitors the parent process and a short heartbeat lease. It does not
request elevation, install a service or driver, modify security settings, or use private
device protocols. runFullTrust is required for this packaged desktop process; it is not
a request for administrator access.

[Desktop capability requirements](https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/app-capability-declarations)
and [background lighting requirements](https://learn.microsoft.com/en-us/windows/apps/develop/devices-sensors/lighting-dynamic-lamparray).

## Notes for certification — initial text

This is a companion for the separate local Wooden Robot application. Normal Start-menu
launch opens a visible status/help window without a login or hardware control. The
lighting feature requires the Lenovo Yoga Mini i Gen 11 (01IPH11) 24-light ring, Windows
Dynamic Lighting and the separately paired local robot page. It is not a general RGB
controller. No external account, cloud endpoint or API key is used by this package.

On a Windows 11 x64 review PC, launch the installed app from Start. Check that the
window opens, reports package status and describes the companion/hardware requirements;
close it normally. This path does not acquire a light or alter system settings. A
generic PC cannot verify the Yoga ring's physical output, and this help window is not
a substitute for testing the lighting feature.

## Isolated reviewer companion — prepared instructions, not executed

Use the public [reviewed source archive](https://codeload.github.com/knowandlove/wooden-robot/zip/014ef6f88490aa4dea66a394f5ceff37eebb7c70)
from commit `014ef6f88490aa4dea66a394f5ceff37eebb7c70`, including the lockfile and
`native/yoga-lighting/store-identity.json`. The archive was retrieved without
credentials: 341,063 bytes, SHA-256
`D94684A61B6134735377A8BC19DF7B299F44CEC80D4F56F5DFF8DEBECB91EC35`.
Later documentation-only updates do not change that reviewed implementation.
Do not provide Jason's private hub credentials, pairing tokens, environment files
or remote access.

Use a separate Windows 11 x64 review PC with Node.js 22.13.0 or newer and Google Chrome.
Dependency setup downloads npm packages; the subsequent lighting lab binds only to
127.0.0.1. The lab needs no robot core, voice key, cloud account or household data.
In the archive's `software/robot` directory, run these separate PowerShell commands:

```powershell
$env:NEXT_TELEMETRY_DISABLED = '1'
npm.cmd ci
npm.cmd run build
node scripts/yoga-demo.mjs --allow-lighting
```

Do not add `--allow-local-script`; presence/motion observation is outside this review.
Port 3100 must be free. Chrome opens the local page with a fresh random pairing token
held locally; no manual token copying is needed. Choose **Start light test**, then
Blue, Amber, Green and Off. The launcher resolves the installed package-specific alias
after verifying its identity; it does not launch an unsigned EXE from the source tree.

The ring must be the sole Windows lighting device and match vendor 6127, product 25305,
24 lamps and Scene kind. On compatible Yoga hardware with Windows granting this app
lighting ownership, verify the physical colours, 20% cap, Stop, page hide/close,
five-minute limit and release back to Windows. Stop the lab with Ctrl+C. Its heartbeat
lease also ends worker control within five seconds if the parent stops responding.
Record actual results. An API acknowledgement is not physical verification. Without
the ring, verify an unavailable/unsupported result rather than expecting colours.

The launcher accepts an already installed, healthy package reporting a Store, Developer
or Enterprise signature kind, provided its publisher, name, package family, architecture,
version and manifest match the reviewed identity. Windows and Smart App Control remain
the execution trust authorities. This permits normal Microsoft review installations
without assuming their signature kind in advance. It does not authorize installing a
self-signed certificate, enabling Developer Mode or sideloading on Jason's PC.

The expected package version is pinned to `1.0.0.0`. Any later Store version needs a
coordinated update to the robot's `store-identity.json`; a version mismatch disables
lighting. Independently updating the Store helper is not yet a supported release flow.
Alias activation, inherited pipes and runtime package identity still require proof
with the signed installed package. These instructions are not a completed runtime test.

Store policy requires a testable product and a clear requirements message on unsupported
hardware. The present status window does not detect hardware; confirm the initial
requirements/diagnostic experience meets that policy before submitting. A status-only
window may be insufficient. Seek Microsoft's review guidance if the required setup
cannot be supplied; approval is not guaranteed.
[Policies 10.3 and 10.4](https://learn.microsoft.com/en-us/windows/apps/publish/store-policies).

Microsoft recommends Windows App Certification Kit testing before submission. No WACK
pass or installed-helper test is claimed here. Record any SAC restriction honestly;
do not use Store submission as a claim that untested code already works. Certification
and Store signing occur in Microsoft's review/publishing process and are not instant.
[Certification process](https://learn.microsoft.com/en-us/windows/apps/publish/publish-your-app/msix/app-certification-process),
[notes for reviewers](https://learn.microsoft.com/en-us/windows/apps/publish/publish-your-app/msix/manage-submission-options).
