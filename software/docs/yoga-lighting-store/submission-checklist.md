# Private Store submission checklist

Jason accepted the free full-MSIX route. His individual Apps & Games account and
Partner Center access were verified on 6 December 2026. Product `9PLDWGLDDJNG`
has a draft submission; its package has not been uploaded, submitted, published or
installed. Publishing these software documents in the existing draft PR is already
authorized. Final Store upload/submission and installation still need Jason's review.

## Package and listing

- [x] Check package identity against Partner Center: product `9PLDWGLDDJNG`, name
  `jamilack.RobotYogaLighting`, publisher `CN=E1721C7A-A0D9-415B-942A-1CB9EED68876`,
  display publisher `jamilack`, reserved display name `Robot Yoga Lighting`.
- [x] Build a complete x64 MSIX containing the executable and assets. Retain
  only needed capabilities and the Windows lighting extension. No sparse external EXE.
- [x] Compile the native helper and pass its 54 hardware-free checks. Validate the
  complete package with MakeAppx's semantic validation, then inspect its archive.
- [x] Pass 66 core tests, TypeScript checking and the synthetic Chrome browser test.
  The browser test ran as the normal user outside the restricted tool sandbox.
- [x] Inspect the unsigned executable's no-argument status/help window at 640 × 422,
  maximized at 1024 × 552, and at 2560 × 1392 on the larger Remote Desktop display.
  It displayed the expected missing installed identity;
  no hardware was accessed. Close status removed its window normally. No matching
  helper Code Integrity 3077/3033 event appeared in the 40-minute check.
- [x] Run `--identity` with a minimal environment and redirected stdout. Exit code 0,
  protocol 1 and public metadata matched; `hasPackageIdentity=false` was expected.
  This is not proof of installed alias activation.
- [ ] Obtain signed installed runtime evidence. No physical colour result is claimed.
  Windows App Certification Kit is unavailable, so no WACK pass is claimed.
- [ ] Complete the runtime/reviewer gaps in [certification.md](certification.md), then
  record actual package, installation, launch and lighting test results.
- [x] Capture a genuine 2560 × 1392 product image and re-encode it as PNG without
  resizing, overlays or fabricated content. Local asset:
  `software/robot/build/yoga-lighting/status-window-large.png`, 225,892 bytes,
  SHA-256 `9CB812DDEC2D9A92CE0E6ACF1A7191ACABB5F1272A3E1FC37746E3A13866AF72`.
  It meets Store format/dimension requirements and is available for review, not uploaded.
  [Screenshot requirements](https://learn.microsoft.com/en-us/windows/apps/publish/publish-your-app/msix/screenshots-and-images).
- [ ] Review [listing.md](listing.md) and the image caption **Status and requirements
  before installation.** The image correctly shows no matching installed identity;
  replace it with an installed-state capture if Microsoft requires one. It does not
  prove installed operation or physical colours.
- [x] Verify repository visibility: `knowandlove/wooden-robot` is public. Prepare the
  privacy policy and existing public issue tracker as the support page; no hosting
  service or repository visibility change is needed.
- [x] Save and verify Store Properties as complete: Utilities & tools category, no
  personal-information collection, public repository website and issue-tracker support
  links. OneDrive app-data backup is unchecked; no personal contact details were entered.
- [x] Verify the published [privacy URL](https://github.com/knowandlove/wooden-robot/blob/codex/yoga-sensors/software/docs/yoga-lighting-store/privacy.md)
  without signing in: HTTP 200 and the expected policy title/body were returned.
  Microsoft requires an accessible privacy URL but does not
  specifically guarantee acceptance of GitHub Markdown hosting. Review the final policy
  as part of the Store submission handoff.
- [x] Retrieve and hash the exact public source archive for reviewers; the commit,
  URL and SHA-256 are recorded in [certification.md](certification.md).

Prepared unsigned package: `software/robot/build/yoga-lighting/RobotYogaLighting.store-unsigned.msix`.
Version: `1.0.0.0`; SHA-256:
`1DCDAF8E906E83EDADA29ED03538373216F678E8D0BDF9791C3762E21855DF82`.
The package is a local build artifact, not a committed binary or an installed app.
Build validation is not a certification or runtime pass.

Win32 packages need a privacy policy even without personal-data collection.
[Store policy 10.5.1](https://learn.microsoft.com/en-us/windows/apps/publish/store-policies).

## Audience and price — choose before the first submission

- [x] Pricing and availability → Visibility → Audience: **Private audience**, saved.
- [x] Create/select **Robot Yoga owner**, a known-user group with one member: Jason's personal Microsoft
  account. Work/school accounts are not supported for this audience. Keep the email out
  of the repository and screenshots.
- [x] Set price to **USD 0**; leave **Make this product public on** unchecked, saved.
- [ ] Use the manual publishing hold if Jason authorizes certification but wants a
  separate release decision. [Publishing controls](https://learn.microsoft.com/en-us/windows/apps/publish/publish-your-app/msix/manage-submission-options).
- [ ] Verify the account on the Yoga's Microsoft Store matches the invited account.
- [ ] Use the private Store listing after approval. “Not discoverable” alone is not a
  private audience; do not select public distribution as a workaround.

[Microsoft private-audience rules](https://learn.microsoft.com/en-us/windows/apps/publish/publish-your-app/msix/visibility-options).
Private distribution still requires certification. No paid signing service is planned;
Microsoft signs accepted Store MSIX packages during publication.
[Store signing](https://learn.microsoft.com/en-us/windows/apps/publish/publish-your-app/msix/app-certification-process).

## Age ratings — answers prepared, no rating generated

The questionnaire was inspected and **All Other App Types** selected. Answers were
No for packaged rating-sensitive content, user exchange, online content, age-restricted
items, precise location, digital purchases, cash/crypto/NFT rewards, browser/search
engine, news/education, direct ratings-board ratings and physical-media distribution.
These describe this lighting package, not the separate robot voice app.

All questionnaire sections showed complete and **Preview ratings** became available.
Preview was not clicked; the questionnaire was not saved or submitted, and no generated
rating is claimed. The form is left open for the next step. The page explicitly says
the publisher display name and email are shared with IARC. Jason's approval for that
disclosure and any presented terms is required before proceeding.
[IARC terms](https://go.microsoft.com/fwlink/?linkid=837701).
[Age-rating process](https://learn.microsoft.com/en-us/windows/apps/publish/publish-your-app/msix/age-ratings).

## Release coordination

The launcher checks the exact expected helper version. For the initial release this
is `1.0.0.0`. Coordinate each Store helper update with a matching robot deployment of
`native/yoga-lighting/store-identity.json`; an unmatched version fails closed. Do not
promise that an automatic Store update can work independently of the robot app.

## Final handoff

- [ ] Jason reviews final text, privacy hosting, screenshots, reviewer setup, audience
  and package; explicitly approves the upload/submission action when ready.
- [ ] Resolve any Microsoft review findings. Do not promise acceptance or a same-day
  release, and do not widen the audience to resolve a failure.
- [ ] Obtain installation approval separately, then install through Jason's private
  Microsoft Store listing and test the installed package with SAC still enabled.

Step: the free private Store draft and unsigned full package are prepared. Still open:
signed installed runtime evidence, final listing/image review, IARC disclosure/terms approval,
and Jason's final submission/install approvals. Properties and pricing are complete;
no package or screenshot has been uploaded. The genuine screenshot is ready for review.
