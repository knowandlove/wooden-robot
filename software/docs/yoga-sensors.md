# Yoga sensors and lighting investigation

5 December 2026: local, non-admin investigation of Jason's Lenovo Yoga Mini i
Gen 11 (01IPH11 / 91E60001UT), Windows 11 Pro build 26200. The Facecam and
7-inch touchscreen are separate devices; no top touch panel or light sensor assumed.

## What the local checks established

| Feature | Result on this Yoga | What remains unproved |
| --- | --- | --- |
| Presence | One `HumanPresenceSensor`; access `Allowed`; native reads succeed. Physical leave/return test obtained a usable signal but did not confirm the complete cycle. Engagement unsupported; distance range unreported. | Reliable transitions, live distance availability, latency, and attribution to Lenovo Wi-Fi Sensing. |
| Accelerometer | Native reads and `Shaken` subscription succeed; minimum interval **5 ms**, current **100 ms**. Physical tap/tilt test detected movement but no `Shaken` event. `SimpleOrientationSensor` also exists. | Delivery rate, reliable case-tap recognition, whether other gestures emit `Shaken`. |
| Adaptive Lighting | **Now detected:** after the physical setup follow-up Jason reported it working; native checks find one LampArray and one standard lighting HID collection. The ring exposes **24 LEDs**, a **5 ms** minimum update interval, and enabled/connected status on BIOS **1.38 / O72KT26A**. | Robot control: the unpackaged hidden process reports `IsAvailable=false`. Registered background helper prepared; installation and physical colour checks pending. |

These distinguish exposed capabilities from the physical checks below. No presence, distance,
or raw movement readings entered chat/tool logs. Zero exposed lights does not
prove the ring cannot support Windows control.

## Standard Windows interfaces, rates, and access

**Presence:** `HumanPresenceSensor.ReadingChanged` signals significant changes,
not fixed Hz. States are Unknown/Present/NotPresent; distance is nullable
millimetres. Unknown is not absence; null is not zero. [API][presence],
[states][states], [distance][distance].

Check **Settings → Privacy & security → Presence sensing**; desktop apps are
controlled together, packaged apps declare `humanPresence`. Access must be checked
again in the worker; denial stops collection. Wake/leave settings are separate.
[Privacy][privacy], [capabilities][capabilities].

The standard device mapping identifies **HID Sensor Collection V2** (Microsoft
driver 10.0.26100.9818), parent **Intel ISS HID Device** (Intel driver 5.8.58.0).
Both report OK. This identifies the Intel sensor stack, but does not establish
that the endpoint is Lenovo's advertised Wi-Fi Sensing implementation.
[Device mapping][device-mapping].

A read-only `HumanPresenceSettings.GetCurrentSettings()` check found Windows
**wake on approach enabled**, **lock on leave disabled**, and **adaptive dimming
disabled**. The stored lock timeout is 30 seconds, but lock on leave is disabled.
These settings do not establish sensor response time or explain the inconclusive
physical test. Nothing was changed. [Settings API][presence-settings].

**Physical presence result:** Jason stayed near the Yoga, left the room for
30 seconds, then returned. The local verifier received a usable presence signal
but did not confirm the full leave-and-return cycle. Each phase required three
consecutive usable reports; unknown/error reports never counted as absence.
Only the diagnostic verdict was retained. This result is inconclusive about
reliable presence detection, not proof that the hardware is unsupported: detection
range, delay or other nearby activity may affect the test. Keep presence-driven
behavior experimental until a supported configuration and repeatable response
are established.

**Motion:** X/Y/Z acceleration is in g. The 100 ms interval means nominal 10 Hz,
not measured delivery; Windows determines actual timing. Respect the minimum and
release subscriptions when done. [Accelerometer][accelerometer], [timing][interval].

`Shaken` is a native **shake**, not Lenovo's case-tap gesture. Few devices emit it;
subscription can succeed without events, and it needs no report interval.
Keep native shake and screen-tap counters distinct. [Shaken][shaken]. The tiny
C# WinRT bridge compiled, loaded and subscribed using the installed Framework,
without an SDK install. The completed physical check detected no event for the
tested gentle taps and tilt; this does not prove that every shake gesture is unsupported.

**Physical tap/tilt result:** Jason completed three gentle case taps and a brief
edge lift/tilt. The local verifier detected an acceleration change, but no Windows
`Shaken` event. It retained only those diagnostic outcomes, not readings, counts
or timestamps. The combined test cannot attribute the motion response to an
individual action, so it proves raw motion detection rather than tap recognition.
Keep case-tap voice activation disabled; do not relabel raw movement as a tap.

**Lights:** `Windows.Devices.Lights.LampArray` exposes HID colours, brightness,
availability and minimum update interval. Windows arbitrates control; background
apps require package identity, the lighting extension and user priority under
**Personalization → Dynamic Lighting**. A page alone cannot provide this native
integration. [LampArray][lamp], [background control][lighting].

## Lenovo software and supported settings

Lenovo confirms Wi-Fi signal-change presence/wake and greeting/notification
lighting. [Announcement][announcement], [PSREF][psref].

The guide names **Lenovo AI Turbo Engine → Lighting Setting** as default, with
per-mode controls. Its supported alternative is **BIOS → Devices → Lighting
Setup → Lighting Control → Windows Dynamic Lighting**. Boot lighting has a
separate **Boot Up Lighting Control**. Single taps toggle lighting; double taps
and customization depend on software version. [Manual mirror: settings][guide-light],
[BIOS][guide-controller], [gestures][guide-tap].

The [official guide][guide] did not render; instructions came from the labelled
Lenovo-authored manual mirror. No supported public Lenovo SDK was found, which
does not establish that none exists.

The initial StartApps, Appx and uninstall inventories did not find AI Turbo Engine
or Vantage. A later post-restart inventory found **Lenovo Vantage 10.2611.13.0**, its
running service, and the running **Lenovo Virtual Bus** driver. AI Turbo Engine
and a named lighting service remain absent from the checked inventories. Vantage
was opened read-only; its update history showed a graphics update, and its device
settings exposed display controls. No update scan, installation or automatic-update
setting change was performed. An unrelated location permission prompt was not granted.

**Approved lighting follow-up:** Jason approved switching the ring to Windows
Dynamic Lighting. Windows Settings was inspected visually: it reported **no
Dynamic Lighting-compatible devices**, and **Use Dynamic Lighting on my devices**
was Off. That switch was changed to **On** and verified. Windows still reports no
compatible device. Foreground-app priority and other settings were left unchanged.

Jason confirmed selecting **Devices → Lighting Setup → Lighting Control →
Windows Dynamic Lighting** in BIOS, saving, and restarting. The model's procedure
uses **F1** (or **Fn+F1**) to enter setup and **F10** (or **Fn+F10**) to save.
Windows restart was independently confirmed, and Settings still shows its master
switch On with no compatible devices. No Lenovo installation or BIOS update was
part of this procedure.
[Model-specific instructions][guide-controller], [official F1/F10 corroboration][bios-keys].

**After the BIOS switch:** Jason saw the ring illuminate during startup before
Windows login. This confirms it can light, but does not prove Windows control.
Normal-user `LampArray.GetDeviceSelector()` enumeration and the documented
`HidDevice.GetDeviceSelector(0x59, 0x01)` cross-check both succeeded with zero
devices. The HID check only enumerated standard collections; no raw HID reports
were opened or sent. All present Plug-and-Play devices reported OK, with no
lighting-named or standard-lighting-usage candidates. At that point the BIOS reported
`O72KT1DA`. [Supported HID enumeration][hid-lighting].

Post-boot Code Integrity checks found no 3077 or 3033 events; no lighting entry
matched the standard device-installation log checks. These checks did not establish
a Smart App Control block or a specific missing driver. The immediate blocker is
the absent Windows lighting interface. App foreground/background priority and
robot colour commands cannot fix a device that does not enumerate.
[App Control events][ci-events], [device requirements][lighting-devices].

The exact 91E6 model's public driver catalogue was checked, including all nine
Software and Utilities packages. It did not list AI Turbo Engine or a dedicated
lighting driver. Do not install unrelated packages merely because newer versions
exist; establish the supported Lenovo repair path first. [Model driver catalogue][driver-catalogue].

**Approved firmware update, now verified:** the live model catalogue
offers **O72KT26A / 1.38**. Lenovo's release history identifies the previous
**O72KT1DA / 1.29** as the March 2026 release. Intervening releases address motion
sensor issues (1.36), improve case-tap performance (1.37), and include other startup,
setup and security fixes. No release note explicitly identifies a Windows lighting
fix, so this is a reasonable supported diagnostic update, not a promised ring fix.
The current HTML README was read in the browser; search-index results showing
1.37 were stale. [Exact package release notes][bios-readme].

`o72jy26usa.exe` was downloaded from the catalogue's official Lenovo link into
ignored local build storage (`software/robot/.next/yoga-lighting-update/`). Its
SHA-256 matched Lenovo's published checksum and Authenticode reported a valid
Lenovo signature. Jason then explicitly approved the update. The package was
reverified before the interactive launch attempt, and admin approval was left to
Jason. Desktop control could not attach to the installer, so its wizard progress
was not observed. A subsequent normal-user `Win32_BIOS` query confirms
**O72KT26A**, and no matching updater process remained. This verifies the installed
firmware version independently of the failed desktop-control attachment.

**Initially after the firmware update:** both standard lighting enumerations succeeded and
still returned **zero devices**. No light commands or raw HID reports were sent.
Opening Windows Settings through desktop control failed, so its current toggle
state was not visually reverified. The next physical check is to confirm that
**BIOS → Devices → Lighting Setup → Lighting Control → Windows Dynamic Lighting**
remains selected. A reset of this setting is possible but has not been established;
do not load defaults. Restoring the already approved selection is within scope.
If it remains selected and Windows still exposes no device, use Lenovo's
model-specific support path; the guide itself recommends support when this setup
does not work. Do not guess at drivers or implement private hardware access.

**Detection resolved after the physical follow-up:** Jason initially clarified
that he had only checked Windows Settings, then reported the light working after
the BIOS-entry instructions. A new normal-user check independently found one
LampArray and one standard lighting HID collection. Exact controller changes are
not independently observed, so this does not prove the update reset the setting.
The ring reports vendor **6127**, product **25305**, **24 lamps**, kind **Scene**,
minimum update interval **5 ms**, `IsConnected=true`, and `IsEnabled=true`.
Opening it for read-only metadata from the hidden unpackaged process returned
`IsAvailable=false`. No colour or brightness was changed by these probes.

**Robot control preparation, approved by Jason:** Microsoft requires package
identity and the `com.microsoft.windows.lighting` extension for an ambient
controller behind Chrome. This is better than the original hidden-PowerShell
control idea because it follows Windows ownership and user priority instead of
stealing foreground focus. The small native helper and separate paired API/page
controls are now implemented, but the helper is **unsigned, unregistered and not
executed**. It uses the existing Framework compiler; no tools were installed.
[Background controller requirements][lighting], [availability][lamp-availability].

The prepared test has its own explicit Start/Release, fixed Blue/Amber/Green/Off
palette, 20% brightness ceiling, five-minute lifetime and five-second browser/native
leases. It observes only lighting metadata; starting it never starts presence or
motion observation. Commands use anonymous parent-child pipes, never a network
listener. Pairing, loopback and same-origin checks apply to every endpoint. Windows
ownership loss disables colour commands; an API acknowledgement is not claimed as
physical colour proof. Closing the helper releases control to Windows, without
claiming to restore a prior colour that the API cannot read.

The first demo deliberately refuses control if more than one LampArray is attached.
It then verifies the sole device's vendor/product/24-lamp/Scene fingerprint before
any colour write. This avoids acquiring other lighting devices during discovery.
The standard interface vendor/product properties and DeviceInstanceId were absent
on this Yoga, so they cannot be used as an assumed prefilter; opaque interface IDs
are not parsed. Additional RGB devices require an explicit device-selection design
later. [Preparation, protocol and release prerequisites](../robot/native/yoga-lighting/README.md).

## Does touching the face toggle the ring?

Jason's first physical test: **neither screen taps nor case taps toggled the ring**.
No accidental screen-triggered toggle was observed, but this does not establish
that Lenovo's tap feature is enabled. USB touch and chassis acceleration differ;
shared-support vibration remains a hypothesis if that feature is enabled later.
Compare screen taps, case taps and desk movement then. If accidental toggles occur, inspect
AI Turbo Engine gesture options; a disable/remap remedy needs installed-version
verification and Jason's approval. Do not change wiring or the wooden assembly.

## Demo and best-practice decision

Build with the installed dependencies (`npm run build`), then run
`node scripts/yoga-demo.mjs` from `software/robot`; observation is disabled
by default. After explicit approval, `node scripts/yoga-demo.mjs --allow-local-script`
permits process-only `RemoteSigned` for this demo session.

Open **http://127.0.0.1:3100/yoga-sensors**. Separate pairing cookies protect the
existing hub on port 3000. The demo binds only loopback, provides explicit
Start/Stop, and has no OpenAI key, Tailscale route or saved activity history.
Sensor data stays on the Yoga. Colour buttons remain disabled until a signed,
registered helper is installed and Windows grants it control. After separate
installation approval, `--allow-lighting` opts the lab into that helper at
`%LOCALAPPDATA%\WoodenRobot\Lighting\RobotYogaLighting.exe`. The observation worker
and lighting helper have separate opt-ins; neither starts on page load.

Research improves the initial idea: respect event semantics/access/timing, prefer
presence transitions where supported, and retain the face's microphone indicator
because lighting control can be unavailable. The existing explicit voice tap stays.

Options (proposals, not enabled behavior):

1. **Recommended now: keep deliberate touchscreen activation.** Raw motion is
   demonstrated; neither presence-triggered behavior nor case-tap recognition is ready.
2. **Experimental presence:** expression/wake only after reliable leave/return
   detection is demonstrated. Presence never opens the microphone.
3. **Next: ring status:** listening/thinking glow, brightness-limited, after the
   registered helper and physical colour/release tests pass. The face remains the
   primary microphone indicator; a light can lose Windows ownership.
4. **Later case gesture:** tap-to-talk after reliable gesture and false-trigger testing.

## Current step and required handoff

**Step: ring detection works; unsigned helper packaging verified; free deployment route researched.**
The Yoga has the Framework compiler and .NET runtimes. Initially no .NET SDK,
`MakeAppx.exe` or `SignTool.exe` was found in the checked locations. On 6 December,
Jason approved adding Microsoft's free packaging tools. SDK BuildTools
**10.0.26100.9457** was downloaded from the official NuGet feed into ignored
`software/robot/.next/yoga-sdk-buildtools/10.0.26100.9457/` and extracted there.
The 22,749,607-byte archive matched NuGet's published SHA-512 hash. All 40 native
EXE/DLL files in its x64 tool directory had valid Microsoft signatures, including
MakeAppx, SignTool and mt. No system-wide installer, PATH change or admin step
was needed. The compiled helper still needs a trusted signing identity before
deployment under Smart App Control. Importing a
self-signed certificate is not a substitute for SAC-compatible signing. No
certificate, Developer Mode, trust-store or protection changes were made.
[SDK BuildTools][sdk-buildtools], [SAC signing][sac-signing].

The verified MakeAppx built `RobotYogaLighting.validation-only.msix` from the
prepared external-location identity, using Microsoft's documented `/nv` option
for external file references. A separate temporary copy including all runtime
files also passed **full semantic validation without `/nv`**. The native manifest
passed `mt -validate_manifest`; the manifest extracted from the EXE matches the
package's name, publisher and application ID. Both unsigned check packages stay
under ignored `.next/yoga-lighting/`, retain the deliberately unconfigured
publisher, and are not deployment artifacts. `Get-AuthenticodeSignature` reports
the helper `NotSigned`; a read-only check found zero registered helper packages
and zero running helper processes. No helper execution, installation, certificate
creation, registration or signing was performed.

The expanded implementation passes **56 core tests**, TypeScript, the production
build and synthetic Chrome checks of sensor/light pairing, remote denial,
ownership states, colour acknowledgements, layout and hide/stop cleanup. The
production build used `--webpack`: the existing shared `node_modules` junction
falls outside Turbopack's inferred worktree root. No dependency installation or
configuration change was needed. Native compilation and **41 hardware-free policy/
manifest checks** also pass. None of these tests proves live registered-helper
ownership, physical colour output or Windows fallback after release.

**No subscription:** Jason ruled out paid signing. The recommended free route is
Microsoft Store signing of a **full MSIX**, distributed to a **private audience
containing only Jason's personal Microsoft account**. Microsoft's new individual
developer onboarding is free. This preserves Windows lighting arbitration and
Smart App Control; it does not require publishing the source or licensing the
whole robot project. The existing external-location package is not a Store-ready
full MSIX, so conversion and Store certification are still required. See the
[concrete free-route proposal](yoga-lighting-free-route.md).
[Free Store signing][store-signing], [free onboarding][store-onboarding],
[private audience][store-private].

Waiting for Jason's acceptance of the Store account/identity-verification route,
then package conversion, approved submission and certification, and explicit
installation approval. Identity documents and credentials go directly to Microsoft,
never chat/repo. No account, submission, certificate or security-setting change
has been made. Physical Blue/Amber/Green/Off/release checks and Windows lighting
priority, if needed, follow installation. No more BIOS work is requested now.
Presence and case-tap behavior remain experimental.
All 42 core tests (including nine sensor tests) and production build passed. Browser/API fixtures verified pairing,
remote denial, separate hub/lab cookies, Stop during a delayed Start, and 1024-pixel
layout. An approved five-second native test verified successful presence and
acceleration reads without exporting their values. These tests do not prove
physical transitions or tap behavior.

The full paired Chrome → API → native-worker check also passed without exporting
readings. The actual demo window was started through browser control and showed
no error; its real five-minute automatic stop was observed. Idle shake labels
and a misleading pre-start "stopped" notice were clarified after Jason's first
error report. `node tests/yoga-live-browser.mjs --approved-live` repeats the
explicitly approved local integration check with capability/error output only.

Two diagnostic issues were resolved without changing protections: the bridge's
initial `0x80131047` was PowerShell treating WinMD metadata as an assembly;
compiler parameters fixed it. Presence open `0x80070005` occurred in Codex's
restricted process sandbox; the same test passed in the normal, non-admin Windows
user session used by the demo. Neither established a Smart App Control block.

The initial probe hit **Restricted execution policy**, not an identified Smart
App Control block. Jason separately approved the probe and the local demo session
with process-only `RemoteSigned`. During the initial investigation no persistent
policy/settings, drivers or BIOS changed; nothing installed or reverse-engineered.
The separately approved lighting switches and BIOS update are recorded above. Smart App Control and
command approvals stay on.

Both physical checks are complete and their observation processes have stopped.
Reliable presence transitions and useful distance reporting remain unverified. Any install,
setting/driver/BIOS change beyond the approved lighting switches and 1.38 update needs separate approval; Jason handles
admin prompts. Repeat false-trigger tests after wooden assembly. Draft PR only;
no merge or automatic voice activation.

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
[guide-light]: https://www.manualslib.com/manual/4661461/Lenovo-Yoga-Mini-01iph11.html?page=28
[guide-controller]: https://www.manualslib.com/manual/4661461/Lenovo-Yoga-Mini-01iph11.html?page=29
[guide-tap]: https://www.manualslib.com/manual/4661461/Lenovo-Yoga-Mini-01iph11.html?page=22
[bios-keys]: https://support.lenovo.com/de/de/downloads/ds580774
[hid-lighting]: https://learn.microsoft.com/en-us/uwp/api/windows.devices.humaninterfacedevice
[ci-events]: https://learn.microsoft.com/en-us/windows/security/application-security/application-control/app-control-for-business/operations/event-id-explanations
[lighting-devices]: https://learn.microsoft.com/en-us/windows-hardware/design/component-guidelines/dynamic-lighting-devices
[driver-catalogue]: https://pcsupport.lenovo.com/us/en/products/desktops-and-all-in-ones/yoga-mini-series/yoga-mini-01iph11/91e6/downloads/driver-list
[bios-readme]: https://download.lenovo.com/pccbbs/desktop/o72jy26usa.html
[lamp-availability]: https://learn.microsoft.com/en-us/uwp/api/windows.devices.lights.lamparray.isavailable
[sdk-buildtools]: https://www.nuget.org/packages/Microsoft.Windows.SDK.BuildTools/10.0.26100.9457
[sac-signing]: https://learn.microsoft.com/en-us/windows/apps/develop/smart-app-control/code-signing-for-smart-app-control
[store-signing]: https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/code-signing-options
[store-onboarding]: https://learn.microsoft.com/en-us/windows/apps/publish/whats-new-individual-developer
[store-private]: https://learn.microsoft.com/en-us/windows/apps/publish/publish-your-app/msix/visibility-options
