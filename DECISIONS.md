# Decisions

Append only. Nothing moves to **Locked** without Jason saying so.

## Locked

- Half-dome form: louvred 200 mm wooden sphere behind a thick wood-framed 7"
  screen, on a black cylindrical turntable base. 8 inches deep.
- Whole rings for the dome — 18 boards, one ring per board.
- Wooden **cartridges**, not tokens. 40 × 65 × 12.7 mm (half an inch: five glued
  basswood layers; Jason's sheets measure about 2.54 mm, not 3 mm), slide into a slot in the front of the base, magnetic snap, 22 mm
  left sticking out. Hand-painted labels with a bold icon on the bottom third
  (the part that stays visible when loaded).
- Head does **not** move to accept a cartridge. Rejected as unnecessary motion.
- Two computers: Pi Zero 2 WH in the head, Pi 5 as the brain on the network.
- Screen orientation: upright as assembled (3 Dec), no software rotation needed.
  Rotation stays a config setting. (Corrects the earlier "rotated 180°" entry.)
- Head pans ±90°. No slip ring.
- Build order: face first, then dome middle layers, then the rest, then base.
- Robot voice: the $2 enclosed 4 Ω 5 W speaker in the head. No room reserved in
  the base for a bigger speaker; the salvaged Nest Audio is not used (3 Dec).
- Base signed off (4 Dec): 130 × 56 mm cylinder, printed in matte black, lightly
  sanded and sealed. Clean-cut cartridge slot (no inset panel). No battery bay;
  the robot is always plugged in.
- Base inside (4 Dec): the turning motor sits straight under the centre and turns
  the head directly, with no gears. A 6814 ball bearing carries the head. The cable
  coils around the centre, so it never pulls. Cartridge reader in a tunnel under
  the slot, 5V power board and motor board on the floor at the back, power socket
  at the back. Every print is made without supports.
- Cartridge slot is its own small print (4 Dec), made standing up like the Kit 1
  test block that fit, and screwed in behind the base's opening. Fit changes mean
  reprinting only that part. Dome spacers are 6.92 mm to suit 2.54 mm sheets.

## Candidates

- Face renderer on the Zero: Chromium kiosk vs native framebuffer/SDL. **Open —
  this is the project's highest technical risk.**
- Base motor cradle and turntable coupling: shapes wait for the real motor, so the
  shaft position and horn can be measured.
- Smart home: Home Assistant vs staying on Google Home. Household decision.
- PN532 on I2C (proposed) vs UART (more robust over the long run to the base).
- Speech-to-text location: on the brain, or cloud.

### Simulator product — 3 Dec 2026

- Jason selected OpenAI as the first provider direction; STT, conversation and TTS
  stay swappable, with a key-free simulator first. Exact models remain candidates.
- First cartridges: Companion, Focus timer, Music demo (simulated playback).
- Camera direction: recognize familiar people. Enrollment consent, local embedding
  storage, retention/deletion and unknown-person behavior remain to be decided.
  First slice uses synthetic identities only, never real biometric capture.
- Home Assistant: plan a real integration when Jason's instance is available.
  URL, credentials, allowed entities and confirmation rules remain open.
- Implementation candidates: Next.js phone web app, separate TypeScript core,
  HTTP commands + SSE snapshots, local atomic JSON configuration. No Supabase
  or Vercel dependency for the first runnable local slice.
- Simulator-only tilt range ±20°; real tilt requires calibration. LED brightness
  capped at 20% pending power testing. Zero renderer benchmark remains parked.

### Pi desktop follow-up — 3 Dec 2026

- CONTRACT v1.2 supersedes the earlier rotation assumption: default 0°; keep an
  explicit 0°/180° setting for a future refit. The physical `/face` has no bezel.
- Benchmark work is active again once the Pi desktop is ready, superseding the
  earlier parked status. The original HTML benchmark and new app are distinct targets.
- Pairing/login is a required gate before real camera/microphone or enrollment.
  Pairing method, session policy and HTTPS provisioning remain to be implemented
  and tested, as specified in PLAN.md; simulator LAN access stays unauthenticated.

### Pi boot follow-up — 3 Dec 2026

- Jason confirmed the simulator works on Pi 5 `robot` as user `scoutbot`.
- Boot uses a system app service and a desktop-session kiosk user service, with
  desktop autologin explicitly requested. Chromium uses --password-store=basic
  in a dedicated robot profile. This does not authorize real capture.
- Reuse compatible NodeSource Node 22; install the verified Node fallback if the
  packaged runtime is too old. Service startup pins the selected executable.
- The current React face has its own 512/384 MiB benchmark, with browser limits
  separated from the Pi 5 core. Physical results and reboot checks are pending
  Jason's Pi Connect run; cloud tests are not Zero performance evidence.

## Open questions

1. Can the Zero 2 W drive the face at 1024×600 smoothly, and with what renderer?
2. How do head and brain talk, and what happens when they can't?
3. Real delay from end of speech to first spoken word?
4. Home Assistant — yes or no?
5. How are cartridge modes defined so Jason can add one without code?
6. What does the camera actually earn its place doing?
7. Glow test never done.
8. Fit-test coupon results never reported.

## Hub and aux bots (architecture shift) — 4 Dec 2026

Jason decided this in chat with Claude. Software should read this before planning new work.

### Locked

- The Lenovo Yoga Mini (Core Ultra 5, 16 GB, Windows 11) is the **hub brain**. It stays on Windows.
- The wooden robot we have been building sits on top of the Yoga as the main desk bot ("hub robot").
  Its 7 inch screen plugs straight into the Yoga by HDMI + USB touch. No Pi Zero in this head.
- Hub robot v1: stacked-wood "Halo" collar on the Yoga (11 rings, 27.9 mm), flat cartridge slot with
  NFC reader under it, head fixed. Turning is added later. Signed off 4 Dec. See `hardware/cad/hub_v1.py`.
- Later, Pi-powered **aux bots** (desk, around the house): a face, mic and speaker that talk to the hub
  over Wi-Fi. First aux bot: no turning, does take NFC cartridges, lives on a charger dock and can be carried.

### Candidates (not decided)

- Drop the Pi 5 from the hub robot: motor adapter, PN532 and LEDs would reach the Yoga over USB instead of GPIO.
- Use the Yoga's built-in 2 W speaker and two front mics for the hub robot. Sound test not done yet.

### Open

- The Yoga's speaker and mics are untested for this use, and sound under Linux on this model is unproven (hence Windows).
- The pin map in CONTRACT.md describes the Pi wiring and is not yet updated for a USB-only hub robot.

### Windows hub setup follow-up — 4 Dec 2026

- Jason requested running `software/robot` on the Windows Yoga hub, then automatic
  startup after login once the physical face works by hand. Smart App Control
  stays enabled; administrator steps remain a human handoff.
- Deployment implementation: reuse installed Git, Node and Edge; production core
  and web app bind to localhost, with per-user data/logs outside the repository.
  A dedicated Edge kiosk uses the directly attached 1024×600 screen. This remains
  the key-free simulator; USB drivers, real voice/camera and aux-bot transport are
  separate work.
- Remote Desktop exposes a virtual monitor instead of the physical panel. The
  Windows launcher waits for a local session with one matching display. Physical
  display placement and a real login test must be verified at the Yoga before
  declaring its unattended startup complete.
- Jason subsequently confirmed that the face fills the physical panel and
  authorized login startup. The per-user shortcut was installed and its actual
  launch path tested; a full sign-out/sign-in cycle remains untested. At his
  request, the canvas and fullscreen face backgrounds are now pure `#000000`.

### Voice — 4 Dec 2026

- **Locked (Jason, in chat with Claude):** the robot's voice is OpenAI GPT-Live (`gpt-live-1.1`).
- Sessions open only while someone is talking: a local trigger on the hub starts one (a tap for v1,
  a wake word later) and a quiet period ends it. No session is held open all day; standby is billed.
- The API key lives in an environment file on the hub PC. Never in chat, never committed.
- **Open:** which backend model does the thinking; what his voice sounds like; session length and
  concurrent-session limits (not found in OpenAI's model page), which matter once aux bots exist.

### GPT-Live v1 implementation — 4 Dec 2026

- Jason requested a draft PR for tap-triggered WebRTC voice on the Windows face,
  with server-created `gpt-live-1.1` sessions, a private local environment file,
  listening/thinking/speaking states and an adjustable daily minutes guard.
- Implementation defaults for review: 30 seconds quiet before closure, 20 minutes
  per day, one session at a time, and a five-minute session reservation including
  ten seconds for closure. Initialization counts at least 15 seconds. Idle app
  startup never opens a voice session; no separate reasoning model is configured.
- Voice is limited to the paired loopback Windows app. LAN simulator mode does
  not enable capture; phone/aux-bot authentication and HTTPS remain future work.
  Local capture requires a tap and browser permission. No local audio/transcript
  history is stored. Pure-black face background and login startup are retained.
- Persistent reservations block new sessions when provider creation/closure is
  uncertain. Provider/network failures mean this is not an absolute billing cap.
  Physical microphone/speaker and live-provider verification remain pending.

### GPT-Live physical voice check — 4 Dec 2026

- Jason confirmed audible replies on the Yoga after the Chromium playback fix.
  Live microphone input, decoded output, provider closure and usage accounting
  were verified. No session remained open after the check.
- The successful session ended when GPT-Live requested an unconfigured backend;
  v1 closes instead of invoking another paid model. Choosing that backend remains
  open. The 30-second quiet timeout passes automated tests; this particular live
  session does not independently verify its physical quiet trigger.

### Voice experience planning — 4 Dec 2026

- Jason asked Codex to own implementation of voice as the project's central
  experience. He selected a playful, expressive character, durable memory only
  for facts he explicitly asks to remember, and the current 20-minute daily cap
  while tuning. These user choices do not select a reasoning model or extra spend.
- Jason explicitly authorized merging PR #8; it is now merged. Subsequent voice
  work remains draft PRs for review, without standing authorization to merge.
- Candidates: one small Yoga-owned Responses worker behind GPT-Live client
  delegation, shared truthful voice state, short RAM-only continuity after quiet
  closure, and explicit local fact storage with review/delete controls. See
  `software/PLAN.md` for the delivery order and acceptance criteria.
- Proposed, not enabled: an additional $0.25/day reasoning allowance, including
  evaluation calls; compare GPT-6 Luna and GPT-6.2 Sol under the same limits.
  OpenAI-managed Responses delegation is the simpler alternative. Architecture,
  extra spending, final voice and precise continuity retention remain for review.

### Robot form — 4 Dec 2026 (hardware, Claude with Jason)

- **Signed off by Jason:** the head is no longer a sphere. It is a "tiny television": the framed 7 inch screen is
  the face, with nine spaced wood rings behind it tapering to a solid back cap, on four front-to-back rods.
  Cut files exist (`hardware/cad/tvhead_fab.py`). The sphere dome (kit 3) is shelved.
- **Signed off:** a short printed neck (62 mm wide, 30 mm tall, matte black) between body and head. It is the
  future turning joint; the motor would sit in the head. The 6814 bearing no longer fits this design.
- **Candidate, liked but no files yet:** the body is a drum of spaced wood rings that encases the Yoga and the
  cartridge collar (about 154 mm wide, 84 mm tall), open at the back for ports. Blocked on photos of the Yoga's
  vents, underside and edges.
- Screen is still 1024x600, upright, driven from the Yoga. Nothing here changes the face software.
- Software note: the Yoga's two microphones will sit behind wood rings once the body exists, and the speaker inside
  a wood drum. Noise, echo and quiet-detection tuning should be repeated after the body is built.

### Voice plan answers — 4 Dec 2026 (Jason, in chat with Claude, after reading the PR #9 review)

- **Locked:** the extra reasoning allowance of $0.25 per day is approved.
- **Locked:** before saving a "remember that" fact, the robot repeats it back and waits for a yes.
- **Locked:** Jason wants one dedicated memory app where he manages everything the robot knows; it is the memory hub.
  Where it lives and whether it connects to any memory system he already uses is open.
- **Locked:** the listening and talking animations on the face need work; Jason judged them not good enough yet.
- **Locked:** before building, agents research current best practice for the thing being built and say whether it
  beats what they already planned.
- **Locked (Jason, same day):** the Yoga-managed reasoning worker, not OpenAI-managed delegation.
- **Locked (Jason, 4 Dec):** the memory hub is its own page in the robot app with a small
  local database file on the Yoga; Jason's existing mem0 store stays separate, and only memories he picks are copied in (one-way, no automatic sync; confirm the import is practical first).

### Voice implementation follow-up — 4 Dec 2026 (Jason in Codex)

- Jason subsequently approved the Yoga-managed reasoning worker. The approved
  extra allowance remains $0.25/day, alongside the current 20-minute voice cap.
- Memory is its own page in the robot app with a small local database outside
  the repo, listing saved facts with add/edit/delete/search. Jason selected phone
  access from the start with secure sign-in. The secure access mechanism remains
  a proposal; no plain LAN exposure is authorized as a substitute.
- Existing mem0 memory stays separate. Jason wants individual selected copies,
  each labeled with its source, and no automatic sync. Research feasibility before
  committing to the import implementation. The current connector reconnection
  fails because its OAuth client registration is not found; no facts were copied.
- Before any spoken remember request persists, repeat its exact wording and wait
  for a yes. A request alone is not confirmation; canceled or changed proposals
  must not save. This supersedes the earlier save-then-confirm plan wording.
- Jason requested a dedicated OpenAI project/key for the robot. Configure a
  project-scoped monthly limit, preserving the separate daily application guards.
- Research current practice and explain/cite the findings before each increment.
  Make live microphone capture unmistakable during listening and talking. Repeat
  noise, echo and quiet tuning once wood rings surround the mics and the speaker
  sits inside the wooden drum. All new PRs remain drafts; do not merge.

### Memory phone access and key isolation — 4 Dec 2026 (Jason in Codex)

- Jason selected the existing private Tailscale connection for secure phone
  access to Robot Memory. Implement HTTPS, owner identity checks and app sessions
  before enabling the endpoint; preserve loopback listeners and local kiosk access.
- Jason confirmed that the working scoutbot API key belongs to a project that
  also contains other work. A separate robot project/key is needed for his requested
  project-level spending isolation, not to add model capabilities. Leave the old
  project and key intact. The new key stays in the private local environment file.

### Existing OpenAI project and key retained — 4 Dec 2026 (Jason in Codex)

- Jason explicitly changed the preceding setup decision: keep the robot in the
  existing shared OpenAI project and use the existing scoutbot key for voice and
  reasoning. Do not require a separate project, service account or replacement key.
- Keep the robot's adjustable 20-minute daily voice cap and approved $0.25/day
  reasoning allowance. Leave shared provider billing settings unchanged; the
  earlier robot-only $40/month project-limit suggestion is superseded.
- The key remains in the private local voice.env file. This decision does not
  change mem0's separate source store or repair its connector authentication.
- Draft PRs remain drafts. This correction does not merge or deploy them.
