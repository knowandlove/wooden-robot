# Yoga sensors and lighting investigation

5 December 2026: local, non-admin investigation of Jason's Lenovo Yoga Mini i
Gen 11 (01IPH11 / 91E60001UT), Windows 11 Pro build 26200. The Facecam and
7-inch touchscreen are separate devices; no top touch panel or light sensor assumed.

## What the local checks established

| Feature | Result on this Yoga | What remains unproved |
| --- | --- | --- |
| Presence | One `HumanPresenceSensor`; access `Allowed`; native reads succeed. Physical leave/return test obtained a usable signal but did not confirm the complete cycle. Engagement unsupported; distance range unreported. | Reliable transitions, live distance availability, latency, and attribution to Lenovo Wi-Fi Sensing. |
| Accelerometer | Native reads and `Shaken` subscription succeed; minimum interval **5 ms**, current **100 ms**. Physical tap/tilt test detected movement but no `Shaken` event. `SimpleOrientationSensor` also exists. | Delivery rate, reliable case-tap recognition, whether other gestures emit `Shaken`. |
| Adaptive Lighting | `LampArray`: **zero devices**. | Current BIOS controller, Dynamic Lighting visibility, usable control. |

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

AI Turbo Engine/Vantage were **not found** in checked StartApps, Appx inventories
or uninstall lists. The current BIOS controller remains unchecked.

**Approved lighting follow-up:** Jason approved switching the ring to Windows
Dynamic Lighting. Windows Settings was inspected visually: it reported **no
Dynamic Lighting-compatible devices**, and **Use Dynamic Lighting on my devices**
was Off. That switch was changed to **On** and verified. Windows still reports no
compatible device. Foreground-app priority and other settings were left unchanged.

The next step requires Jason at the Yoga's keyboard: restart, press **F1** (or
**Fn+F1**) at the Lenovo logo, then select **Devices → Lighting Setup → Lighting
Control → Windows Dynamic Lighting**. Save and exit with **F10** (or **Fn+F10**).
The installed BIOS menu and selected value are not yet verified. After Windows
starts, re-enumerate `LampArray` and inspect Dynamic Lighting before implementing
colour control. No Lenovo installation or BIOS update is part of this procedure.
[Model-specific instructions][guide-controller], [official F1/F10 corroboration][bios-keys].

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
Sensor data stays on the Yoga; colour buttons remain disabled without usable lights.

Research improves the initial idea: respect event semantics/access/timing, prefer
presence transitions where supported, and retain the face's microphone indicator
because lighting control can be unavailable. The existing explicit voice tap stays.

Options (proposals, not enabled behavior):

1. **Recommended now: keep deliberate touchscreen activation.** Raw motion is
   demonstrated; neither presence-triggered behavior nor case-tap recognition is ready.
2. **Experimental presence:** expression/wake only after reliable leave/return
   detection is demonstrated. Presence never opens the microphone.
3. **Later ring status:** listening/thinking glow, brightness-limited, after control works.
4. **Later case gesture:** tap-to-talk after reliable gesture and false-trigger testing.

## Current step and required handoff

**Step: Windows Dynamic Lighting enabled; awaiting the approved BIOS controller switch.**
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
The separately approved Windows lighting switch is recorded above. Smart App Control and
command approvals stay on.

Both physical checks are complete and their observation processes have stopped.
Reliable presence transitions and useful distance reporting remain unverified. Any install,
setting/driver/BIOS change beyond the approved lighting switch needs separate approval; Jason handles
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
