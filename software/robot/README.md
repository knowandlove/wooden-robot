# Wooden Robot · local hub app

A local robot core and a phone-friendly Next.js control app. The default run is a
simulator: no Pi, microphone, camera, API key, Supabase account, or cloud service
is needed. The Windows hub can optionally enable real GPT-Live voice on its face
page. Its other hardware controls remain simulated.

For the Windows 11 Yoga hub and its directly connected face display, follow
[Windows hub setup](WINDOWS.md). It includes manual testing and per-user login startup.

The separate [Robot Memory page](MEMORY.md) manages shared household facts through
an exact preview and confirmation. It requires the paired hub and Node **24.18.0+**;
the SQLite database stays outside the repository at
`%LOCALAPPDATA%\WoodenRobot\memory\memory.sqlite3`. Its phone sign-in uses the
approved private Tailscale connection. Voice memory and mem0 imports are not connected
in this increment; read the setup guide before enabling remote access.

[Talk through your phone](PHONE-VOICE.md) at `/talk` uses this device's microphone
and speaker through the same private owner sign-in. Start and End are explicit;
switching away ends the conversation. It shares the hub's existing voice limits.

For Pi automatic startup and the current app stress test, follow [Boot setup](BOOT.md).

For the freshly imaged Pi `robot` and its 7-inch display, follow
[Pi setup](PI-SETUP.md): Node installation, full-screen kiosk, and iPhone controls.

## Run on your laptop or Pi 5

Install Node.js 22.13+ (Node 24 LTS recommended). From the repository root:

```sh
cd software/robot
npm ci
npm run dev
```

Open `http://localhost:3000`. The launcher starts the Node core on loopback port
4100 and the web app on port 3000. Ctrl+C stops both. If another app occupies
those ports, use `PORT=3001 CORE_PORT=4101 npm run dev`.

For phone access, use `npm run build` then `npm start` (stop the dev server first).
This avoids development-server origin restrictions. Alternatively, set
`DEV_ALLOWED_ORIGINS=YOUR-LAPTOP-LAN-IP npm run dev`.
On your iPhone, join the same Wi-Fi and open `http://YOUR-LAPTOP-LAN-IP:3000`
in Safari. Use Share → Add to Home Screen. Allow the web port through your local
firewall if needed. The core port should remain loopback-only.

The default simulator is for a **trusted local network** and has no account/login
system. Do not expose it directly to the public Internet. The Windows launcher
binds both services to loopback and pairs its local browser before allowing API
access, event streams, or real microphone capture. This is local pairing, not a
phone/LAN login system. Real camera capture and face enrollment remain disabled.

The app has a web manifest and home-screen icon. A disconnected page cannot control
the robot and shows connection status. This slice deliberately does not cache live
robot state in a service worker. Typed text still simulates microphone input.
Real browser microphone capture is supported only by the paired Windows face on
localhost; phone voice would require HTTPS and its own authenticated deployment.

## Optional Windows voice

Follow [Windows voice setup](WINDOWS.md#enable-gpt-live-voice) to add the API key to
`C:\Users\jason\AppData\Local\WoodenRobot\voice.env` on the Yoga. The server reads
that private file and creates `gpt-live-1.1` sessions through
`POST /v1/live/sessions`; the face exchanges audio directly over WebRTC. The key
never goes to the browser, a URL, or Git.

Tap the face to start talking to an AI voice and grant the browser microphone
permission. Tap again to end. A steady **MIC LIVE** indicator stays visible whenever
the face owns microphone capture, including while connecting or speaking. Listening
and speaking eyes respond to measured audio; silence does not invent a thinking state.
See [voice state and visual checks](VOICE-STATE.md) for what each indicator means.
No microphone or paid session is opened at startup or between conversations.
Thirty seconds without measured microphone or speaker activity ends the session;
transcript gaps alone do not count as silence. Muting, losing the hub connection,
hiding the page, or closing it also ends the conversation. There is no automatic
voice reconnect.

The default daily allowance is **20 session minutes**, with **up to 5 minutes reserved
per conversation** and at least **15 seconds charged per started session**. The
server begins closing before the reservation expires and accounts for confirmed
usage. Set `ROBOT_VOICE_DAILY_MINUTES` in the private file to change the allowance
(`0` disables new sessions). The file is reread without restarting the hub.
The allowance is a local minutes guard, not an absolute dollar cap. If a provider
creation or close cannot be confirmed, the app retains its reservation and blocks
new sessions until the provider session and usage are reconciled. Do not delete
the usage ledger to bypass that protection.

No microphone recordings or conversation transcripts are persisted by this app.
Voice audio is sent to OpenAI, with session storage disabled in the request.
See the official [GPT-Live WebRTC guide](https://developers.openai.com/api/docs/guides/voice-webrtc)
and [GPT-Live pricing](https://developers.openai.com/api/docs/models/gpt-live-1.1).
The browser lifecycle tests use fake media and a fake provider; physical microphone,
speaker routing, model access, and a real provider conversation still need a
manual check on the Yoga.

## Try this first

1. Insert Companion and send a simulated utterance. Watch listening → thinking →
   speaking → idle. Open `/face` on a second tab to see the standalone face respond.
2. Send another utterance and mute during thinking. It must not speak afterward.
3. Insert Focus and start its timer; insert Music and start demo playback.
4. Add a cartridge with a unique tag, name, mode, and instructions; insert it.
   Restart the app and check that it is still present.
5. Move the simulated head. Pan is bounded to ±90°; tilt ±20° is simulator-only,
   not physical servo calibration. LED brightness is capped at 20%.
6. Enable the simulated camera and inject a synthetic recognition event. No real
   image, face embedding, microphone audio, or enrollment data is collected.
7. Try a simulated home action. It makes no request to Home Assistant.

## Project layout

- `core/`: long-lived authoritative state machine, fake hardware/provider adapters,
  HTTP commands, SSE snapshots, atomic local configuration persistence, and the
  GPT-Live server lifecycle and usage ledger.
- `shared/types.ts`: snapshot/command types and safety constants shared with UI.
- `app/`: Next.js control app, standalone face route and server-side API proxy.
- `components/Face.tsx`: continuous canvas rendering driven by robot state.
- `data/`: ignored local cartridge/settings data. Do not commit private data.

Core state lives outside Next.js, so UI reloads do not reset simulator state.
Real voice ends when its face page reloads; starting again requires another tap.
Clients reconnect to a full snapshot rather than replaying old commands. Settings
and cartridge definitions persist; transient conversations and camera identities
do not. A corrupt configuration causes a clear startup failure; preserve it and
repair or restore from your backup instead of blindly deleting it.

The whole app currently runs on one machine. The Yoga is now the hub; future
Pi aux bots will use network adapters behind the same device interfaces.
Physical servo, LED, camera, NFC, and aux-bot drivers are not yet present.
The existing standalone HTML face and benchmark remain separate reference work.

## Environment and credentials

Optional non-secret environment variables:

| Variable         | Purpose                            | Default                |
| ---------------- | ---------------------------------- | ---------------------- |
| `PORT`           | Phone app port                     | `3000`                 |
| `HOST`           | Phone app bind address             | `0.0.0.0`              |
| `CORE_PORT`      | Loopback core port                 | `4100`                 |
| `ROBOT_DATA_DIR` | Local settings/cartridge directory | `data` in this project |

No secrets are needed or read in the default simulator mode. The Windows launcher
provides `ROBOT_VOICE_ENV_FILE` for the private voice file and a local pairing
credential in the child processes' environment. Keep secrets in that local file
or server environment variables, never source, cartridge JSON, UI forms, browser
storage, `NEXT_PUBLIC_*`, or committed `.env` files. Home Assistant remains simulated.

The [bounded reasoning worker](REASONING.md) is disabled until explicitly enabled
with the existing voice key in the shared OpenAI project. It adds a separate
adjustable $0.25/day allowance,
keeps the voice minutes cap, and does not add tools or saved memory. Its tests use
mock providers; enabling it does not imply that real conversation quality has
already been verified.

## Checks and production-style local run

```sh
npm test
npm run typecheck
npm run build
npm start
```

`npm start` still runs the core as a persistent process, beside the built Next app.
The core is not suitable for Vercel serverless functions. Tests use temporary data
and do not need real hardware or credentials.

See [the product plan](../PLAN.md) for real voice, face-enrollment privacy decisions,
Home Assistant integration, secure deployment, and hardware milestones. Simulator
frame rate is not evidence of performance on the Pi Zero.

Browser acceptance tests (starts an isolated production app with temporary data on
ports 3100 and 4200, then tests a full restart):

```sh
npx playwright install chromium
npm run build
npm run test:browser
npm run test:voice-browser
npm run test:voice-playback-browser
npm run test:local-access
```

The voice browser suite runs only Next.js on port 3110, mocks all API/media/WebRTC
traffic, and never starts a core or reads the voice key file. Core voice tests use
fake clocks and providers to check deadlines, billing reservations, and recovery.
The playback suite uses the real face hook and real browser WebRTC/Web Audio with
generated tones and intercepted APIs on port 3111. It opens no microphone and
makes no provider calls; browser sound is muted during the test.
The local-access suite starts isolated production servers with no API key and
checks pairing, origin enforcement, revoked streams and cookie expiry/restart.

If Chromium is already installed, set `CHROMIUM_PATH` to its executable instead
of downloading another browser. The test creates and removes temporary data, exercises controls,
and saves screenshots in the operating system's temporary directory by default.
Set `TEST_BASE_URL` only to exercise
an already-running disposable simulator; that mode changes its transient state.
