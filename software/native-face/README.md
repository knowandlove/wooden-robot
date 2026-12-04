# Native head face (SDL2)

The Zero runs **only this Python/Pygame SDL2 presentation client**, its OS and
future hardware drivers. The Pi 5 continues to run `software/robot` (Next.js and
the core). No Node, npm, web server or Chromium is required on the native head.
The core remains loopback-only on the brain. This client reads the same
`http://robot.local:3000/api/events` snapshot stream that the web face consumes.
It never sends commands or opens GPIO/audio/camera devices.

This is a candidate renderer, not a proven Zero deployment. No physical Pi
installation, KMS boot test, or resource-limit result is claimed by this PR.

## One-command Zero setup

First flash **Raspberry Pi OS Lite (64-bit)** to the Zero's own microSD using
Raspberry Pi Imager. Set hostname `robot-head`, account `scoutbot`, your home Wi-Fi
and country, and SSH public-key access. Do not reuse/reimage the Pi 5 card.
Power the Zero and connect from your own terminal with SSH. No screen is needed
for installation. The installer sets the hostname too, if the image still has its
default name.

With this change merged into main, run this single command **on the Zero**:

```sh
git clone https://github.com/knowandlove/wooden-robot.git ~/wooden-robot && bash ~/wooden-robot/software/native-face/install-zero.sh
```

If the checkout already exists, use:

```sh
cd ~/wooden-robot && git pull --ff-only && bash software/native-face/install-zero.sh
```

If your Lite image lacks Git, install it first with `sudo apt-get install -y git`.
The one-command setup assumes an SSH-connected Lite image with Git and outbound
package access, not an unconfigured SD card. Enter sudo credentials only in your
own terminal. The script never asks for an OpenAI key: **the key belongs only on
the Pi 5**.

The installer refuses a non-Zero-2 board, an active desktop, or an unrelated head
service. It installs distro Pygame/SDL2 and mDNS, preserves matching existing
face configuration, saves previous settings, names the head `robot-head`, and
enables a console service pointed at `http://robot.local:3000`. It does not install
Node, Chromium, the web app or core, change GPIO, or reboot automatically. Run
`sudo reboot` when ready. SSH should then use `scoutbot@robot-head.local`.
Without the HDMI ribbon, a display error/retry is expected: installed does not
mean the face passed acceptance. The service retries every 10 seconds and starts
at subsequent boots. Do not expect a smoothness result until the real Zero drives
the screen. After attaching the ribbon, check the service logs and measure the
whole Zero's memory and display cadence.

This installer uses the current simulator state endpoint. The pairing/HTTPS
milestone will also provision a restricted head credential; deploying that gate
will require updating the head configuration. Do not enable live capture by
bypassing authentication to keep an old head client working.

## Install on the head

Use Raspberry Pi OS Lite with its full KMS graphics stack and the normal account.
Install the distro package, which uses the board's SDL2 libraries (a pip wheel
may lack KMSDRM):

```sh
sudo apt-get install python3-pygame
cd ~/wooden-robot/software/native-face
cp face.json face.local.json
```

Edit `face.local.json`: `brain_url` must name the **Pi 5**, not the Zero. The
head needs a distinct hostname. Keep `renderer: "native"` and
`video_driver: "kmsdrm"` for a console-only head. Keep the physical mode at
1024×600, upright, 100% scale. Screen rotation (0 or 180) comes from the same
brain setting as the web face.

Run from the active local console:

```sh
/usr/bin/python3 face.py --config face.local.json
```

SDL2 KMSDRM needs access to `/dev/dri` and the active console/input devices, and
exclusive DRM master ownership. A desktop compositor must not own that display.
The user needs appropriate `video`, `render`, `input`, and `tty` membership.
Do not work around access errors by disabling the DRM-master check: it is needed
for rendering. See [SDL's DRM-master requirement](https://wiki.libsdl.org/SDL2/SDL_HINT_KMSDRM_REQUIRE_DRM_MASTER).
If SDL reports KMSDRM unavailable, check the distro SDL build and graphics stack.
Do not silently fall back to a browser or claim that the desktop was removed.

`wooden-robot-head.service` is an explicit head-only console service template.
Review its user and absolute paths before installing. On the **Zero only**, once
foreground KMS works:

```sh
sudo install -m 644 wooden-robot-head.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable wooden-robot-head.service
sudo systemctl set-default multi-user.target
sudo reboot
```

The service owns tty1 in place of its getty and opens a PAM login session for
seat access. It starts even before networking is ready and reconnects itself.
Confirm DRM permissions, input access, 1024×600 output, and automatic startup on
the actual OS image. Do not install this console unit or disable the desktop on
the Pi 5 merely to test: the existing brain and its working kiosk stay intact.
For recovery over SSH: `sudo systemctl disable --now wooden-robot-head.service`,
then `sudo systemctl start getty@tty1.service`. A desktop can be restored using
`sudo systemctl set-default graphical.target` if one was installed.

## Select native or browser

`renderer` is a device-local setting in JSON: `native` or `browser`. Restart the
face process after changing it. Browser mode launches Chromium at the same
brain's `/face`; it is a diagnostic fallback requiring Chromium **and a desktop**.
Changing this setting does not install a desktop or alter the boot target. Native
KMS on the Zero is the intended deployment; browser mode is for the Pi 5/test rigs.

The existing Pi 5 kiosk also accepts this selector: copy a reviewed JSON config
to `~/.config/wooden-robot/face.json` and set `video_driver` to `x11` or `wayland`
for the active desktop. Restart `wooden-robot-kiosk.service`. Without that file,
its current Chromium behavior is unchanged. Set `renderer` to `browser` to switch
back. Both renderers use the same remotely hosted state and rotation setting.

## Appearance and behavior

Ported from `software/robot/components/Face.tsx`: 380px eye spacing, gaze smoothing
`1-exp(-5*dt)`, 3-second pointer timeout, 4.4-second blink cycle with a 150ms blink,
Companion/Focus/Music palettes, 28°/s music hue cycle, music bob at `sin(t*5)`,
speaking bounce at `sin(t*8)`, and listening/thinking/speaking/muted shapes.
Touch/pointer gaze and 180° coordinate mapping are supported. Physical pan/tilt
never rotates the drawing, matching the web physical-face mode.

Edges use supersampled masks. The glow approximates Canvas shadow blur; panel
review is required to tune it. Music color and geometry are calculated from a
monotonic clock; the bounded sprite cache does not grow with runtime or hue.
The timing starts at native launch, just as the browser starts a new animation
clock on page load; separate devices are not phase-synchronized.

Networking runs in a daemon thread. Heartbeats keep a 20-second socket timeout
alive; reconnect is every 1.5 seconds. Snapshots replace state, never queue.
A core restart can reset revision numbers. If the stream drops or times out,
stale speaking/listening returns to idle; mute, mood and rotation are retained.
The eyes keep animating offline. Startup without a brain shows idle Companion.
This uses the existing trusted-LAN simulator interface. Authentication/pairing
before real camera/mic capture remains the existing product gate.

## Pi 5 comparison at 384 MiB / 25% CPU

Install `python3-pygame` on the Pi 5 if needed. Use the existing graphical desktop
and keep the core/web app running. Make a `face.local.json` with native mode,
`video_driver: "x11"` (or `wayland` for that session), and the brain URL. Leave
phone controls untouched, end Focus timers/conversations, and close any manual
kiosk. The harness only pauses/restores the installer-owned kiosk service.

From a Pi desktop terminal:

```sh
cd ~/wooden-robot/software/native-face
python3 benchmark.py --config face.local.json --memory-mib 384 --cpu-percent 25
```

Over SSH, use the graphical user manager (which already has the desktop display
environment from boot):

```sh
systemd-run --user --wait --pipe --collect \
  --unit=native-face-benchmark-driver \
  --working-directory=/home/scoutbot/wooden-robot/software/native-face \
  /usr/bin/python3 benchmark.py --config face.local.json \
  --memory-mib 384 --cpu-percent 25
```

No sudo is used by the harness. It verifies kernel limits, disables cgroup swap,
and runs the same 15s warmup, 30s idle, three 60s conversations, and 30s muted
sequence as the browser benchmark. It restores cartridge, mute, hub and music
best effort; test transcript history remains. Reports are under `out/`:
`summary.json` (cgroup peak/limits/OOM and cleanup), `frames.json` (cadence by
state/mood), and `renderer.log`. Inspect all three, not just the FPS average.
A missing frame report or OOM kill is a failure. `Ctrl+C` restores the kiosk;
a hard kill/power loss may require manual recovery. A stale shared benchmark.lock
must only be removed after confirming neither benchmark is running.

This measures the native process including its networking thread. The compositor,
OS and brain server are outside the cap, exactly as they were in the browser
comparison. The desktop test is **not** a desktop-free KMS or total-Zero memory
measurement. After it passes, repeat on the Zero with the console service and
measure the whole system separately. Do not interpret Pi 5 CPUQuota=25% as CPU
architecture emulation. Cadence measures application present calls, not scanout.

For a KMS native run on a configured console, the service can be temporarily
capped with a reviewed systemd override (`MemoryMax=384M`, `MemorySwapMax=0`,
`CPUQuota=25%`, `CPUQuotaPeriodSec=10ms`); that privileged step belongs to the
local installation session. Do not stop the Pi 5 display manager automatically.

## Development checks

```sh
python3 -m unittest discover -s software/native-face -v
```

Tests require Pygame 2 / SDL2, use SDL's dummy video driver, and exercise a real
local SSE server, all states/moods, reconnection and offline fallback. Dummy mode
is only a test backend, never evidence of display performance. Python standard
library networking and Pygame are the only runtime dependencies.
