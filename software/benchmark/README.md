# Pi 5 constrained face test

Run on **current Raspberry Pi OS Desktop, with cgroup v2**, from a terminal on
its graphical desktop, as your normal user. The 7-inch display should be set to
1024×600, 60 Hz, scale 100%, and be the display where Chromium opens. Rotate the
output 180° in desktop display settings if the screen is mounted as in CONTRACT.md.
Close other Chromium windows, disable screen blanking for the test, and keep the
face foreground. Use the normal Chromium sandbox and GPU acceleration.

From the repository root:

```sh
sudo apt update
sudo apt install -y chromium python3
python3 software/benchmark/pi-face-test.py --memory-mib 512
```

The test takes about 4 minutes 15 seconds, plus browser startup. It automatically
runs neutral, sun, moon, and note for 60 seconds each after a 15-second warmup.
Don't tap during the test. Pointer movement is fine. Ctrl+C stops only this test's
service; it never kills your other browser sessions. The profile is temporary.
The installed face page is unchanged; the test serves an instrumented copy locally.

Then run a tighter budget to reserve space for the OS and future head services:

```sh
python3 software/benchmark/pi-face-test.py --memory-mib 384
```

If a run fails or stutters, collect an unconstrained-CPU comparison with the same
memory budget (400% on a four-core Pi 5), to separate CPU pressure from memory pressure:

```sh
python3 software/benchmark/pi-face-test.py --memory-mib 512 --cpu-percent 400
```

Defaults: 512 MiB `memory.max`, zero `memory.swap.max`, CPU quota of
25% × online CPU count. On the four-core Pi 5 this is **100% in systemd terms**:
one core's total compute budget, distributed across all cores. A 10 ms quota
period reduces long throttling gaps. This does not emulate an A53, its caches,
memory bandwidth, or the Zero GPU. Thermal throttling also affects results.

The parent monitor and HTTP server run outside the cap so they can report a dead
browser. The capped group contains Chromium, its child processes, and a small
Python supervisor. The test verifies the actual kernel limits before proceeding.
No swap is available to that group. It does not globally turn off system swap.

## Send back

Each run prints its result and saves a unique directory under `out/pi-face-test/`.
Send **summary.json and chromium.log from every run**, and say whether you saw
stutter, blank frames, a crash page, or the wrong display size. Also run and send:

```sh
cat /etc/os-release
uname -m
vcgencmd get_throttled
vcgencmd measure_temp
```

The summary includes:

- `status`, `chromium_survived`, and Chromium exit code when observed.
- Actual memory, swap, and CPU limits; `memory.events` (especially `oom_kill`).
- Peak total cgroup memory, not just the main browser process's RSS.
- For each mood: sustained FPS, p95 and worst frame interval, intervals over 50 ms,
  frame count, and measured duration.
- Screen/viewport size and whether the page became hidden (invalidates the run).
- CPU throttling counters and systemd service result.

If the kernel lacks a peak counter, the sampled peak is a **lower bound**, not an
exact peak. Kernel/systemd peaks include browser startup. Frame timings measure
animation callback cadence; they do **not** prove each frame reached the panel.
Visually inspecting the actual display is part of the test. An OOM can kill only
a renderer while the browser parent survives: missing telemetry will time out,
and OOM counters/logs help distinguish this from a launch/display failure.

## Decision gate for tonight (proposed, not a renderer commitment)

For a 60 Hz screen, look for every mood near 60 FPS (at least 55), p95 under 25 ms,
very few >50 ms intervals, no visible stutter, and zero OOM kills. Sustained <30 FPS
or repeated long pauses is a clear failure for the current experience. Intermediate
results need the baseline comparison and logs; do not declare them a pass.

- OOM at 512 MiB: this Chromium configuration is not viable at that budget. Begin
  the native prototype; don't wait for the Zero.
- Survives 512 but fails 384: memory margin is poor. Start the fallback prototype
  while retaining Chromium as the visual reference.
- Survives both smoothly: keep Chromium a candidate; still measure on the Zero.
  Its entire 512 MB must also hold the OS, desktop/compositor, drivers, and services.
- Low FPS without OOM: compare the 400% CPU run. Inspect thermal status and GPU
  configuration before blaming RAM. The quarter-CPU setting isn't a calibrated
  Zero performance model.

## Native fallback sketch — candidate only

A small **C + SDL2** renderer is the first prototype to evaluate; it is not an
approved architecture change. Keep it under `software/face-native/` in a later
implementation task and preserve `face.html` as the appearance reference.

1. A fullscreen 1024×600 SDL renderer with vsync; use the desktop backend first,
   then test SDL KMS/DRM on the Pi to measure the benefit of removing a compositor.
2. Port the existing four moods, blink, pointer/touch gaze, idle look, surprise,
   and hop. Use elapsed-time animation instead of frame-dependent damping.
3. Pre-render antialiased eye/glow textures at startup and reuse them, including
   arc and blink shapes. Tint the music textures over time. Avoid full-screen
   CPU blur every frame. Validate the warm glow and arc shape visually against
   the HTML rather than replacing the visual design.
4. Keep GPU texture allocations bounded; track process memory plus cgroup peak.
   Log frame/render duration and long frames using SDL performance counters.
5. Run the same four 60-second mood phases under the same cgroup budgets. A
   provisional target is <64 MiB process-tree memory and steady 60 FPS on Pi 5;
   final acceptance remains actual Zero hardware at 1024×600.

This prototype has no audio, network protocol, GPIO, or new hardware assumptions.
A renderer choice goes through Jason before implementation/commitment.

## Validation status

Cloud validation covers metric calculations and instrumented-page execution in
Chromium. The cloud container does not run systemd as PID 1, so the real systemd
resource-limited launch **must be verified on the Pi**. No Pi performance numbers
have been measured or inferred from cloud results.
