# Run the robot app on the Pi 5 tonight

For the one-command boot installer and current React-face stress test, use
[Boot setup](BOOT.md). The steps below describe the earlier manual launch.

This uses the Pi described in **CONTRACT.md v1.2**: Raspberry Pi OS 64-bit
Desktop, hostname `robot`, and the framed 7-inch screen. The Pi runs both the
brain and the simulated head until the Zero arrives. Camera, microphone, servos,
LEDs, NFC, speaker output, recognition, OpenAI, and Home Assistant remain simulated.
No API key or other hardware is required.

The contract corrected the screen orientation: the assembled picture is upright
with **no software rotation**. Use **1024×600, normal orientation, 100% scale** in
the desktop's display settings. Keep the app's display rotation at 0°. If the
screen was configured to rotate 180° using older instructions, restore normal
orientation. Backlight remains the screen's physical switch.

## 1. Open the Pi desktop

Use the screen/keyboard on the Pi or Raspberry Pi Connect's **screen sharing**,
then open a terminal inside that desktop session. A bare SSH shell is sufficient
for installing/building the app, but is not the kiosk launch environment. Do not
set an invented `DISPLAY` value to make an SSH-launched Chromium work.

Check the machine:

```sh
hostname
uname -m
```

Expect hostname `robot` and architecture `aarch64`. If the architecture is not
`aarch64`, stop: these Node installation commands target Raspberry Pi OS 64-bit.

## 2. Install prerequisites and get this version

```sh
sudo apt update
sudo apt install -y git curl ca-certificates xz-utils chromium
```

**Before the Pi setup fix is merged**, use its review branch below. This branch
contains the app and the corrected display setup. Do not run an older checkout
just because it already has `software/robot`.

For a fresh checkout:

```sh
cd ~
git clone --branch codex/pi-display-setup https://github.com/knowandlove/wooden-robot.git
cd ~/wooden-robot
```

If you already have the repository, use this instead:

```sh
cd ~/wooden-robot
git status --short
git fetch origin
git switch codex/pi-display-setup
git pull --ff-only
```

Keep any existing local work. If Git reports a conflict or refuses the switch,
do not reset or discard files to force it. After this fix is merged, a fresh
clone of `main` contains the same setup; existing clones can switch to `main`
and run `git pull --ff-only`.

## 3. Install a suitable Node.js without replacing system packages

The app requires Node **22.13 or later**. The OS's `nodejs` package may be older;
installing `npm` alone does not fix that. This helper installs a pinned Node 24
LTS ARM64 distribution in your own account, downloads from `nodejs.org` over
HTTPS, and checks its SHA-256 before using it. It does not replace the system's
Node or require `sudo`.

```sh
cd ~/wooden-robot/software/robot
bash scripts/install-node-pi.sh
source ~/.local/share/wooden-robot/node-env.sh
node --version
npm --version
```

The pinned version is `v24.23.0`. In each new terminal that will run the app,
source `~/.local/share/wooden-robot/node-env.sh` again. Do not disable TLS or
checksum checks if installation fails; keep the error for diagnosis.

If a trusted, supported Node installation already meets the project's version
requirement, it can be used instead of the helper. These instructions use the
helper consistently so they work on an otherwise fresh Pi.

## 4. Install, build, and start the app

In the same terminal:

```sh
cd ~/wooden-robot/software/robot
npm ci
npm test
npm run build
npm start
```

Leave this terminal open. The last command keeps the core running on
`127.0.0.1:4100` and the phone/web app on port `3000`. Wait for the web app's
ready message. The first build can take a few minutes on the Pi; do not run
another build at the same time. Use `npm ci` without `--omit=dev`: this project
also uses its TypeScript tooling to run the persistent core.

To stop both services, press **Ctrl+C** in this terminal. To start them again
without reinstalling or rebuilding:

```sh
cd ~/wooden-robot/software/robot
source ~/.local/share/wooden-robot/node-env.sh
npm start
```

After pulling source changes, run `npm ci` and `npm run build` again before
`npm start`. This first setup is a foreground run, not a boot service.

## 5. Put the face on the attached screen

Open a **second terminal in the Pi desktop session**, not a plain SSH session.
Check the web app, then launch a dedicated kiosk browser:

```sh
curl --fail --silent --show-error http://127.0.0.1:3000/api/state
chromium --user-data-dir="$HOME/.local/share/wooden-robot/kiosk-profile" --no-first-run --no-default-browser-check --password-store=basic --kiosk http://127.0.0.1:3000/face
```

The separate profile prevents Chromium from handing this URL to an existing
normal browsing session. Keep Chromium's normal sandbox and GPU settings.
The face should fill the **1024×600** screen and appear upright. If more than one
monitor is connected, use desktop display settings to make the 7-inch screen the
primary display, then close and reopen this kiosk. Avoid browser page zoom or
overscan that crops the face.

**Alt+F4** closes the kiosk window. Close the existing robot kiosk before running
the same kiosk command again. The core can keep running while you close or
reopen the face; cartridge settings remain in the app's ignored `data/` folder.

## 6. Open the controls on your iPhone

Join the **same Wi-Fi/LAN** as the Pi. In iPhone Safari open:

```text
http://robot.local:3000
```

If `robot.local` does not resolve, run this on the Pi:

```sh
hostname -I
```

Use the Pi's address on your home Wi-Fi/LAN in place of the hostname, for example
`http://192.168.1.42:3000` only if `hostname -I` actually reports that address.
If several addresses appear, choose the one on the phone's network. Guest Wi-Fi
or client isolation can prevent devices from reaching each other. Allow TCP
port 3000 through a local firewall if one is enabled; leave core port 4100 local.

In Safari, choose **Share → Add to Home Screen**. The simulator works over LAN
HTTP. There is no login in this slice, so keep it on a trusted local network and
do not forward the port to the Internet. Real phone microphone capture is not
implemented and will require trusted HTTPS plus pairing/authentication first.

Try this from the phone while watching the Pi screen:

1. Insert Companion, type “hello,” and send. The face should change from listening
   to thinking to speaking, then idle. The voice is a timed simulation, not sound.
2. Send again, then mute during thinking. The screen must become muted and stay
   that way until you unmute; the cancelled reply must not resume later.
3. Insert Focus or Music. The face's mood changes. Start a Focus timer or play the
   clearly labeled Music demo.
4. Move the simulated head from **Head & camera**. The on-screen preview should
   react. No physical servo command is sent.
5. Add a cartridge, restart the app, and check that the cartridge remains.

The camera view and familiar-person controls use generated imagery and synthetic
identities. They do not activate a real camera or enroll faces. Real capture and
recognition stay blocked behind the security milestone in [PLAN.md](../PLAN.md).

## 7. What to report and what the benchmark means

Send the first failing command and its error if a step fails. If it runs, report:

- Whether the face fills the screen, is upright, and reacts to the phone controls.
- Whether every state looks smooth, especially speaking and Music.
- Whether mute cancels an in-flight reply, and a saved cartridge survives restart.
- `node --version`, `uname -m`, and the actual resolution/scale selected.

The resource-limited benchmark is active again as separate work in
[PR #1](https://github.com/knowandlove/wooden-robot/pull/1). Its original harness
measures the standalone reference HTML face, not this new state-driven app.
For that **reference-face baseline**, close the kiosk (Alt+F4) and use a separate
checkout, so the running app checkout stays on the product branch:

```sh
cd ~
git clone --single-branch --branch codex/pi-face-cgroup-benchmark https://github.com/knowandlove/wooden-robot.git wooden-robot-benchmark
cd ~/wooden-robot-benchmark
python3 software/benchmark/pi-face-test.py --memory-mib 512
python3 software/benchmark/pi-face-test.py --memory-mib 384
```

Run those from a Pi desktop terminal, keep the benchmark visible, and leave the
screen at normal orientation. The benchmark branch's README has an obsolete
180° note; CONTRACT v1.2 and this guide supersede it. Each run takes about five
minutes. Send `summary.json` and `chromium.log` from each timestamped folder under
`~/wooden-robot-benchmark/out/pi-face-test/`, plus `vcgencmd get_throttled` and
`vcgencmd measure_temp`. If that separate checkout already exists, reuse it;
do not overwrite it. Resume the app kiosk with the command in step 5 afterward.

This measures the original HTML face, **not the new React `/face` app**. We still
need a separate resource measurement for that new runtime. A smooth Pi 5 result
does not prove that the Zero 2 W can run either renderer in 512 MB.

These commands have been prepared and the app validated in the cloud; this
physical Pi, its desktop compositor, and iPhone Safari still need your desk test.
