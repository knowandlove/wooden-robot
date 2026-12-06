# Native Yoga lighting helper (prepared, not installed)

This helper implements the native side of the paired loopback test page. It is
not a service, startup task, network server, or sensor reader. The app opens its
private anonymous stdin/stdout pipes and owns its lease. It does not run by itself.

## Why this helper has an identity package

Microsoft requires package identity and the `com.microsoft.windows.lighting`
app extension for a background process to control lighting while Chrome is in
front. The unpackaged sensor worker can enumerate the ring but is not a supported
background controller. This uses the supported external-location identity package;
it never steals foreground focus or sends private HID reports.

- [Dynamic Lighting background and packaging requirements](https://learn.microsoft.com/en-us/windows/apps/develop/devices-sensors/lighting-dynamic-lamparray)
- [External-location identity packages](https://learn.microsoft.com/en-us/windows/apps/desktop/modernize/grant-identity-to-nonpackaged-apps)
- [Microsoft lighting sample manifest](https://raw.githubusercontent.com/microsoft/Windows-universal-samples/main/Samples/LampArray/cs/Package.appxmanifest)

## Preparation with existing tools

From `software/robot`, run `scripts/build-yoga-lighting.ps1` using an already
permitted PowerShell session. It compiles with the installed Windows Framework
compiler and OS metadata, writes only ignored `.next/yoga-lighting/` output, and
does not execute the binary. `runtime/` contains the unsigned executable and its
configuration/assets; `identity/` contains the package manifest/assets/public
folder. The default publisher is deliberately unconfigured and cannot be packaged.

`native/yoga-lighting/test-policy.ps1` checks the isolated pure policy and identity
consistency. It does not load `Program.cs`, enumerate hardware or run the helper.

Preparing an unsigned MSIX additionally needs the Windows SDK's `MakeAppx.exe`,
the actual signing publisher, and `-Package -Publisher '<certificate subject>'
-MakeAppxPath '<SDK tool path>'`. The script never downloads tools. Installing
tools requires separate user approval. `/nv` is Microsoft's documented packaging
option for files in an external location; it is not a signature or security bypass.

### Verified packaging on the Yoga — 6 December 2026

Jason approved adding Microsoft SDK BuildTools 10.0.26100.9457. It is locally
extracted under `.next/yoga-sdk-buildtools/10.0.26100.9457/package/`; PATH and
Windows settings are unchanged. The official NuGet archive matched its published
SHA-512 hash, and all 40 x64 native tools/libraries verified as Microsoft-signed.
The tool directory is `bin/10.0.26100.0/x64/` inside that package.

MakeAppx produced an unsigned external-location identity package for validation
using the prepared placeholder publisher. A separate temporary layout containing
all runtime files passed full MakeAppx semantic checks without `/nv`. `mt.exe`
validated the native manifest and extracted the EXE's embedded manifest; its
package name, publisher and application ID match the package manifest. No helper
execution or registration was needed. The validation artifacts are deliberately
named `RobotYogaLighting.validation-only.msix` and
`RobotYogaLighting.semantic-check.msix`, both under `.next/yoga-lighting/`.
They remain unsigned and are not ready to install. The release build script's
`-Package` mode still requires the actual approved signing publisher.

These checks do not prove Windows background ownership or physical colours.
Jason requires a free route with Smart App Control on. The recommended route is
now **full MSIX distribution through a private Microsoft Store audience**, with
free Store signing. This source still builds the earlier external-location
package: it has **not** been converted to a full Store package, submitted,
certified or installed. The [free-route proposal](../../../docs/yoga-lighting-free-route.md)
describes the required conversion and account handoff. Do not use a test
certificate or Developer Mode as a substitute for SAC-compatible distribution.

## Earlier direct-distribution prerequisites — not the proposed Store route

These steps document the existing sparse-package implementation only. They are
not instructions for Store deployment and are not approval to purchase signing.
The proposed free route must instead keep the executable inside a full installed
Store package and adapt the launcher to that package's identity and location.

1. Select an approved trusted signing identity. Rebuild with its exact publisher
   subject so the embedded and package manifests agree.
2. Produce the identity MSIX using the official SDK. Sign both the executable and
   the package through the approved trusted signing process; validate signatures.
3. After explicit installation approval, place the runtime in its final per-user
   location outside the repo and register the signed identity package against that
   exact location. The app's launcher must use that same executable path.
4. If necessary, with the user's approval select **Robot Yoga Lighting** in
   Windows **Dynamic Lighting → Background light control**. Runtime availability,
   colour changes, release on stop, and disconnect/reconnect still need a live test.

No signing material is generated, accepted as a script argument, or stored here.
The publisher subject is public metadata, not a key. Do not commit certificates,
private keys or passwords. A self-signed development certificate is not a substitute
for Smart App Control's trusted-provider requirement. Do not disable SAC or enable
Developer Mode to make this prepared build run.
[SAC signing requirements](https://learn.microsoft.com/en-us/windows/apps/develop/smart-app-control/code-signing-for-smart-app-control)

## Runtime contract

Launch `RobotYogaLighting.exe --parent-pid <server PID>` with stdin/stdout
redirected. Interactive execution refuses access. The process first verifies
registered package identity; missing identity emits `identity-required` and exits.

Input is canonical ASCII lines (LF only), maximum 80 characters:

```text
ping
colour 1 blue
colour 2 amber
colour 3 green
colour 4 off
stop
```

Colour IDs must increase and fit a positive 32-bit integer. At most eight colour
commands can be queued and 20 input lines can arrive in a second. Invalid input or
EOF terminates the worker. The parent sends `ping` only while its paired page owns
the test. An independent watchdog exits after five seconds without a ping, parent
exit, explicit stop, or five minutes total, including a stalled native call.

Output is bounded JSONL, protocol version 1. Status states are `ready`, `waiting`,
`no-device`, `identity-required`, `ambiguous`, and `error`; metadata is limited to
device/lamp counts and minimum update interval. Acknowledgements contain the
validated sequence ID, palette name and success or a fixed reason. No device IDs,
exception messages, PC names or sensor data leave the helper.

This demo requires **exactly one total Windows lighting device** before opening
anything. The current Yoga meets that condition. Additional lighting devices
disable the demo with `ambiguous`, and the helper exits. The sole candidate is
opened for metadata and must match vendor 6127, product 25305, 24 lamps and `Scene`
kind before any colour or brightness write. A mismatch causes a prompt exit with
no light commands. The Yoga's enumeration object does not expose standard
vendor/product/device-instance properties; parsing its opaque device ID or opening
every array to find the ring would be unsafe guesses. A future explicit local
selection of a pinned opaque device ID could remove this conservative limitation.
Device arrival/removal and
availability changes are respected. Only explicit palette commands write anything,
at no more than five updates per second (or the device's slower limit). Brightness
is capped at 20%. A successful API acknowledgement is not physical colour proof.
On exit Windows resumes its selected controller/default effect; the API does not
provide the previous colour, so the helper never claims to restore it.
