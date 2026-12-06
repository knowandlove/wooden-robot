// Synthetic browser fixtures only. Never starts the real sensor worker.
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { randomBytes } from "node:crypto";
import { createServer } from "node:net";
import { existsSync } from "node:fs";
import path from "node:path";
import { chromium } from "playwright";
const token = randomBytes(32).toString("base64url");
const base = "http://127.0.0.1:3101";
const delay = (milliseconds) =>
  new Promise((resolve) => setTimeout(resolve, milliseconds));
async function bounded(promise, label, milliseconds = 10000) {
  let timer;
  try {
    return await Promise.race([
      promise,
      new Promise((_, reject) => {
        timer = setTimeout(
          () => reject(new Error(`${label} timed out.`)),
          milliseconds,
        );
      }),
    ]);
  } finally {
    clearTimeout(timer);
  }
}
async function portFree() {
  await new Promise((resolve, reject) => {
    const probe = createServer();
    probe.once("error", () =>
      reject(new Error("Synthetic test port3101 is occupied.")),
    );
    probe.listen({ host: "127.0.0.1", port: 3101, exclusive: true }, () =>
      probe.close(resolve),
    );
  });
}
assert.ok(
  existsSync(".next/BUILD_ID"),
  "Build the robot app before this synthetic browser test: npm run build.",
);
await portFree();
const environment = Object.fromEntries(
  [
    "SystemRoot",
    "PATH",
    "TEMP",
    "TMP",
    "USERPROFILE",
    "APPDATA",
    "LOCALAPPDATA",
    "ProgramFiles",
    "ProgramFiles(x86)",
  ]
    .filter((key) => process.env[key])
    .map((key) => [key, process.env[key]]),
);
const server = spawn(
  process.execPath,
  [
    "--import",
    "./scripts/managed-child.mjs",
    "node_modules/next/dist/bin/next",
    "start",
    "--hostname",
    "127.0.0.1",
    "--port",
    "3101",
  ],
  {
    env: {
      ...environment,
      PORT: "3101",
      HOST: "127.0.0.1",
      ROBOT_LOCAL_TOKEN: token,
      ROBOT_YOGA_ALLOW_LOCAL_SCRIPT: "0",
      ROBOT_YOGA_LAB: "1",
      NEXT_TELEMETRY_DISABLED: "1",
      CORE_PORT: "42999",
    },
    stdio: ["ignore", "pipe", "pipe", "ipc"],
    windowsHide: true,
  },
);
let browser;
let releaseDelayedStart = () => {};
let releaseDelayedLightStart = () => {};
let serverClosed = false;
let serverOutput = "";
const serverFinished = new Promise((resolve) =>
  server.once("close", () => {
    serverClosed = true;
    resolve();
  }),
);
const capture = (chunk) => {
  serverOutput = (
    serverOutput + String(chunk).replaceAll(token, "[test-token]")
  ).slice(-12000);
};
server.stdout.on("data", capture);
server.stderr.on("data", capture);
server.on("error", () => capture("Synthetic server process could not start."));
try {
  let ready = false;
  const startupDeadline = Date.now() + 60000;
  while (Date.now() < startupDeadline && !serverClosed) {
    try {
      if (
        (
          await fetch(base + "/api/local-access", {
            signal: AbortSignal.timeout(1000),
          })
        ).ok
      ) {
        ready = true;
        break;
      }
    } catch {}
    await delay(250);
  }
  assert.ok(
    ready,
    `Synthetic server did not become ready. No hardware was enabled.\n${serverOutput}`,
  );
  console.log("Synthetic server ready; testing pairing and fixtures.");
  browser = await chromium.launch({ channel: "chrome", headless: true });
  const page = await browser.newPage({
    viewport: { width: 1024, height: 600 },
  });
  page.setDefaultTimeout(10000);
  page.setDefaultNavigationTimeout(15000);
  await page.context().addCookies([
    {
      name: "robot_local_session",
      value: "synthetic-existing-hub-cookie",
      url: base,
    },
  ]);
  const errors = [];
  page.on("pageerror", () => errors.push("browser error"));
  await page.goto(base + "/yoga-sensors");
  await page.waitForFunction(() => document.body.textContent.includes("pair"));
  await page.evaluate(
    async (token) =>
      fetch("/api/local-access", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ token }),
      }),
    token,
  );
  await page.reload();
  const cookies = await page.context().cookies(base);
  assert.equal(
    cookies.find((c) => c.name === "robot_local_session")?.value,
    "synthetic-existing-hub-cookie",
  );
  assert.ok(cookies.some((c) => c.name === "robot_yoga_session"));
  const initial = await page.evaluate(async () => {
    const r = await fetch("/api/yoga-sensors");
    return { status: r.status, body: await r.json() };
  });
  assert.equal(initial.status, 200);
  assert.deepEqual(initial.body, { running: false });
  const denied = await page.evaluate(async () =>
    fetch("/api/yoga-sensors", {
      headers: { "Tailscale-User-Login": "synthetic-test" },
    }).then((r) => r.status),
  );
  assert.equal(denied, 403);
  const blockedStart = await page.evaluate(async () =>
    fetch("/api/yoga-sensors", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action: "start" }),
    }).then((r) => r.status),
  );
  assert.equal(blockedStart, 409);
  const lightGate = await page.evaluate(async () => {
    const get = await fetch("/api/yoga-lighting");
    const idle = await get.json();
    const start = await fetch("/api/yoga-lighting", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action: "start" }),
    });
    const remote = await fetch("/api/yoga-lighting", {
      headers: { "Tailscale-User-Login": "synthetic-test" },
    });
    const invalid = await fetch("/api/yoga-lighting", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        action: "colour",
        colour: "arbitrary-shell-command",
      }),
    });
    return {
      get: get.status,
      idle,
      start: start.status,
      remote: remote.status,
      invalid: invalid.status,
    };
  });
  assert.equal(lightGate.get, 200);
  assert.equal(lightGate.idle.state, "not-installed");
  assert.equal(lightGate.idle.running, false);
  assert.equal(lightGate.start, 409);
  assert.equal(lightGate.remote, 403);
  assert.equal(lightGate.invalid, 400);
  let starts = 0,
    stops = 0;
  const fixture = {
    running: true,
    expiresAt: Date.now() + 300000,
    capabilities: {
      presence: { available: true, access: "Allowed" },
      accelerometer: {
        available: true,
        minimumReportIntervalMs: 5,
        currentReportIntervalMs: 100,
        shakenSubscribed: false,
      },
      lighting: { available: false, deviceCount: 0 },
    },
    reading: {
      presence: "Present",
      presenceAgeMs: 0,
      presenceStale: false,
      distanceMm: null,
      acceleration: { x: 0, y: 0, z: 1 },
      shakeCount: null,
    },
  };
  await page.route("**/api/yoga-sensors", async (route) => {
    const body = route.request().postDataJSON();
    if (body?.action === "start") starts++;
    if (body?.action === "stop") stops++;
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify(
        body?.action === "stop" ? { running: false } : fixture,
      ),
    });
  });
  await page.getByRole("button", { name: /Start.*observation/i }).click();
  await page.getByText("Present", { exact: true }).waitFor();
  assert.equal(starts, 1);
  assert.equal(
    await page.evaluate(
      () => document.documentElement.scrollWidth > innerWidth,
    ),
    false,
  );
  await page.screenshot({
    path: ".next/yoga-demo-synthetic.png",
    fullPage: true,
  });
  await page.getByRole("button", { name: /Stop/i }).click();
  await page.waitForFunction(() =>
    Array.from(document.querySelectorAll("button")).some(
      (b) => b.textContent.includes("Start 5-minute") && !b.disabled,
    ),
  );
  assert.ok(stops >= 1);
  assert.equal(await page.getByText("Present", { exact: true }).count(), 0);
  await page.unroute("**/api/yoga-sensors");
  let releaseStart;
  const delayed = new Promise((resolve) => {
    releaseStart = resolve;
    releaseDelayedStart = resolve;
  });
  let seenStart;
  const started = new Promise((resolve) => {
    seenStart = resolve;
  });
  await page.route("**/api/yoga-sensors", async (route) => {
    const body = route.request().postDataJSON();
    if (body?.action === "start") {
      seenStart();
      await delayed;
    }
    if (body?.action === "stop") stops++;
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify(
        body?.action === "stop" ? { running: false } : fixture,
      ),
    });
  });
  const beforeRace = stops;
  await page.getByRole("button", { name: /Start.*observation/i }).click();
  await bounded(started, "Delayed Start request");
  await page.getByRole("button", { name: /Stop/i }).click();
  releaseStart();
  await page.waitForFunction(() =>
    Array.from(document.querySelectorAll("button")).some(
      (b) => b.textContent.includes("Start 5-minute") && !b.disabled,
    ),
  );
  assert.ok(stops >= beforeRace + 2, "late Start must be stopped again");
  assert.equal(await page.getByText("Present", { exact: true }).count(), 0);
  // The light test is separate from observation and never enables real hardware.
  const observationStartsBeforeLighting = starts;
  let lightRunning = false,
    lightReady = false,
    lightStarts = 0,
    lightStops = 0;
  const sentColours = [];
  await page.route("**/api/yoga-lighting", async (route) => {
    const body = route.request().postDataJSON();
    if (body?.action === "start") {
      lightRunning = true;
      lightStarts++;
    }
    if (body?.action === "stop") {
      lightRunning = false;
      lightStops++;
    }
    if (body?.action === "colour") sentColours.push(body.colour);
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        running: lightRunning,
        state: lightRunning ? (lightReady ? "ready" : "waiting") : "stopped",
        detail: lightRunning
          ? lightReady
            ? "Ready for a colour command. Brightness is limited to 20%."
            : "Ring detected. Awaiting Windows control."
          : "Light test stopped.",
        deviceCount: 1,
        lampCount: 24,
        minimumUpdateIntervalMs: 5,
        expiresAt: Date.now() + 300000,
        ...(sentColours.length ? { lastCommand: sentColours.at(-1) } : {}),
      }),
    });
  });
  await page.reload();
  await page.waitForFunction(() =>
    Array.from(document.querySelectorAll("button")).some(
      (b) => b.textContent === "Start light test" && !b.disabled,
    ),
  );
  await page
    .getByRole("button", { name: "Start light test", exact: true })
    .click();
  await page.getByText("Awaiting control", { exact: true }).waitFor();
  assert.equal(
    await page.getByRole("button", { name: "Blue", exact: true }).isDisabled(),
    true,
  );
  assert.equal(sentColours.length, 0);
  lightReady = true;
  await page.getByText("Ready", { exact: true }).waitFor();
  await page.getByRole("button", { name: "Blue", exact: true }).click();
  await page
    .getByText(
      "Blue command acknowledged. Check the physical ring to confirm.",
      { exact: true },
    )
    .waitFor();
  assert.deepEqual(sentColours, ["blue"]);
  assert.equal(starts, observationStartsBeforeLighting);
  assert.equal(lightStarts, 1);
  assert.equal(
    await page.evaluate(
      () => document.documentElement.scrollWidth > innerWidth,
    ),
    false,
  );
  // Synthetic visibility event verifies cleanup without manipulating any live sensor page.
  await page.evaluate(() => {
    Object.defineProperty(document, "visibilityState", {
      configurable: true,
      get: () => "hidden",
    });
    document.dispatchEvent(new Event("visibilitychange"));
  });
  await page.waitForFunction(() =>
    Array.from(document.querySelectorAll("button")).some(
      (b) => b.textContent === "Release light" && b.disabled,
    ),
  );
  assert.ok(lightStops >= 1);
  assert.equal(
    await page.getByRole("button", { name: "Blue", exact: true }).isDisabled(),
    true,
  );
  await page.unroute("**/api/yoga-lighting");
  let lightStartSeen;
  const lightStartRequested = new Promise((resolve) => {
    lightStartSeen = resolve;
  });
  const delayedLightStart = new Promise((resolve) => {
    releaseDelayedLightStart = resolve;
  });
  await page.route("**/api/yoga-lighting", async (route) => {
    const body = route.request().postDataJSON();
    if (body?.action === "start") {
      lightStartSeen();
      await delayedLightStart;
    }
    if (body?.action === "stop") lightStops++;
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        running: body?.action === "start",
        state: body?.action === "start" ? "ready" : "stopped",
        detail: "Synthetic delayed start",
        deviceCount: 1,
        lampCount: 24,
        expiresAt: Date.now() + 300000,
      }),
    });
  });
  await page.reload();
  await page.waitForFunction(() =>
    Array.from(document.querySelectorAll("button")).some(
      (b) => b.textContent === "Start light test" && !b.disabled,
    ),
  );
  const lightStopsBeforeRace = lightStops;
  await page
    .getByRole("button", { name: "Start light test", exact: true })
    .click();
  await bounded(lightStartRequested, "Delayed light start request");
  await page
    .getByRole("button", { name: "Release light", exact: true })
    .click();
  releaseDelayedLightStart();
  await page.waitForFunction(() =>
    Array.from(document.querySelectorAll("button")).some(
      (b) => b.textContent === "Start light test" && !b.disabled,
    ),
  );
  assert.ok(
    lightStops >= lightStopsBeforeRace + 2,
    "late light Start must be released again",
  );
  assert.equal(
    await page.getByRole("button", { name: "Blue", exact: true }).isDisabled(),
    true,
  );
  assert.deepEqual(errors, []);
  console.log(
    "PASS: paired sensor/light routes, remote denial, disabled workers, synthetic 1024x600 UI, control ownership, colour acknowledgement and hide/Stop cleanup. No hardware was read.",
  );
} finally {
  releaseDelayedStart();
  releaseDelayedLightStart();
  await bounded(browser?.close(), "Synthetic browser cleanup", 10000);
  if (!serverClosed) {
    if (server.connected) server.send({ type: "shutdown" }, () => {});
    else server.kill();
    try {
      await bounded(serverFinished, "Synthetic server cleanup", 10000);
    } catch {
      if (
        !serverClosed &&
        server.pid &&
        server.exitCode === null &&
        server.signalCode === null
      ) {
        if (process.platform === "win32") {
          const killer = spawn(
            path.join(
              process.env.SystemRoot || "C:\\Windows",
              "System32",
              "taskkill.exe",
            ),
            ["/PID", String(server.pid), "/T", "/F"],
            { windowsHide: true, stdio: "ignore" },
          );
          await bounded(
            new Promise((resolve) => {
              killer.once("close", resolve);
              killer.once("error", resolve);
            }),
            "Synthetic process tree cleanup",
            5000,
          );
        } else server.kill("SIGKILL");
      }
      await bounded(serverFinished, "Synthetic server exit", 5000);
    }
  }
  let released = false;
  for (let attempt = 0; attempt < 40 && !released; attempt++) {
    try {
      await portFree();
      released = true;
    } catch {
      await delay(100);
    }
  }
  assert.ok(released, "Synthetic test port3101 was not released.");
  console.log("Synthetic test server stopped; port3101 is closed.");
}
