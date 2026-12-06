# Yoga sensors and lighting investigation

Local investigation of Jason's Lenovo Yoga Mini i Gen 11 (01IPH11 / 91E60001UT),
Windows 11 Pro build 26200. Updated through full-MSIX preparation and the visible
help-window preview. The Facecam and 7-inch touchscreen are separate devices;
there is no assumed top touch panel or light sensor. Fingerprint access is excluded.

## What works on this Yoga

| Feature | Verified result | Still unverified |
| --- | --- | --- |
| Presence | One `HumanPresenceSensor`, access `Allowed`, native reads succeed. A physical leave/return test received a usable signal. Engagement unsupported; distance range unreported. | Complete repeatable transitions, useful distance, latency, and whether this endpoint is Lenovo Wi-Fi Sensing. |
| Accelerometer | Reads and `Shaken` subscription succeed. Minimum interval **5 ms**, configured interval **100 ms**. Gentle case taps plus tilt produced movement but no `Shaken` event. `SimpleOrientationSensor` also exists. | Actual delivery rate and reliable case-tap recognition. Raw movement is not a tap event. |
| Adaptive Lighting | One standard LampArray and one lighting HID collection. Vendor **6127**, product **25305**, **24 lamps**, kind **Scene**, **5 ms** minimum interval, enabled and connected. BIOS **1.38 / O72KT26A** is installed. | Signed installed background-helper operation, physical Blue/Amber/Green/Off output and release back to Windows. |

The ring is detected; more BIOS troubleshooting is not the current task. The
hidden unpackaged metadata probe reported `IsAvailable=false`. The full package
and paired controls are prepared, but the light-control worker has not been run
as an installed package. Only its separate no-argument help window was previewed.

## Standard APIs, reporting and permissions

**Presence:** `HumanPresenceSensor.ReadingChanged` reports significant changes,
not a fixed frequency. States are Unknown/Present/NotPresent; distance is nullable
millimetres. Unknown must not become absence, and null must not become zero.
[API][presence], [states][states], [distance][distance].

Windows **Privacy & security → Presence sensing** controls access; desktop apps
share a setting, while packaged sensor apps declare `humanPresence`. Recheck
access when opening the worker and stop on denial. Wake/leave policies are
separate. The lighting helper requests no presence capability and reads no sensors.
[Privacy][privacy], [capabilities][capabilities].

The documented device mapping identifies **HID Sensor Collection V2** on
**Intel ISS HID Device**, both reporting OK. This identifies the Intel sensor
stack, not the source of Lenovo's advertised Wi-Fi sensing. A read-only settings
check found **wake on approach enabled**, **lock on leave disabled**, and
**adaptive dimming disabled**; the stored 30-second lock timeout is inactive.
Nothing was changed by those checks. [Mapping][device-mapping], [settings][presence-settings].

Jason stayed nearby, left for 30 seconds, then returned. The verifier obtained a
usable presence signal but not the complete cycle, requiring three consecutive
usable reports per phase. Unknown/error reports never counted as absence. Only
the diagnostic verdict was retained; range, delay or nearby activity remain
possible influences. Presence-driven behavior stays experimental.

**Motion:** X/Y/Z acceleration is measured in g. The 100 ms setting is nominal
10 Hz, not a measured delivery rate; Windows determines actual timing. Respect
the device minimum and release subscriptions when done. [API][accelerometer], [timing][interval].

`Shaken` means a Windows shake event, not Lenovo's case-tap gesture. Subscription
can succeed without events and needs no report interval. Jason completed three
gentle taps and a brief edge lift/tilt: acceleration changed, but no `Shaken`
event arrived. The combined test cannot attribute movement to an individual
action. Keep native shake and screen-tap counters distinct; case-tap voice
activation remains disabled. [Shaken semantics][shaken].

**Lighting:** `Windows.Devices.Lights.LampArray` exposes colours, brightness,
availability and minimum interval. Windows arbitrates foreground/background
control. A background controller needs package identity, the
`com.microsoft.windows.lighting` extension and user priority under
**Personalization → Dynamic Lighting**. A browser page alone does not provide
this native integration. [LampArray][lamp], [background control][lighting].

## Lenovo software and setup history

Lenovo describes Wi-Fi signal-change presence/wake and greeting/notification
lighting. Its guide names **Lenovo AI Turbo Engine → Lighting Setting** as the
default controller, with **BIOS → Devices → Lighting Setup → Lighting Control →
Windows Dynamic Lighting** as the supported alternative. Boot lighting has a
separate control; tap/customization behavior depends on software version.
[Announcement][announcement], [PSREF][psref], [Lenovo-authored manual mirror][guide-controller].

The official guide did not render during research; the labelled manual mirror
supplied the settings details. No supported public Lenovo SDK was found. A later
inventory found **Lenovo Vantage 10.2611.13.0**, its service and Lenovo Virtual Bus;
AI Turbo Engine and a named lighting service were absent from checked inventories.
Vantage was inspected read-only. The exact model's public catalogue did not list
AI Turbo Engine or a dedicated lighting driver among its utilities. Do not guess
at drivers or reverse-engineer hardware access. [Guide][guide], [catalogue][driver-catalogue].

Initially both standard lighting enumerations returned zero devices, even though
Jason saw the ring during startup. With explicit approval, Windows Dynamic
Lighting was enabled and the supported BIOS controller setting was selected.
The approved Lenovo firmware update moved **O72KT1DA / 1.29** to independently
verified **O72KT26A / 1.38**. The downloaded updater matched Lenovo's checksum and
valid signature; Jason handled the administrator step. Release notes mention
motion-sensor fixes in 1.36 and case-tap improvements in 1.37, but no explicit
Windows-lighting fix. [Release notes][bios-readme].

After the firmware update, enumeration was initially still empty. Jason then
completed the physical BIOS follow-up and reported it working; a normal-user
check independently found the 24-light ring. This does not prove the update reset
the BIOS setting. Probes opened only standard API metadata and sent no colours,
brightness changes or raw HID reports. [Supported HID enumeration][hid-lighting].

**Touchscreen side effect:** in the first physical comparison, neither screen
taps nor case taps toggled the ring. This was before the successful lighting
follow-up and does not establish current gesture behavior. If Lenovo tap control
is used later, compare screen taps, case taps and desk movement again. Shared
support vibration is only a hypothesis. A disable/remap option needs verification
in the installed Lenovo software and approval before changing it. [Gesture guide][guide-tap].

## Local demo and prepared light controller

Build with installed dependencies, then run `node scripts/yoga-demo.mjs` from
`software/robot`. The page is **http://127.0.0.1:3100/yoga-sensors**; separate
pairing cookies protect the existing hub on port 3000. The demo has no voice key,
Tailscale route, activity history or non-loopback listener. Presence, distance,
movement and tap data stay on the Yoga and are not copied into chat or the PR.

Observation is disabled by default. Jason approved `--allow-local-script` for
the local demo session, permitting process-only `RemoteSigned`. The sensor and
lighting opt-ins are separate; neither starts on page load. After approved
installation, `--allow-lighting` enables the paired lighting test. The launcher
resolves the exact registered package and its package-specific execution alias;
it does not use an EXE copied under `%LOCALAPPDATA%\WoodenRobot\Lighting`.

The light test has explicit Start/Release, fixed Blue/Amber/Green/Off commands,
a **20% brightness ceiling**, **five-minute lifetime**, and **five-second browser
and native leases**. Private parent-child pipes carry commands, with no native
network listener. Pairing, loopback and same-origin checks apply to every endpoint.
Windows ownership loss prevents colour commands. API acknowledgements are not
physical colour proof; exit releases ownership without claiming to restore a
previous colour the API cannot read.

The worker requires exactly one total LampArray, then checks the sole device's
vendor/product/24-lamp/Scene fingerprint before writes. This avoids acquiring
unrelated devices. Standard interface vendor/product/device-instance properties
were absent on this Yoga; opaque IDs are not parsed. Additional RGB devices need
a future explicit selection design. [Native preparation and contract](../robot/native/yoga-lighting/README.md).

## Full MSIX and verification status

Jason accepted the free private Store route and completed account setup. Product
**9PLDWGLDDJNG — Robot Yoga Lighting** is a draft. **Private audience**, the
one-member **Robot Yoga owner** group, and **USD 0** are saved; automatic public
release is unset. The package has **not been uploaded, submitted, certified or
installed**. Identity credentials stay with Microsoft. [Route and handoff](yoga-lighting-free-route.md),
[Store submission checklist](yoga-lighting-store/submission-checklist.md).

The implementation now builds a **full x64 MSIX**, with executable/config/assets
inside, a visible help window and an execution alias. Public Partner Center
metadata lives in `native/yoga-lighting/store-identity.json`; native checks match
name, publisher, family, version and application ID exactly. The robot's expected
version is pinned to **1.0.0.0**, so future Store updates require a matching robot
deployment of that config; independent automatic updates are not yet supported.

Approved Microsoft SDK BuildTools **10.0.26100.9457** are under ignored
`software/robot/build/yoga-sdk-buildtools/`. The original official archive matched
NuGet's SHA-512, and all 40 x64 native tools/libraries verified Microsoft-signed.
No system installer, PATH or admin change was needed. Native output is under
`software/robot/build/yoga-lighting/`, outside Next.js's disposable `.next/` tree.
[SDK package][sdk-buildtools].

Prepared artifact: `RobotYogaLighting.store-unsigned.msix`, version **1.0.0.0**,
SHA-256 `1DCDAF8E906E83EDADA29ED03538373216F678E8D0BDF9791C3762E21855DF82`.
The build records an immutable package path and hash in `build-metadata.json`.
The old sparse/external-location preparation is superseded. No certificate,
Developer Mode, trust-store or protection change was made. [SAC signing][sac-signing].

Completed checks: **66 core tests**, TypeScript, production **webpack build**,
synthetic Chrome pairing/remote-denial/lifecycle/layout checks, native compilation,
**54 hardware-free policy/manifest checks**, and full MakeAppx semantic validation.
Archive and embedded native-manifest inspection confirmed matching metadata and
no sparse identity. Webpack accommodates the existing shared `node_modules`
junction; no dependency installation was needed.

The actual unsigned executable's **no-argument help window** was successfully
previewed as the normal Windows user and then closed. That path checks only its
own identity, performs no sensor reads or light writes, and correctly reports no
matching installed identity. The separate `--identity` diagnostic also ran with a
minimal environment and redirected stdout: exit 0, protocol 1, matching public
build metadata and `hasPackageIdentity=false`, as expected for this unpackaged
launch. Neither check proves installed alias activation or light control.

The screenshot gap is resolved: after Jason enlarged the Remote Desktop display
to **2560×1440**, the actual help window was captured at **2560×1392**. Format-only
conversion produced `build/yoga-lighting/status-window-large.png` (**225,892 bytes**),
without resizing or overlays. Its SHA-256 is
`9CB812DDEC2D9A92CE0E6ACF1A7191ACABB5F1272A3E1FC37746E3A13866AF72`.
This genuine capture meets Microsoft's PNG/minimum **1366×768** requirements and
shows the actual **no matching installed identity** state. It is an ignored local
artifact, not uploaded and not evidence of an installed release. The physical
panel remains **1024×600**. [Screenshot requirements][screenshots].

An initial desktop-control launch failure did not establish a Smart App Control
block. The Code Integrity review found no matching helper **3077/3033** events
in the checked 40-minute window. Keep that bounded finding separate from any
claim of universal SAC compatibility. SAC and command approvals remain enabled.
[Code Integrity events][ci-events].

Earlier live Chrome → API → sensor-worker checks passed, including the real
five-minute automatic stop, without exporting readings. Initial failures were
fixed without weakening protections: WinMD compiler handling caused `0x80131047`;
presence `0x80070005` occurred in the restricted process sandbox and succeeded in
the normal-user demo session. The first script-policy block was Restricted
execution policy, not an identified SAC event; Jason explicitly approved each
process-only `RemoteSigned` use. Physical observation processes are stopped.

## Robot use options and next step

Research improves the initial approach: use the documented event meanings and
Windows ownership, keep explicit microphone activation, and preserve the face's
microphone indicator even when the ring is unavailable.

1. **Recommended now: deliberate touchscreen activation.** Raw motion is proven;
   reliable presence transitions and case taps are not.
2. **Experimental presence:** expressions/wake after repeatable leave/return
   tests. Presence never opens the microphone.
3. **Next: ring status:** a capped listening/thinking glow after signed installed
   control and physical colour/release tests. The face stays the primary live-mic indicator.
4. **Later case gesture:** tap-to-talk after gesture and false-trigger testing,
   repeated after the wooden assembly changes vibration, noise and echo.

**Current step:** full package, private Store draft and genuine Store-size
screenshot prepared; help-only preview and unpackaged identity diagnostic verified.
Waiting on remaining listing/reviewer materials and age rating, then final
submission approval. Certification and a separately approved Store install precede
the signed-runtime and physical colour tests. No additional physical task or BIOS
work is needed now. Draft PR only; no merge or automatic voice activation.

[presence]: https://learn.microsoft.com/en-us/uwp/api/windows.devices.sensors.humanpresencesensor
[states]: https://learn.microsoft.com/en-us/uwp/api/windows.devices.sensors.humanpresence
[distance]: https://learn.microsoft.com/en-us/uwp/api/windows.devices.sensors.humanpresencesensorreading.distanceinmillimeters
[privacy]: https://support.microsoft.com/en-us/windows/privacy/managing-presence-sensing-settings-in-windows-11
[capabilities]: https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/app-capability-declarations
[device-mapping]: https://learn.microsoft.com/windows/apps/develop/devices-sensors/device-information-properties
[presence-settings]: https://learn.microsoft.com/en-us/uwp/api/windows.devices.sensors.humanpresencesettings
[accelerometer]: https://learn.microsoft.com/en-us/uwp/api/windows.devices.sensors.accelerometer
[interval]: https://learn.microsoft.com/en-us/uwp/api/windows.devices.sensors.accelerometer.reportinterval
[shaken]: https://learn.microsoft.com/en-us/uwp/api/windows.devices.sensors.accelerometer.shaken
[lamp]: https://learn.microsoft.com/en-us/uwp/api/windows.devices.lights.lamparray
[lighting]: https://learn.microsoft.com/en-us/windows/apps/develop/devices-sensors/lighting-dynamic-lamparray
[announcement]: https://news.lenovo.com/pressroom/press-releases/lenovo-at-ces-2026-smarter-ai-for-more-intuitive-and-connected-pc-experiences/
[psref]: https://psref.lenovo.com/syspool/Sys/PDF/Yoga/Yoga_Mini_01IPH11/Yoga_Mini_01IPH11_Spec.pdf
[guide]: https://support.lenovo.com/us/en/documentation/sg10753
[guide-controller]: https://www.manualslib.com/manual/4661461/Lenovo-Yoga-Mini-01iph11.html?page=29
[guide-tap]: https://www.manualslib.com/manual/4661461/Lenovo-Yoga-Mini-01iph11.html?page=22
[hid-lighting]: https://learn.microsoft.com/en-us/uwp/api/windows.devices.humaninterfacedevice
[ci-events]: https://learn.microsoft.com/en-us/windows/security/application-security/application-control/app-control-for-business/operations/event-id-explanations
[driver-catalogue]: https://pcsupport.lenovo.com/us/en/products/desktops-and-all-in-ones/yoga-mini-series/yoga-mini-01iph11/91e6/downloads/driver-list
[bios-readme]: https://download.lenovo.com/pccbbs/desktop/o72jy26usa.html
[sdk-buildtools]: https://www.nuget.org/packages/Microsoft.Windows.SDK.BuildTools/10.0.26100.9457
[sac-signing]: https://learn.microsoft.com/en-us/windows/apps/develop/smart-app-control/code-signing-for-smart-app-control
[screenshots]: https://learn.microsoft.com/en-us/windows/apps/publish/publish-your-app/msix/screenshots-and-images
