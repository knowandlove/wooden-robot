# Free lighting deployment — prepared private Store route

Jason accepted the free full-MSIX route and completed the individual developer
account setup. Partner Center product **9PLDWGLDDJNG — Robot Yoga Lighting** has a
draft submission. **Private audience**, the one-member **Robot Yoga owner** group,
and **USD 0** are saved; automatic public release is unset. The package has not
been uploaded, submitted, certified or installed.

The new individual onboarding is free, and Microsoft signs accepted Store MSIX
packages during publishing. This avoids a signing subscription while retaining
Smart App Control and Windows lighting arbitration. No source publication or
repository licence change is required by this route. [Registration][registration],
[Store signing][signing], [private audience][audience].

## Implementation now prepared

The previous sparse identity package is superseded by a **full x64 MSIX** containing
the executable, configuration and logos. It uses the verified public Partner Center
identity in `software/robot/native/yoga-lighting/store-identity.json`, the documented
lighting extension, only the needed `runFullTrust` restricted capability, and a
package-specific execution alias. No external EXE is deployed under a custom
LocalAppData folder. Store signing applies to this installed package, not arbitrary
copies of its executable. [Package formats][distribution], [lighting requirements][lighting].

The robot resolves the current user's exact healthy registered package before each
explicit Start, checks its identity and manifest, then launches its package-specific
alias with private redirected pipes. The helper independently verifies its exact
name, publisher, family, version and application ID before device enumeration.
The expected release is **1.0.0.0**; subsequent Store updates require a coordinated
robot deployment of `store-identity.json`. Independent automatic Store helper
updates are not yet a supported release flow.

The paired page remains on `127.0.0.1`, with separate sensor/lighting opt-ins,
five-minute tests, five-second leases, parent-process checks, fixed colours and
a 20% brightness cap. Lighting requires no microphone, voice key or runtime cloud
service. The visible no-argument status/help window explains the Yoga, Windows
Dynamic Lighting and paired-page requirements without opening hardware.
[Native implementation and build](../robot/native/yoga-lighting/README.md).

Approved Microsoft SDK tools are under ignored `software/robot/build/yoga-sdk-buildtools/`.
Native outputs are under `software/robot/build/yoga-lighting/`, safe from Next.js
`.next/` cleanup. Prepared artifact: **RobotYogaLighting.store-unsigned.msix**,
version **1.0.0.0**, SHA-256:

`1DCDAF8E906E83EDADA29ED03538373216F678E8D0BDF9791C3762E21855DF82`

`build-metadata.json` records the immutable package path and hash after successful
packaging. This unsigned local artifact is not installed or a completed Store release.

## What has been verified

- **66 core tests**, TypeScript, production webpack build and synthetic Chrome
  pairing, remote-denial, lifecycle and layout checks pass.
- Native compilation, **54 hardware-free policy/manifest checks**, full MakeAppx
  semantic validation, and archive/embedded-manifest inspection pass. There is no
  sparse identity and no skipped semantic validation.
- The actual unsigned executable's **help-only, no-argument path** was successfully
  previewed as the normal Windows user, then closed. It performed no sensor reads
  or light writes. This does not verify signed installed alias activation, inherited
  pipes, Windows background ownership or physical colours.
- The separate `--identity` diagnostic ran with a minimal environment and redirected
  stdout, returning exit 0, protocol 1, matching public build metadata and
  `hasPackageIdentity=false`, expected for the unpackaged launch. This confirms the
  diagnostic response, not the installed package-specific alias or worker path.
- The initial desktop-control launch failure was not proof of SAC blocking.
  No matching helper 3077/3033 events appeared in the checked 40-minute Code Integrity
  window. SAC and command approvals remain on; no certificate, Developer Mode,
  trust-store or protection changes were made.

The screenshot gap is resolved. Jason enlarged the Remote Desktop display to
**2560×1440**, and a genuine capture of the actual help window is **2560×1392**.
Format-only conversion created `build/yoga-lighting/status-window-large.png`
(**225,892 bytes**), with no resizing or overlays. SHA-256:

`9CB812DDEC2D9A92CE0E6ACF1A7191ACABB5F1272A3E1FC37746E3A13866AF72`

It meets Microsoft's **PNG, minimum 1366×768** desktop requirements and accurately
shows **no matching installed identity**. It is local ignored build output, not
uploaded or evidence of installed success. The physical panel remains **1024×600**.
[Screenshot requirements][screenshots].

## Remaining submission and installation steps

The detailed materials live in the [Store submission checklist](yoga-lighting-store/submission-checklist.md),
[listing](yoga-lighting-store/listing.md), [privacy policy](yoga-lighting-store/privacy.md)
and [certification notes](yoga-lighting-store/certification.md).

1. Review the prepared genuine screenshot and complete the reviewer setup,
   accessible privacy URL, listing and age-rating questionnaire. Review any contact
   disclosure or terms with Jason; credentials and identity documents never enter
   chat or the repository. No rating or WACK pass is assumed.
2. Jason reviews the finished package, text, screenshot and private audience, then
   approves upload/submission. The existing one-owner private audience must stay
   private; “not discoverable” alone is not private distribution. [Audience rules][audience].
3. Address certification findings. Restricted-capability and companion/hardware
   requirements must be explained accurately; the help window alone is not physical
   functionality proof. Approval and timing are not guaranteed. [Capabilities][capabilities],
   [policies][policies], [certification][certification].
4. After certification, separately approve private Store installation and any
   necessary Windows lighting-priority change. Then verify installed identity/alias,
   pipes, Blue/Amber/Green/Off, Stop, page hide/close, five-minute expiry and release
   back to Windows. API acknowledgements do not replace physical observation.

## Other free routes checked

- **OpenRGB 1.1:** an official portable archive was downloaded for signature
  inspection only. Its EXE and 13 DLLs were unsigned; two DirectX DLLs were
  Microsoft-signed. Nothing was run or installed. This did not establish either
  SAC acceptance or rejection, or Yoga control. [Official release][openrgb], [SAC rules][sac].
- **Artemis / SignalRGB:** Artemis's documented LampArray companion trusts a
  self-signed certificate, which does not establish SAC compatibility. SignalRGB
  documents most Local API endpoints as Pro features; no free robot-control route
  was established. [Artemis][artemis], [SignalRGB API][signalrgb].
- **SignPath Foundation:** free trusted signing requires eligibility, an approved
  open-source licence, a released/documented project and verifiable builds. No
  repo licence change or Foundation application is authorized. [Eligibility][signpath].
- **Chrome WebHID:** access to this ring and coexistence with Windows ownership
  remain unverified. Chrome uses direct HID handles, not LampArray's user-priority
  arbitration; a successful open alone would not prove usable control. No device
  permission was granted or raw reports sent. Do not claim a universal Windows
  exclusive-handle rule without evidence. [Chrome API][webhid], [implementation][chrome-hid].

**Current step:** full package, private Store draft and genuine compliant screenshot
prepared; help-only preview and unpackaged identity diagnostic verified. Waiting on
remaining rating/reviewer materials and final submission approval, followed by
certification and separately approved installation. Physical colours remain pending;
no additional physical task or BIOS work is needed now.

[registration]: https://learn.microsoft.com/en-us/windows/apps/publish/whats-new-individual-developer
[signing]: https://learn.microsoft.com/en-us/windows/apps/publish/faq/get-started-with-the-microsoft-store
[distribution]: https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/choose-distribution-path
[lighting]: https://learn.microsoft.com/en-us/windows/apps/develop/devices-sensors/lighting-dynamic-lamparray
[capabilities]: https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/app-capability-declarations#restricted-capability-approval-process
[policies]: https://learn.microsoft.com/en-us/windows/apps/publish/store-policies
[audience]: https://learn.microsoft.com/en-us/windows/apps/publish/publish-your-app/msix/visibility-options
[certification]: https://learn.microsoft.com/en-us/windows/apps/publish/publish-your-app/msix/app-certification-process
[screenshots]: https://learn.microsoft.com/en-us/windows/apps/publish/publish-your-app/msix/screenshots-and-images
[openrgb]: https://openrgb.org/releases.html
[sac]: https://learn.microsoft.com/en-us/windows/security/application-security/application-control/app-control-for-business/design/create-appcontrol-policy-for-lightly-managed-devices
[artemis]: https://raw.githubusercontent.com/Artemis-RGB/Artemis.Plugins.Devices.DynamicLighting/master/README.md
[signalrgb]: https://docs.signalrgb.com/developer/signalrgb-api/introduction/
[signpath]: https://signpath.org/terms
[webhid]: https://developer.chrome.com/docs/capabilities/hid
[chrome-hid]: https://raw.githubusercontent.com/chromium/chromium/main/services/device/hid/hid_service_win.cc
