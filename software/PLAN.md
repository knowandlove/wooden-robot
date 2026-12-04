# Wooden Robot product plan

## Goal and first runnable slice

Build a local-first robot app that works on a laptop with no hardware, cloud
account, API key, or database service. The Yoga Mini is now the hub, following
the Hub and aux bots decision in DECISIONS.md; the original Pi plan below is
historical. The Pi 5
currently also stands in for the head: Raspberry Pi OS 64-bit Desktop, hostname
`robot`, with the framed 7-inch display attached. The benchmark is active again
as a separate workstream; no renderer decision for the physical Zero is implied.

The first slice includes a Node/TypeScript core, simulated hardware, a Next.js
phone-friendly control app, and a separate state-driven face view. A simulated
utterance moves idle → listening → thinking → speaking → idle. Mute interrupts
work and remains muted until explicitly released. Cartridge insertion changes
behavior; head movement, LEDs, camera, mic, speaker and screen are visible fakes.
Cartridges/settings are editable without code and persist locally across restart.

## User choices — answered

Jason selected OpenAI, Companion / Focus / Music demo cartridges, face recognition,
and a real Home Assistant integration once his instance is available. The first
slice uses a deterministic AI simulator, explicitly synthetic camera/recognition
events, and simulated home actions. Real face enrollment consent, retention, local
embedding storage and deletion remain open; no biometric data is collected now.
Home Assistant URL, access, credentials and permitted actions remain open.
These implementation items stay under Candidates; existing Locked items are untouched.

## Architecture

- `software/robot`: one npm project. Next.js + React + TypeScript for readable UI.
- Separate long-lived Node core process owns state, commands, cancellation,
  hardware adapters, cartridge definitions and persistence. It does not live in
  a Next.js request handler. JSON HTTP commands and server-sent events carry full
  snapshots, including on reconnect; multiple clients share the same core.
- The Next.js server proxies `/api/*` to the loopback core. Provider credentials
  remain server-only, loaded from the hub's private environment file for voice.
- No Supabase dependency for local development. Local JSON writes use atomic
  replacement in an ignored data directory. Corrupt data must fail clearly,
  never silently overwrite user configuration.
- No Vercel hosting of the core: it needs a persistent process beside the robot.
  Hosting a remote phone frontend later needs explicit authentication and a
  secure path to the home robot; that is a separate deployment milestone.
- Use a web app with manifest, touch icon and standalone display metadata for
  Add to Home Screen. Native iOS is not needed for this slice. Reliable background
  audio and deeper OS integration could justify native later. A LAN HTTP page is
  sufficient for the simulator; device mic permissions/service workers require
  a secure context. The Windows face uses localhost's secure context; live phone
  voice still needs a separate authenticated HTTPS integration.

## Hardware boundary

Typed drivers cover screen/touch (including rotation metadata), camera, reSpeaker
microphone/direction-of-arrival/hardware mute, mono speaker/amp, pan and tilt servos
and their bus adapter, NFC reader, RGBW LEDs/level shifter, and USB hub connectivity.
Passive wiring and power are modeled as status, not invented controllable hardware.
The core consumes interfaces, never GPIO or browser APIs directly. Simulator events
use the same paths real adapters will use. Real driver implementations come later.

Pan is centrally capped at ±90°. Tilt is a conservative simulator-only ±20° range,
not a physical calibration. LED brightness is capped at 20% pending power testing.
Screen rotation defaults to 0° (normal/upright), matching CONTRACT.md v1.2 and
the assembled display. Keep rotation in one configuration setting for a possible
future refit; do not rotate the current screen or its touch coordinates 180°.
There is no software backlight control. NFC insertion must not automatically move
the physical head to receive a cartridge. Fake camera images must be clearly labeled.

## Milestones

1. **Current slice:** simulator/core state machine, cancellation and safe bounds;
   live phone dashboard; state-driven face; editable cartridges/settings; simulated
   camera/head/mic/speaker; key-free AI provider pipeline; tests and run instructions.
2. **Pi display now:** run this same simulator on `robot`, with a production build
   and a separate Chromium kiosk profile on `/face`; use the phone as the control
   surface. Configure 1024×600, normal orientation, 100% scaling. Follow
   [Pi setup](robot/PI-SETUP.md). Drivers and AI remain fake.
3. **Privacy and access gate — mandatory before real capture or enrollment:**
   implement explicit pairing/login, authenticated sessions, and authorization on
   every control API, state/SSE stream, and camera frame/stream endpoint. Cover
   origin validation and CSRF protection for mutations, session expiry/logout,
   and revocation of paired devices. Provision trusted HTTPS before enabling a
   phone microphone; LAN HTTP is only for the simulator. Test unauthenticated,
   expired/revoked, cross-origin and cross-session access, including open SSE and
   camera streams after revocation. Real camera/microphone drivers and face
   enrollment must remain disabled until this gate is implemented and tested.
4. **Voice provider integration after the gate:** GPT-Live over WebRTC on the
   paired local Windows face; server-created sessions and server-only API key.
   Explicit tap/consent, short quiet timeout, persistent daily minutes cap,
   audible playback and conservative provider-error recovery. No always-on
   recording. Phone/aux-bot voice needs authenticated HTTPS and its own tests.
5. **Head connection:** authenticated protocol, heartbeat/reconnect and safe
   failure; real device drivers, calibrated tilt limits, configurable screen/touch
   rotation defaulting to 0°, on-device checks. Apply the access gate before any
   real camera/microphone driver can activate.
6. **Camera/home purpose after the gate:** selected face recognition requires
   explicit enrollment consent, defined retention, local embedding storage,
   identity deletion, and tests. Home Assistant needs a real instance, restricted
   permissions, and server environment credentials. Until then, recognition and
   home actions remain clearly labeled simulations.
7. **Deployment:** Pi services, secure phone access, updates and recovery. Measure
   the current face on the Pi 5 now and then on the Zero when it arrives. The
   separate constrained benchmark remains an early stress test, not Zero emulation.

The current simulator has no login and must stay on a trusted local network.
Installing it on the Pi does not satisfy the privacy gate or authorize real
capture, enrollment, or public exposure.

## Acceptance checks for this slice

- One documented command starts core and web app; UI works at phone width.
- No secret or network provider required for a simulated conversation.
- Two clients observe the same state; reconnect receives the latest snapshot.
- Insert/eject and add/edit cartridges; restart retains definitions and settings.
- Idle/listening/thinking/speaking/muted visibly affect face, LEDs and status.
- Mute cancels in-flight response/playback; late provider results cannot unmute.
- Head commands reject out-of-range/nonfinite values; brightness stays capped.
- Simulated camera can be disabled; no device camera is accessed by default.
- Core tests, TypeScript/build, and browser interaction checks pass. Report any
  unavailable hardware/provider checks without claiming they passed.

## First-slice delivery

Implemented the simulator, core state machine, hardware and provider boundaries,
phone dashboard, state-driven `/face` view, cartridge/settings persistence,
Focus timer, Music demo, synthetic camera/recognition and Home Assistant demo.
The simulator does not call OpenAI, enroll real faces, or contact Home Assistant.

Validation: 11 core tests; TypeScript and production build; phone-width and desktop
Chromium checks including two live clients, interrupted speech, cartridge creation,
camera privacy, bounded movement, focus/music controls, and a full process restart
with persistent cartridges and a fresh live snapshot. Physical iPhone Safari and
Pi hardware have not been tested here. Next: verify the simulator on the Pi 5
display and from the phone, then implement and test the pairing/authentication
gate before enabling any real camera, microphone, or face enrollment.


## Pi boot and current-face benchmark follow-up

The Pi desktop simulator has been confirmed working by Jason. Provide a single
installer for system app service plus graphical-session kiosk, reusing NodeSource
Node 22 when compatible or installing a verified fallback. Enable desktop
autologin for the invoking user (scoutbot), preserve settings and existing desktop
startup configuration, use --password-store=basic, and always serve the eyes-only
full-bleed /face route. Require a physical reboot/idle-blanking check on robot.

The new benchmark targets the live React face at 512/384 MiB and quarter CPU;
Chromium and its supervisor are capped, while the Pi 5 core/web server remain
outside. It pauses/restores only the managed kiosk. It cannot prove Zero hardware
performance. Jason will run it through Pi Connect because this cloud environment
has no route to robot.local. See robot/BOOT.md for the command and reports.
The real camera/microphone pairing and authentication gate above remains in force.

## Windows GPT-Live v1 — 4 Dec 2026

Jason requested `gpt-live-1.1` with `POST /v1/live/sessions`. The Windows launcher
enables loopback-only voice with local pairing, HttpOnly signed browser cookies,
origin checks, and authorization on control/state/SSE APIs. The core also requires
an internal token. Revocation closes open streams; web restart invalidates cookies.
The simulator's optional LAN mode cannot create voice sessions. Camera capture,
real hardware drivers and face enrollment remain disabled.

A face tap requests microphone permission and starts WebRTC; a second tap stops
it. Microphone and decoded speaker activity animate listening/thinking/speaking.
Thirty quiet seconds close the session, rather than leaving billable standby.
The server also enforces a 15-second heartbeat watchdog and a five-minute session
reservation, starting closure ten seconds before its deadline. No automatic voice
reconnect or provider-create retry. Unsupported backend delegation ends the session;
choosing a separate reasoning model and its costs remains open.

`%LOCALAPPDATA%\WoodenRobot\voice.env` contains the private key and adjustable
`ROBOT_VOICE_DAILY_MINUTES` (default 20). All connection time counts, including
the provider's 15-second initialization minimum. The local ledger survives restart;
uncertain creation/closure blocks further starts until reconciled. This is a
conservative application minutes guard, not a guaranteed provider dollar ceiling.
Audio/transcripts are not saved locally; audio is sent to OpenAI during a session.

Acceptance: mocked provider, access-control and browser tests pass, including
real WebRTC playback through the face hook in Edge and Chrome. Jason confirmed
audible voice on the physical Yoga on 4 Dec 2026. Microphone input, decoded output,
provider closure and usage accounting are verified. The successful session closed
on unsupported backend delegation; the physical quiet trigger is not established
by that session, although the 30-second timeout passes automated tests. See
[Windows voice setup](robot/WINDOWS.md). Existing login startup launches the app
idle; it must never create a paid session by itself.
