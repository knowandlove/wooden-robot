# Wooden Robot product plan

## Goal and first runnable slice

Build a local-first robot app that works on a laptop with no hardware, cloud
account, API key, or database service. The Pi 5 will eventually run the core;
the Zero will own head devices as specified in CONTRACT.md v1.1. The benchmark
is parked, and no renderer decision for the physical Zero is implied.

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
- The Next.js server proxies `/api/*` to the loopback core. Browser secrets are
  prohibited. Environment variables are the only place for credentials.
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
  a secure context, so live browser voice is a later HTTPS integration.

## Hardware boundary

Typed drivers cover screen/touch (including rotation metadata), camera, reSpeaker
microphone/direction-of-arrival/hardware mute, mono speaker/amp, pan and tilt servos
and their bus adapter, NFC reader, RGBW LEDs/level shifter, and USB hub connectivity.
Passive wiring and power are modeled as status, not invented controllable hardware.
The core consumes interfaces, never GPIO or browser APIs directly. Simulator events
use the same paths real adapters will use. Real driver implementations come later.

Pan is centrally capped at ±90°. Tilt is a conservative simulator-only ±20° range,
not a physical calibration. LED brightness is capped at 20% pending power testing.
Screen rotation is modeled as 180° for hardware, with upright control-app preview.
There is no software backlight control. NFC insertion must not automatically move
the physical head to receive a cartridge. Fake camera images must be clearly labeled.

## Milestones

1. **Now:** simulator/core state machine, cancellation and safe bounds; live phone
   dashboard; animated face driven by state; editable cartridges/settings; simulated
   camera/head/mic/speaker; key-free AI provider pipeline; tests and run instructions.
2. **Voice provider integration:** swappable STT, language-model and TTS adapters;
   selected real provider via server environment variables, timeouts and cancellation;
   HTTPS mic capture, explicit consent, audible playback, provider-error recovery.
3. **Head connection:** authenticated protocol, heartbeat/reconnect and safe failure;
   real device drivers, calibrated tilt limits, rotated screen/touch, on-device tests.
4. **Camera/home purpose:** implement only the selected scope, with explicit privacy
   controls; defer recognition, recordings and home credentials until requested.
5. **Deployment:** Pi services, secure phone access, updates and recovery. Revisit
   Zero renderer performance when the product state protocol is stable.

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
Pi hardware have not been tested here. The first next implementation step is the
selected OpenAI voice adapter and secure phone microphone path.
