# Robot Yoga Lighting — full MSIX preparation

This is the native companion for the robot's paired, loopback-only light test.
The executable and all assets live inside a full x64 MSIX. Distribution is planned
through a private Microsoft Store audience so Store signing can coexist with
Smart App Control. No self-signed certificate, Developer Mode, or security-policy
change is part of this route.

The source is prepared and compile-tested. The unsigned no-argument status/help
window was opened, inspected and closed in the normal Windows user session without
hardware access. The package has not been submitted, certified or installed, and
the lighting worker has not run. Package validation does not prove installed
identity, redirected pipes, Windows background ownership or physical colours.
Those need an approved Store install and a short live test.

## Why full MSIX and an execution alias

Microsoft's standard background lighting API requires package identity and the
`com.microsoft.windows.lighting` extension, enabling the user's Windows lighting
priorities. The full package uses `packagedClassicApp`, medium integrity, and only
the required `runFullTrust` capability. It has no external content, sparse `<msix>`
executable identity, unvirtualized resource capability, startup task or service.

The registered `RobotYogaLighting.exe` execution alias supports packaged activation
with redirected standard streams. The robot must resolve the verified current-user
registered package, then use its **package-specific** alias under
`%LOCALAPPDATA%\Microsoft\WindowsApps\<exact package family>\RobotYogaLighting.exe`.
Do not search PATH, use a global alias, copy the binary out of its package, or
assume a direct launch of the installed payload has identity. Exact identity checks
inside the helper fail closed before any hardware discovery.

Research favored this over the old sparse package: full MSIX can carry the whole
application through Store signing; the alias preserves the existing private pipe
transport without a network listener or a new IPC service.

- [Generate a full MSIX with command-line tools](https://learn.microsoft.com/en-us/windows/msix/desktop/desktop-to-uwp-manual-conversion)
- [Dynamic Lighting identity and priority requirements](https://learn.microsoft.com/en-us/windows/apps/develop/devices-sensors/lighting-dynamic-lamparray)
- [Packaged launch and console stream behavior](https://learn.microsoft.com/en-us/windows/apps/dev-tools/winapp-cli/debugging)
- [Execution alias manifest schema](https://learn.microsoft.com/en-us/uwp/schemas/appxpackage/uapmanifestschema/element-uap5-appexecutionalias)
- [Store package requirements and signing](https://learn.microsoft.com/en-us/windows/apps/publish/publish-your-app/package-version-numbering?pivots=store-installer-msix)

## Public identity and build

`store-identity.json` contains the verified public Partner Center metadata for
Robot Yoga Lighting (Store ID `9PLDWGLDDJNG`). This is not a key or certificate.
The build reads this file by default; `-IdentityPath` can select another reviewed
public metadata file. Package name, publisher, family, display names and version
are embedded into the build together. The fixed application ID is `LightHelper`.
Version `1.0.0.0` is the initial Store package version; the last component remains
zero for Store submission.

From `software/robot`, using an already permitted PowerShell session:

```powershell
./scripts/build-yoga-lighting.ps1
./native/yoga-lighting/test-policy.ps1
./scripts/build-yoga-lighting.ps1 -Package -MakeAppxPath './build/yoga-sdk-buildtools/10.0.26100.9457/package/bin/10.0.26100.0/x64/MakeAppx.exe'
```

The existing Windows Framework compiler and OS metadata are used; no .NET SDK or
dependency download is needed. The explicitly approved Microsoft SDK BuildTools
10.0.26100.9457 supplies MakeAppx. The build script never installs or registers
anything, runs the helper, signs, creates/trusts certificates, changes settings,
or contacts Partner Center.

Output is ignored under `build/yoga-lighting/`, outside Next.js's disposable
`.next/` output. Approved SDK tools are kept under `build/yoga-sdk-buildtools/`:

- `full-msix-layout-<unique suffix>/`: complete payload, with no stale files copied in.
- `RobotYogaLighting.store-unsigned.msix`: full package for the Store workflow,
  not a locally installable release.
- `build-metadata.json`: matching public build identity, layout and immutable package
  path, and package SHA-256. In package mode it updates only after successful
  packaging; compile-only mode reports the layout without a package/hash.

`-Package -ValidationOnly` produces a separately named placeholder package and
`build-metadata.validation-only.json`; it is never a Store submission artifact.
Both modes use MakeAppx semantic validation. There is no `/nv` bypass.
The build includes title/product/company/version resources and generated simple
ring logos; it includes no signing material, secrets or sensor data.

## Public launch and diagnostics

Opening the installed app from Start shows a small visible status/help window.
It checks its own package identity only. It does not discover a device, read
sensors, open a microphone, change a light or contact a server. Closing that
window exits it. A separately running paired-page light test must be stopped on
that page; the help text makes this distinction explicit.

`RobotYogaLighting.exe --identity` with redirected stdout produces one JSON line,
without discovering or opening hardware:

```text
{version:1,type:"identity",packageName,publisher,packageFamilyName,applicationId,packageVersion,executable,protocolVersion:1,hasPackageIdentity}
```

This is a separate invocation, not an additional worker protocol frame. Values
are public build metadata. `hasPackageIdentity` checks exact name, publisher,
family, version and application user-model ID; a same-name package from another
publisher is rejected. The unsigned diagnostic ran successfully with redirected
stdout and the launcher's minimal environment: protocol 1 and matching public
build metadata, with `hasPackageIdentity=false` as expected before installation.
This does not verify activation through the installed execution alias.

## Paired worker contract — unchanged protocol version 1

The robot launches `RobotYogaLighting.exe --parent-pid <server PID>` with private
redirected stdin/stdout. Missing or mismatched identity emits `identity-required`
and exits before device enumeration. Invalid arguments or interactive worker
execution fail without touching hardware.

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
commands can queue and 20 input lines can arrive per second. Invalid input or EOF
terminates the worker. The parent sends `ping` only while its paired page owns the
test. An independent watchdog exits after five seconds without a ping, parent
exit, explicit stop, or five minutes total, including a stalled native call. A
held parent-process handle prevents a recycled PID from renewing the test.

Output is bounded JSONL, protocol version 1. Status states are `ready`, `waiting`,
`no-device`, `identity-required`, `ambiguous`, and `error`; metadata is limited to
device/lamp counts and minimum update interval. Acknowledgements contain the
validated sequence ID, palette and success or a fixed reason. No device IDs,
exception messages, PC names or sensor readings leave the worker.

The demo requires **exactly one total Windows lighting device** before opening
anything. Additional devices cause `ambiguous` and exit. The sole candidate is
opened for metadata and must match vendor 6127, product 25305, 24 lamps and `Scene`
before any colour or brightness write. A mismatch causes a prompt exit without
light commands. The Yoga's enumeration object does not expose standard vendor,
product or device-instance properties; the helper does not parse opaque IDs or
open every array to find a match.

Arrival/removal and availability changes are respected. Only explicit colour
commands write anything, at no more than five updates per second (or the device's
slower limit), capped at 20% brightness. A successful API acknowledgement is not
physical colour proof. Process exit releases Windows ownership; it cannot promise
to restore an unknown previous colour.

## Preparation checks

The hardware-free policy script runs only `LightingPolicy.cs` and inspects source
metadata/manifests. It does not load the worker or access hardware. Current checks
cover ring rejection, exact identity rejection, lease expiry, canonical bounded
commands, brightness/rate limits, and full-package/alias declarations.

The prepared placeholder and actual-identity packages both passed MakeAppx
semantic validation. The actual package was inspected as an archive; its payload,
name, publisher and version match the build. SDK `mt.exe` extracted the embedded
native manifest and confirmed no sparse identity. File version metadata matches
the package. A separate no-argument preview verified the status/help UI and its
expected missing-installed-identity message. The installed alias, Store
certification and device control remain unverified.
