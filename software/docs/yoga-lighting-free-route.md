# Free lighting deployment proposal

6 December 2026 — proposal for Jason's review, not an approved Store submission.

## Recommendation

Package the lighting helper as a **full MSIX app**, distributed through a
**private Microsoft Store audience containing only Jason**. The new Individual
developer onboarding is free, and Microsoft signs Store MSIX packages after
certification. This route requires no signing subscription and keeps Smart App
Control enabled. Start account registration at `storedeveloper.microsoft.com`;
other entry points can show the legacy paid flow. [Registration][registration], [Store signing][signing].

The current source prepares a **sparse identity package** with an external executable.
It has not been converted to the proposed full Store package.
Sparse packages cannot use direct MSIX Store submission. The full package must
contain the executable and assets; its installed files stay inside the package.
Store signing is not a signature for an arbitrary executable copied elsewhere. [Distribution formats][distribution].
Robot-driven physical colour changes remain unverified, even though Windows now detects the ring.

## Implementation to prepare

- Keep the paired `127.0.0.1` page, private command pipe, bounded test lease,
  parent/heartbeat checks, fixed colours and 20% brightness cap. Presence and
  tap data remain on the Yoga. Lighting needs no runtime cloud service or voice key.
- Build the full package using Partner Center's assigned identity. Adapt runtime
  identity checks and the launcher to resolve the installed package safely,
  instead of starting the old external executable. Retain the documented
  `com.microsoft.windows.lighting` extension. [Lighting requirements][lighting].
- Add a small visible launch/status window explaining the Yoga and local robot
  requirements, whether control is available, and how to stop the test. This is
  our proposed way to make first launch understandable and unsupported hardware
  diagnosable; it is not a claim that every background app must have a window.
- Prepare the `runFullTrust` justification, privacy-policy URL, accurate listing,
  screenshots, age-rating answers and certification notes. Disclose the local
  companion dependency and explain how reviewers can test it. Store approval of
  the restricted capability is required. [Capabilities][capabilities], [Policies][policies].
- Validate package identity/assets and repeat the local pairing/lifecycle tests.
  After Store installation, verify native availability, physical colours and
  return of control to Windows. Package preparation alone cannot prove these.

## Jason's steps and approval boundaries

1. Accept or decline this Store route. Creating an account is not authorized yet.
2. If accepted, complete Microsoft sign-in, government-ID/selfie verification and
   developer terms directly with Microsoft. Credentials and identity documents
   stay out of chat and the repository.
3. Review the finished package, privacy text, listing and audience before approving
   upload/submission. Choose **Private audience on the first submission**, add
   Jason's personal Microsoft account, and leave automatic public release unset.
   A work/school account cannot acquire it; “not discoverable” alone is not private.
   A public submission cannot later become private. [Audience rules][audience].
4. After certification, separately approve installation from the private Store
   listing on the Yoga and any required Windows lighting-priority adjustment.

Private distribution still requires certification; Microsoft's stated process
can take up to three business days, with restricted-capability review potentially
adding time. Acceptance is not guaranteed. This proposal adds no open-source
publication or repository licence-change requirement. [Certification][certification].

## Other free routes checked

- **OpenRGB 1.1:** the official Windows x64 portable archive was downloaded only
  for signature inspection. `OpenRGB.exe` and 13 bundled DLLs were `NotSigned`;
  two DirectX DLLs were Microsoft-signed. Nothing was executed or installed.
  This does not prove SAC blocks that build: reputation can also permit unsigned
  software. It does mean neither SAC acceptance nor Yoga control is verified.
  Local evidence is in ignored `.next/free-lighting-research/openrgb-signatures.json`.
  [Official release][openrgb], [SAC trust rules][sac].
- **Artemis / SignalRGB:** Artemis's documented LampArray companion trusts a
  self-signed certificate; that does not establish SAC compatibility. SignalRGB
  documents most Local API endpoints as Pro features, so no free robot-control
  route was established. [Artemis companion][artemis], [SignalRGB API][signalrgb].
- **SignPath Foundation:** free trusted signing is conditional on an approved
  open-source licence, a released/documented project and verifiable builds.
  This repo has no selected licence; applying would need a separate decision
  and Foundation acceptance. [Eligibility][signpath].
- **Chrome WebHID:** explicit permission and standard HID report access make a
  read-only feasibility probe conceivable, but access to this ring and coexistence
  with Windows lighting ownership are unverified. It is not an established
  substitute for the documented background LampArray controller: Chrome uses
  direct HID handles rather than LampArray's user-priority arbitration. A
  successful open alone would not prove write access or compatible ownership.
  No device permission was granted and no reports were sent.
  [Chrome API][webhid], [Windows handle implementation][chrome-hid],
  [Windows lighting ownership][lighting].

**Current step:** research found a free supported path; waiting for Jason to accept the Store account/verification flow before converting and submitting.

[registration]: https://learn.microsoft.com/en-us/windows/apps/publish/whats-new-individual-developer
[signing]: https://learn.microsoft.com/en-us/windows/apps/publish/faq/get-started-with-the-microsoft-store
[distribution]: https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/choose-distribution-path
[lighting]: https://learn.microsoft.com/en-us/windows/apps/develop/devices-sensors/lighting-dynamic-lamparray
[capabilities]: https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/app-capability-declarations#restricted-capability-approval-process
[policies]: https://learn.microsoft.com/en-us/windows/apps/publish/store-policies
[audience]: https://learn.microsoft.com/en-us/windows/apps/publish/publish-your-app/msix/visibility-options
[certification]: https://learn.microsoft.com/en-us/windows/apps/publish/publish-your-app/msix/app-certification-process
[openrgb]: https://openrgb.org/releases.html
[sac]: https://learn.microsoft.com/en-us/windows/security/application-security/application-control/app-control-for-business/design/create-appcontrol-policy-for-lightly-managed-devices
[artemis]: https://raw.githubusercontent.com/Artemis-RGB/Artemis.Plugins.Devices.DynamicLighting/master/README.md
[signalrgb]: https://docs.signalrgb.com/developer/signalrgb-api/introduction/
[signpath]: https://signpath.org/terms
[webhid]: https://developer.chrome.com/docs/capabilities/hid
[chrome-hid]: https://raw.githubusercontent.com/chromium/chromium/main/services/device/hid/hid_service_win.cc
