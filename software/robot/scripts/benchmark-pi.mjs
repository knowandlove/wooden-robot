#!/usr/bin/env node
// Visible /face stress test. Chromium stays sandboxed; only its cgroup is limited.
import { spawn, spawnSync } from "node:child_process";
import {
  readFile,
  writeFile,
  mkdir,
  mkdtemp,
  rm,
  open,
} from "node:fs/promises";
import { existsSync } from "node:fs";
import { cpus, homedir, tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { pathToFileURL } from "node:url";

const self = fileURLToPath(import.meta.url);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const text = async (path) => {
  try {
    return (await readFile(path, "utf8")).trim();
  } catch {
    return null;
  }
};
function run(command, args, required = true) {
  const result = spawnSync(command, args, { encoding: "utf8" });
  if (required && result.status !== 0)
    throw new Error(
      `${command} failed: ${result.stderr || result.error?.message || result.stdout}`,
    );
  return result;
}
export function stats(intervals, wallSeconds) {
  const sorted = [...intervals].sort((a, b) => a - b);
  return {
    paints: sorted.length,
    wall_seconds: wallSeconds,
    sustained_paint_fps: wallSeconds
      ? +(sorted.length / wallSeconds).toFixed(2)
      : null,
    interval_fps: sorted.length
      ? +((1000 * sorted.length) / sorted.reduce((a, b) => a + b, 0)).toFixed(2)
      : null,
    p95_interval_ms: sorted.length
      ? +sorted[Math.ceil(sorted.length * 0.95) - 1].toFixed(2)
      : null,
    worst_interval_ms: sorted.length ? +sorted.at(-1).toFixed(2) : null,
    intervals_over_50ms: sorted.filter((n) => n > 50).length,
  };
}

// Observe the real Face.tsx canvas paint entry, not an independent RAF loop.
// Full-phase wall time is also recorded so missing callbacks cannot improve FPS.
export function instrumentFace() {
  const original = CanvasRenderingContext2D.prototype.clearRect;
  let previous = null;
  const b = (window.__robotBench = {
    phase: "warmup",
    samples: [],
    hidden: false,
    dropped: 0,
    flush() {
      const result = {
        samples: this.samples,
        hidden: this.hidden,
        dropped: this.dropped,
      };
      this.samples = [];
      return result;
    },
  });
  document.addEventListener("visibilitychange", () => {
    b.hidden ||= document.hidden;
  });
  CanvasRenderingContext2D.prototype.clearRect = function (...args) {
    if (this.canvas.dataset.presentation === "physical") {
      const now = performance.now();
      const state = this.canvas.dataset.state;
      const label = this.canvas.getAttribute("aria-label") || "";
      const mood = label.match(/, (\w+) mode/)?.[1] || "unknown";
      b.hidden ||= document.hidden;
      if (previous !== null) {
        if (b.samples.length < 10000)
          b.samples.push({ phase: b.phase, state, mood, dt: now - previous });
        else b.dropped++;
      }
      previous = now;
    }
    return original.apply(this, args);
  };
}

function options(argv) {
  const args = {
    memory: 512,
    cpu: 25 * cpus().length,
    seconds: 60,
    steady: 30,
    warmup: 15,
    url: "http://127.0.0.1:3000",
    output: "out/pi-face-app",
  };
  for (let i = 0; i < argv.length; i++) {
    const key = argv[i];
    if (key === "--help") return null;
    const names = {
      "--memory-mib": "memory",
      "--cpu-percent": "cpu",
      "--seconds-per-mode": "seconds",
      "--steady-seconds": "steady",
      "--warmup": "warmup",
      "--url": "url",
      "--output": "output",
    };
    if (!names[key] || !argv[i + 1])
      throw new Error(`Unknown or incomplete option: ${key}`);
    const name = names[key],
      value = argv[++i];
    args[name] = ["url", "output"].includes(name) ? value : Number(value);
  }
  for (const key of ["memory", "cpu", "seconds", "steady", "warmup"])
    if (!Number.isFinite(args[key]) || args[key] < (key === "warmup" ? 0 : 1))
      throw new Error(`${key} must be a positive number`);
  const u = new URL(args.url);
  if (
    u.protocol !== "http:" ||
    !["127.0.0.1", "localhost", "[::1]"].includes(u.hostname) ||
    u.username ||
    u.password ||
    u.pathname !== "/" ||
    u.search ||
    u.hash
  )
    throw new Error(
      "--url must be a local HTTP origin, e.g. http://127.0.0.1:3000",
    );
  args.url = u.origin;
  return args;
}

async function worker(argv) {
  const [browser, profile, exitFile] = argv;
  const child = spawn(
    browser,
    [
      "--user-data-dir=" + profile,
      "--remote-debugging-port=0",
      "--remote-debugging-address=127.0.0.1",
      "--password-store=basic",
      "--no-first-run",
      "--no-default-browser-check",
      "--kiosk",
      "--window-size=1024,600",
      "about:blank",
    ],
    { stdio: "inherit" },
  );
  child.on("error", async (e) => {
    await writeFile(exitFile, JSON.stringify({ error: e.message }));
  });
  child.on("exit", async (code, signal) => {
    await writeFile(exitFile, JSON.stringify({ code, signal }));
  });
  // Keep the cgroup alive if only Chromium dies, retaining kernel OOM/peak counters.
  setInterval(() => {}, 1000);
}

/** Cleanup steps are independent: a journal/disk error must not retain the lock or kiosk. */
export async function runCleanup(steps) {
  const errors = [];
  for (const [name, action] of steps) {
    try {
      await action();
    } catch (error) {
      errors.push(`${name}: ${error.message}`);
    }
  }
  return errors;
}

export async function main(argv = process.argv.slice(2)) {
  if (argv[0] === "--worker") return worker(argv.slice(1));
  const args = options(argv);
  if (!args) {
    console.log(
      "Run from the Pi desktop with the production app already running.\nnode scripts/benchmark-pi.mjs [--memory-mib 512|384] [--cpu-percent 100] [--seconds-per-mode 60] [--steady-seconds 30] [--warmup 15] [--url http://127.0.0.1:3000] [--output out/pi-face-app]\nRequires systemd user manager, cgroup v2, Chromium, and npm ci. Limits browser+supervisor only; core/web remain outside. Keep screen at 1024x600/100%, do not touch controls or hide the face.",
    );
    return 0;
  }
  if (!process.env.DISPLAY && !process.env.WAYLAND_DISPLAY)
    throw new Error(
      "Run from a terminal in the Pi graphical desktop (Connect screen sharing is fine), not bare SSH.",
    );
  if (!existsSync("/sys/fs/cgroup/cgroup.controllers"))
    throw new Error("cgroup v2 is required.");
  run("systemctl", ["--user", "show", "--property=Version"]);
  const browserPath = ["/usr/bin/chromium", "/usr/bin/chromium-browser"].find(
    existsSync,
  );
  if (!browserPath) throw new Error("Install Chromium first.");
  const request = async (path, body) => {
    const response = await fetch(args.url + path, {
      method: body ? "POST" : "GET",
      headers: { "Content-Type": "application/json" },
      body: body ? JSON.stringify(body) : undefined,
      signal: AbortSignal.timeout(5000),
    });
    const result = await response.json();
    if (!response.ok)
      throw new Error(result.error || `HTTP ${response.status}`);
    return result;
  };
  const command = (body) => request("/api/command", body);
  const initial = await request("/api/state");
  if (initial.simulator !== true)
    throw new Error("Only the simulator may be benchmarked by this script.");
  if (initial.focusEndsAt || !["idle", "muted"].includes(initial.state))
    throw new Error(
      "End the focus timer/conversation first. The benchmark cannot restore in-flight work.",
    );
  const modes = ["companion", "focus", "music"].map((mode) => ({
    mode,
    cartridge: initial.cartridges.find((c) => c.mode === mode),
  }));
  if (modes.some((m) => !m.cartridge))
    throw new Error(
      "Add at least one Companion, Focus, and Music cartridge first. No configuration is created or changed by this test.",
    );
  const base = join(homedir(), ".local/share/wooden-robot");
  await mkdir(base, { recursive: true });
  const lockPath = join(base, "benchmark.lock");
  let lock;
  try {
    lock = await open(lockPath, "wx");
    await lock.writeFile(String(process.pid));
  } catch (error) {
    if (lock) {
      await lock.close();
      await rm(lockPath, { force: true });
      throw new Error(`Cannot initialize benchmark lock: ${error.message}`);
    }
    throw new Error(
      `Cannot acquire benchmark lock at ${lockPath}: ${error.message}. Ensure no benchmark is running before removing a stale lock.`,
    );
  }
  let profile,
    output,
    browser,
    cgroup,
    stop = false,
    kioskWasActive = false,
    started = false,
    changed = false;
  const unit = `robot-face-bench-${process.pid}-${Date.now()}.service`;
  const samples = [];
  const report = {
    target: args.url + "/face",
    status: "incomplete",
    limits_requested: {
      memory_mib: args.memory,
      swap_bytes: 0,
      cpu_quota_percent: args.cpu,
      cpu_period_ms: 10,
    },
    metric:
      "Actual Face canvas paint-start callback cadence, not panel presentation; phase FPS includes full wall-clock time.",
    memory_scope:
      "Chromium entire process tree + small Node supervisor. Core, Next.js, monitor, compositor/OS and some GPU memory are outside the cap.",
    equivalence: "Pi 5 resource stress only; not Pi Zero CPU/GPU emulation.",
    online_cpus: cpus().length,
    phases: [],
    page_errors: [],
    browser_disconnected: false,
    renderer_crashed: false,
    hidden: false,
    dropped_samples: 0,
    peak_bytes: 0,
    peak_source: "250ms samples (lower bound)",
  };
  const interrupt = () => {
    stop = true;
  };
  process.on("SIGINT", interrupt);
  process.on("SIGTERM", interrupt);
  let sampler,
    sampling = false,
    observing = true;
  const sample = async () => {
    if (!cgroup || sampling) return;
    sampling = true;
    try {
      for (const name of ["memory.current", "memory.peak"]) {
        const value = await text(join(cgroup, name));
        if (value && /^\d+$/.test(value)) {
          report.peak_bytes = Math.max(report.peak_bytes, Number(value));
          if (name === "memory.peak") report.peak_source = "kernel memory.peak";
        }
      }
      for (const name of ["memory.events", "cpu.stat"]) {
        const value = await text(join(cgroup, name));
        if (value !== null) report[name] = value;
      }
    } finally {
      sampling = false;
    }
  };
  function bounded(promise, ms = 5000) {
    let timer;
    return Promise.race([
      promise,
      new Promise((_, reject) => {
        timer = setTimeout(
          () =>
            reject(
              new Error(
                "Browser telemetry timed out (renderer may be stalled or killed).",
              ),
            ),
          ms,
        );
      }),
    ]).finally(() => clearTimeout(timer));
  }
  try {
    output = resolve(
      args.output,
      `${new Date().toISOString().replace(/[:.]/g, "-")}-${process.pid}`,
    );
    await mkdir(output, { recursive: true });
    profile = await mkdtemp(join(tmpdir(), "robot-face-bench-"));
    report.model = await text("/proc/device-tree/model");
    report.chromium = run(browserPath, ["--version"]).stdout.trim();
    const displayVars = [
      "DISPLAY",
      "WAYLAND_DISPLAY",
      "XAUTHORITY",
      "XDG_RUNTIME_DIR",
      "DBUS_SESSION_BUS_ADDRESS",
    ].filter((k) => process.env[k]);
    run("systemctl", ["--user", "import-environment", ...displayVars]);
    const kioskActive =
      run(
        "systemctl",
        ["--user", "is-active", "--quiet", "wooden-robot-kiosk.service"],
        false,
      ).status === 0;
    if (kioskActive) {
      const fragment = run("systemctl", [
        "--user",
        "show",
        "wooden-robot-kiosk.service",
        "-p",
        "FragmentPath",
        "--value",
      ]).stdout.trim();
      const contents = await text(fragment);
      if (!contents?.includes("# Managed by Wooden Robot install-pi-boot v1"))
        throw new Error(
          "Active kiosk unit is not managed by the robot installer; close that browser yourself before benchmarking.",
        );
      kioskWasActive = true;
      run("systemctl", ["--user", "stop", "wooden-robot-kiosk.service"]);
    }
    const exitFile = join(output, "chromium-exit.json");
    run("systemd-run", [
      "--user",
      "--unit=" + unit,
      "--property=MemoryMax=" + Math.round(args.memory * 1024 * 1024),
      "--property=MemorySwapMax=0",
      "--property=CPUQuota=" + args.cpu + "%",
      "--property=CPUQuotaPeriodSec=10ms",
      "--property=MemoryAccounting=yes",
      "--property=CPUAccounting=yes",
      "--property=OOMPolicy=continue",
      process.execPath,
      self,
      "--worker",
      browserPath,
      profile,
      exitFile,
    ]);
    started = true;
    const cg = run("systemctl", [
      "--user",
      "show",
      unit,
      "-p",
      "ControlGroup",
      "--value",
    ]).stdout.trim();
    if (!cg || cg === "/")
      throw new Error("Dedicated browser cgroup was not created.");
    cgroup = join("/sys/fs/cgroup", cg); // join retains /sys/fs/cgroup for absolute cg suffix.
    const limits = {};
    for (const name of ["memory.max", "memory.swap.max", "cpu.max"])
      limits[name] = await text(join(cgroup, name));
    report.effective_limits = limits;
    const [quota, period] = (limits["cpu.max"] || "").split(" ").map(Number);
    if (
      limits["memory.max"] !== String(Math.round(args.memory * 1024 * 1024)) ||
      limits["memory.swap.max"] !== "0" ||
      !Number.isFinite(quota / period) ||
      Math.abs(quota / period - args.cpu / 100) > 0.02
    )
      throw new Error("Kernel resource limits do not match requested values.");
    sampler = setInterval(() => void sample(), 250);
    await sample();
    let debugPort;
    for (let i = 0; i < 150; i++) {
      if (stop) throw new Error("Interrupted");
      if (existsSync(exitFile))
        throw new Error(
          "Chromium exited before its debugging port became ready.",
        );
      const value = await text(join(profile, "DevToolsActivePort"));
      if (value) {
        debugPort = Number(value.split("\n")[0]);
        break;
      }
      await sleep(200);
    }
    if (!debugPort)
      throw new Error("Chromium did not start within 30 seconds.");
    const { chromium } = await import("playwright");
    browser = await chromium.connectOverCDP(`http://127.0.0.1:${debugPort}`, {
      timeout: 10000,
    });
    browser.on("disconnected", () => {
      if (observing) report.browser_disconnected = true;
    });
    const context = browser.contexts()[0];
    await context.addInitScript(instrumentFace);
    const page = context.pages()[0] || (await context.newPage());
    page.on("crash", () => {
      report.renderer_crashed = true;
    });
    page.on("pageerror", (e) => report.page_errors.push(e.message));
    await page.goto(args.url + "/face", {
      waitUntil: "domcontentloaded",
      timeout: 30000,
    });
    await page
      .locator('canvas[data-presentation="physical"]')
      .waitFor({ timeout: 15000 });
    await page.bringToFront();
    await page.waitForFunction(
      () => window.__robotBench.samples.length >= 3,
      null,
      { timeout: 15000 },
    );
    report.display = await page.evaluate(() => ({
      viewport: [innerWidth, innerHeight],
      screen: [screen.width, screen.height],
      dpr: devicePixelRatio,
      reducedMotion: matchMedia("(prefers-reduced-motion: reduce)").matches,
    }));
    if (report.display.reducedMotion)
      throw new Error("Disable reduced motion for an animation benchmark.");
    if (
      report.display.viewport[0] !== 1024 ||
      report.display.viewport[1] !== 600 ||
      report.display.dpr !== 1
    )
      throw new Error(
        "Set the kiosk display to 1024x600 at 100% scale before benchmarking.",
      );
    const flush = async (closePhase = false) => {
      const value = await bounded(
        page.evaluate((close) => {
          const b = window.__robotBench;
          const result = b.flush();
          if (close) b.phase = "transition";
          return result;
        }, closePhase),
      );
      samples.push(...value.samples);
      report.hidden ||= value.hidden;
      report.dropped_samples = Math.max(report.dropped_samples, value.dropped);
      if (existsSync(exitFile))
        throw new Error("Chromium exited during the run.");
      if (report.renderer_crashed || report.browser_disconnected)
        throw new Error("Chromium/renderer disconnected.");
    };
    const phase = async (name, seconds, talk = false) => {
      await bounded(
        page.evaluate((name) => {
          window.__robotBench.phase = name;
        }, name),
      );
      const startedAt = performance.now();
      const result = { name, requested_seconds: seconds, wall_seconds: 0 };
      report.phases.push(result);
      console.log(`Measuring ${name} for ${seconds}s`);
      try {
        while (performance.now() - startedAt < seconds * 1000) {
          if (stop) throw new Error("Interrupted");
          if (talk) {
            const state = await request("/api/state");
            if (state.state === "idle")
              await command({
                type: "utterance",
                text: "Benchmark the robot face. This is a simulated conversation.",
              });
          }
          await sleep(
            Math.min(
              1000,
              Math.max(0, seconds * 1000 - (performance.now() - startedAt)),
            ),
          );
          await flush();
        }
      } finally {
        try {
          await flush(true);
        } finally {
          result.wall_seconds = (performance.now() - startedAt) / 1000;
        }
      }
    };
    changed = true;
    await command({ type: "hub", connected: true });
    await command({ type: "mute", muted: false });
    await command({ type: "insert", id: modes[0].cartridge.id });
    await phase("warmup", args.warmup);
    await phase("idle", args.steady);
    for (const { mode, cartridge } of modes) {
      await command({ type: "insert", id: cartridge.id });
      await phase(mode, args.seconds, true);
    }
    await command({ type: "mute", muted: true });
    await phase("muted", args.steady);
    await flush();
    await sample();
    report.status = "completed";
    report.chromium_survived = true;
  } catch (error) {
    report.error = error.message;
    report.status = stop ? "interrupted" : "failed";
    report.chromium_survived = false;
  } finally {
    observing = false;
    clearInterval(sampler);
    report.cleanup_errors = await runCleanup([
      [
        "capture final metrics",
        async () => {
          await sample();
          if (!started) return;
          const properties = run(
            "systemctl",
            [
              "--user",
              "show",
              unit,
              "-p",
              "Result",
              "-p",
              "MemoryPeak",
              "-p",
              "ExecMainStatus",
            ],
            false,
          ).stdout;
          report.systemd = properties;
          const peak = Number(properties?.match(/^MemoryPeak=(\d+)$/m)?.[1]);
          if (Number.isSafeInteger(peak)) {
            report.peak_bytes = Math.max(report.peak_bytes, peak);
            report.peak_source = "kernel/systemd memory peak";
          }
        },
      ],
      [
        "save browser journal",
        async () => {
          if (!started || !output) return;
          await writeFile(
            join(output, "chromium.log"),
            run(
              "journalctl",
              ["--user", "-u", unit, "--no-pager", "-o", "short-monotonic"],
              false,
            ).stdout || "Journal unavailable.",
          );
        },
      ],
      [
        "read browser exit",
        async () => {
          if (!output) return;
          const exit = await text(join(output, "chromium-exit.json"));
          if (exit) report.browser_exit = JSON.parse(exit);
        },
      ],
      [
        "stop benchmark browser",
        async () => {
          if (started) {
            run("systemctl", ["--user", "stop", unit]);
            run("systemctl", ["--user", "reset-failed", unit], false);
          }
        },
      ],
      [
        "restore robot state",
        async () => {
          if (!changed) return;
          try {
            await command({ type: "mute", muted: true });
            await command(
              initial.activeCartridge
                ? { type: "insert", id: initial.activeCartridge }
                : { type: "eject" },
            );
            await command({
              type: "hub",
              connected: initial.devices.hub.connected,
            });
            await command({ type: "mute", muted: initial.state === "muted" });
            if (initial.musicPlaying)
              await command({ type: "music", playing: true });
            report.restored =
              "Active cartridge, mute, hub and music restored; head/camera/settings untouched. Benchmark transcript/event history remains.";
          } catch (error) {
            report.restore_error = error.message;
            throw error;
          }
        },
      ],
      [
        "remove temporary profile",
        async () => {
          if (profile) await rm(profile, { recursive: true, force: true });
        },
      ],
      [
        "restore owned kiosk",
        async () => {
          if (!kioskWasActive) return;
          const r = run(
            "systemctl",
            ["--user", "start", "wooden-robot-kiosk.service"],
            false,
          );
          report.kiosk_restored = r.status === 0;
          if (r.status !== 0)
            throw new Error(r.stderr || "Kiosk restart failed");
        },
      ],
      [
        "close benchmark lock",
        async () => {
          await lock.close();
        },
      ],
      [
        "remove benchmark lock",
        async () => {
          await rm(lockPath, { force: true });
        },
      ],
    ]);
    process.off("SIGINT", interrupt);
    process.off("SIGTERM", interrupt);
    report.peak_cgroup_memory_mib = +(report.peak_bytes / 1024 / 1024).toFixed(
      2,
    );
    for (const phase of report.phases)
      Object.assign(
        phase,
        stats(
          samples.filter((s) => s.phase === phase.name).map((s) => s.dt),
          phase.wall_seconds,
        ),
      );
    report.by_state_and_mood = {};
    for (const key of new Set(
      samples
        .filter((s) => !["warmup", "transition"].includes(s.phase))
        .map((s) => `${s.state}/${s.mood}`),
    ))
      report.by_state_and_mood[key] = stats(
        samples
          .filter(
            (s) =>
              !["warmup", "transition"].includes(s.phase) &&
              `${s.state}/${s.mood}` === key,
          )
          .map((s) => s.dt),
        null,
      );
    report.missing_states = [
      "idle",
      "listening",
      "thinking",
      "speaking",
      "muted",
    ].filter(
      (state) =>
        !samples.some(
          (s) =>
            s.state === state && !["warmup", "transition"].includes(s.phase),
        ),
    );
    if (
      report.status === "completed" &&
      report.phases.some((p) => p.requested_seconds > 0 && p.paints < 2)
    )
      report.status = "no_paint_data";
    if (!stop && (report.hidden || report.dropped_samples))
      report.status = "invalid";
    if (report.page_errors.length && report.status === "completed")
      report.status = "application_error";
    if (report.restore_error && report.status === "completed")
      report.status = "restore_failed";
    report.oom_kills = Number(
      report["memory.events"]?.match(/^oom_kill (\d+)$/m)?.[1] || 0,
    );
    report.warnings = [];
    if (report.oom_kills > 0) {
      report.warnings.push(
        "Kernel killed one or more processes for exceeding the memory budget; completion is not clean survival.",
      );
      if (report.status === "completed") report.status = "completed_with_oom";
    }
    if (report.cleanup_errors.length && report.status === "completed")
      report.status = "cleanup_failed";
    report.clean_survival =
      report.status === "completed" && report.oom_kills === 0;
    if (output) {
      await writeFile(
        join(output, "summary.json"),
        JSON.stringify(report, null, 2) + "\n",
      );
      await writeFile(join(output, "samples.json"), JSON.stringify(samples));
    }
    console.log(JSON.stringify(report, null, 2));
    if (output) console.log("Send summary.json and chromium.log from:", output);
  }
  return stop ? 130 : report.status === "completed" ? 0 : 1;
}
if (
  process.argv[1] &&
  import.meta.url === pathToFileURL(resolve(process.argv[1])).href
)
  main()
    .then((code) => {
      if (code !== undefined) process.exitCode = code;
    })
    .catch((error) => {
      console.error(error.message);
      process.exitCode = 1;
    });
