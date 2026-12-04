# Boot to the robot face on `robot`

Run the installer in a Pi desktop terminal as **scoutbot**, without putting `sudo`
in front of the script. It asks for sudo when installing packages/system services.
The app and Chromium run as your normal user. This is still the simulator: the
pairing/login gate in `../PLAN.md` remains mandatory before real capture.

## Install once, or rerun after updating

Close the manually launched kiosk with **Alt+F4**, then stop the manual `npm start`
with **Ctrl+C** in its terminal. The installer refuses occupied ports instead of
killing other processes. Keep your existing `data/` folder; it holds your settings.

```sh
cd ~/wooden-robot
git fetch origin
git switch codex/pi-boot-service
git pull --ff-only
cd software/robot
bash scripts/install-pi-boot.sh
```

If Git reports local changes, keep them; do not reset the checkout to force an
update. This review branch contains the earlier simulator and full-bleed fixes.
After this PR is merged, use the corresponding updated `main` checkout instead.

The single installer:

- Reuses a compatible Node installation (including your NodeSource Node 22,
  version 22.13 or later). If missing/too old, installs the existing checksum-
  verified Node 24 ARM64 build in your account. Pins that Node executable in the
  service, so boot does not depend on interactive shell initialization.
- Installs missing prerequisites, runs `npm ci --include=dev` and the production
  build. This ensures the kiosk gets the current eyes-only `/face` implementation.
- Installs/enables `wooden-robot.service`, running the core/web app at boot as
  `scoutbot`, with the current checkout as working directory and its existing
  `data/` directory. A failure restarts the app; the core remains loopback-only.
- Configures desktop autologin for the invoking user using Raspberry Pi OS's
  `raspi-config`. This deliberately logs that account in without a keyboard.
- Adds desktop startup integration (including labwc when present), preserving
  existing desktop startup content. The graphical session starts the separate
  user service `wooden-robot-kiosk.service` only after display variables exist.
- Waits for the app, then opens `/face` in Chromium with a dedicated profile,
  `--kiosk` and **`--password-store=basic`**. The profile is only for the robot;
  don't use it for personal browsing or saved passwords. Chromium's normal
  sandbox/GPU settings remain enabled.

The installer preserves existing app data and backs up the previous build and
its own generated files during installation. It refuses unrelated service files.
Run it again after pulling updates to rebuild and restart the managed services.
The optional `~/.config/wooden-robot/environment` file supplies server process
environment variables; it is outside the public repository. Leave ports 3000 and
4100 unchanged for this installer/kiosk integration.

## Power-cycle check

Keep display settings at **1024×600, normal orientation, 100% scale** and app
screen rotation at **0°**. Then:

```sh
sudo reboot
```

Expected sequence: desktop logs into scoutbot → app starts → full-screen eyes.
There should be no keyring dialog, bottom labels, rounded inner bezel, or keyboard
step. The phone dashboard remains at `http://robot.local:3000` on the same LAN.
If a hostname fails, use the Pi's LAN address from `hostname -I`.

The face requests a screen wake lock while visible. If the desktop compositor
still blanks the screen, disable Screen Blanking in the Pi desktop preferences;
wake-lock support varies by compositor. No X11-only setting is claimed to control
Wayland blanking. Verify the display remains lit after its usual idle timeout.

Useful controls and diagnostics:

```sh
sudo systemctl status wooden-robot.service --no-pager
systemctl --user status wooden-robot-kiosk.service --no-pager
journalctl -u wooden-robot.service -n 80 --no-pager
journalctl --user -u wooden-robot-kiosk.service -n 80 --no-pager
```

To temporarily close the managed kiosk, use `systemctl --user stop
wooden-robot-kiosk.service` in the desktop terminal. Alt+F4 alone triggers its
restart policy. Restart it with `systemctl --user start wooden-robot-kiosk.service`.
Stopping the kiosk does not stop the app. `sudo systemctl stop
wooden-robot.service` stops the app. No automatic reboot is performed by the installer.

## Run the current app's Zero-budget stress test

Use a terminal inside **Pi Connect screen sharing** (the Pi graphical desktop),
not a plain SSH terminal. Leave the managed app running, end any Focus timer or
conversation, and do not use phone controls while the test runs. Close any old,
manually launched kiosk first. The test only stops/restores the owned kiosk service.

From `~/wooden-robot/software/robot`, run:

```sh
npm run benchmark:zero
```

If this terminal has an old Node version and the installer used the fallback,
first run `source ~/.local/share/wooden-robot/node-env.sh`. Your working NodeSource
Node 22 installation needs no activation step.

The command runs the **current React `/face` app** at 512 MiB and then 384 MiB,
with swap disabled for the browser cgroup and one quarter of the Pi's total CPU
capacity (systemd CPUQuota=100% on a four-core Pi 5). Expect roughly nine minutes.
It measures idle, muted, and repeated simulated conversations in all three modes.
Chromium remains visible on the real screen. The app core/web server and monitor
stay outside the cap; Chromium's process tree plus a Node supervisor are inside.
This tests a possible head-browser budget, not a whole Zero operating system.

Reports go under `out/pi-face-app/`, one timestamped directory per budget. Send:

- Each `summary.json` and `chromium.log`.
- Whether you saw stalls, a blank/crashed page, or any prompt.
- `vcgencmd get_throttled` and `vcgencmd measure_temp` after the runs.

The report includes sustained actual-canvas-paint FPS, frame interval percentiles
and stalls, peak cgroup memory, actual limits, OOM events and survival. Paint timing
is not proof that every frame reached the panel. A smooth Pi 5 is still not a Zero:
CPU architecture, GPU, memory bandwidth, OS/compositor memory and services differ.

Settings/cartridge definitions are not changed. The benchmark restores the active
cartridge/mute/hub state and owned kiosk best effort; its transcript/event history
remains. If interrupted or a browser fails, inspect the saved report and service
status before rerunning. A completed run with OOM events is not a clean pass.

## Verification boundary

Cloud validation covers the app build/tests, eyes-only layout, generated service
configuration, installer syntax, and benchmark instrumentation. This cloud host
cannot reach `robot.local` and does not run systemd as PID 1. Real boot/autologin,
ARM64 installation and resource-limited Pi execution must be checked on `robot`.

## Native head renderer candidate

For the Zero, see [SDL2 head face](../native-face/README.md). It reads this
Pi 5 app’s state stream without running Node or a web server on the head.
The guide includes the local renderer setting, console-only service template,
and the 384 MiB / 25% CPU comparison harness. Physical validation is pending.
