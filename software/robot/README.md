# Wooden Robot · simulator app

A local robot core and a phone-friendly Next.js control app. No Pi, microphone,
camera, API key, Supabase account, or cloud service is needed for the first slice.
All hardware and AI responses are explicitly simulated.

For the Windows 11 Yoga hub and its directly connected face display, follow
[Windows hub setup](WINDOWS.md). It includes manual testing and per-user login startup.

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

This first slice is for a **trusted local network**. There is no account/login
system yet. Do not expose it directly to the public Internet. Pairing/login and
authenticated APIs/streams are a mandatory gate before any real camera, microphone,
or face enrollment can be enabled; see the product plan. Cross-origin browser
commands are rejected, but this is not a substitute for authentication.

The app has a web manifest and home-screen icon. A disconnected page cannot control
the robot and shows connection status. This slice deliberately does not cache live
robot state in a service worker. Browser microphone capture is not implemented;
HTTPS will be required for it on a phone. Typed text simulates microphone input.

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
  HTTP commands, SSE snapshots, and atomic local configuration persistence.
- `shared/types.ts`: snapshot/command types and safety constants shared with UI.
- `app/`: Next.js control app, standalone face route and server-side API proxy.
- `components/Face.tsx`: continuous canvas rendering driven by robot state.
- `data/`: ignored local cartridge/settings data. Do not commit private data.

Core state lives outside Next.js, so UI reloads do not reset a conversation.
Clients reconnect to a full snapshot rather than replaying old commands. Settings
and cartridge definitions persist; transient conversations and camera identities
do not. A corrupt configuration causes a clear startup failure; preserve it and
repair or restore from your backup instead of blindly deleting it.

The whole app currently runs on one machine. The Yoga is now the hub; future
Pi aux bots will use network adapters behind the same device interfaces.
Physical drivers are not yet present.
The existing standalone HTML face and benchmark remain separate reference work.

## Environment and credentials

Optional non-secret environment variables:

| Variable | Purpose | Default |
|---|---|---|
| `PORT` | Phone app port | `3000` |
| `HOST` | Phone app bind address | `0.0.0.0` |
| `CORE_PORT` | Loopback core port | `4100` |
| `ROBOT_DATA_DIR` | Local settings/cartridge directory | `data` in this project |

No secrets are needed or read in simulator mode. Future OpenAI and Home Assistant
adapters must read secrets only from **server environment variables**, never source,
cartridge JSON, UI forms, browser storage, `NEXT_PUBLIC_*`, or committed `.env` files.
This public repository does not yet contain a live OpenAI/Home Assistant adapter.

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
```

If Chromium is already installed, set `CHROMIUM_PATH` to its executable instead
of downloading another browser. The test creates and removes temporary data, exercises controls,
and saves screenshots in the operating system's temporary directory by default.
Set `TEST_BASE_URL` only to exercise
an already-running disposable simulator; that mode changes its transient state.
