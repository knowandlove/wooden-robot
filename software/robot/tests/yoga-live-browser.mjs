// Opt-in local diagnostic. No screenshots, traces, response bodies,
// readings, presence states, distances, motion values or tap counts are logged.
import { spawn } from "node:child_process";
import { randomBytes } from "node:crypto";
import { createServer } from "node:net";
import path from "node:path";
import { chromium } from "playwright";

if (!process.argv.includes("--approved-live"))
  throw new Error("Explicit live-test approval is required.");
const base = "http://127.0.0.1:3101";
const token = randomBytes(32).toString("base64url");
const delay = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
async function bounded(promise, ms = 10000) {
  let timer;
  try {
    return await Promise.race([
      promise,
      new Promise((_, reject) => {
        timer = setTimeout(
          () => reject(new Error("Diagnostic timed out.")),
          ms,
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
      reject(new Error("Diagnostic port3101 is occupied.")),
    );
    probe.listen({ host: "127.0.0.1", port: 3101, exclusive: true }, () =>
      probe.close(resolve),
    );
  });
}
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
      ROBOT_YOGA_LAB: "1",
      ROBOT_YOGA_ALLOW_LOCAL_SCRIPT: "1",
      NEXT_TELEMETRY_DISABLED: "1",
      CORE_PORT: "42999",
    },
    stdio: ["ignore", "ignore", "ignore", "ipc"],
    windowsHide: true,
  },
);
let closed = false;
const finished = new Promise((resolve) =>
  server.once("close", () => {
    closed = true;
    resolve();
  }),
);
server.on("error", () => {});
let browser;
let page;
try {
  let ready = false;
  for (let i = 0; i < 40 && !closed; i++) {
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
  if (!ready) throw new Error("Diagnostic server unavailable.");
  browser = await chromium.launch({ channel: "chrome", headless: true });
  page = await browser.newPage({ viewport: { width: 1024, height: 600 } });
  page.setDefaultTimeout(10000);
  let pageError = false;
  page.on("pageerror", () => {
    pageError = true;
  });
  await page.goto(base + "/yoga-sensors", { timeout: 15000 });
  const paired = await page.evaluate(async (token) => {
    const response = await fetch("/api/local-access", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ token }),
      signal: AbortSignal.timeout(3000),
    });
    return response.status;
  }, token);
  if (paired !== 200) throw new Error("Diagnostic browser pairing failed.");
  await page.reload({ timeout: 15000 });
  await page.getByRole("button", { name: /Start.*observation/i }).click();
  let previous;
  let receivedReadingFrame = false;
  for (let i = 0; i < 15; i++) {
    await delay(1000);
    // Raw response stays in this local browser. Only fixed error categories and
    // capability metadata cross Playwright's boundary into the tool session.
    const metadata = await page.evaluate(async () => {
      const permittedErrors = new Set([
        "The sensor worker could not provide a supported reading.",
        "The sensor worker could not start. No security setting was changed.",
        "Windows stopped the sensor worker. Check its script policy or security notification; do not disable protection.",
        "The sensor worker stopped responding.",
        "Worker output exceeded its limit.",
        "Local pairing required.",
        "This observation belongs to another paired page.",
        "Observation finished. Tap Start to begin again.",
      ]);
      const response = await fetch("/api/yoga-sensors", {
        cache: "no-store",
        signal: AbortSignal.timeout(3000),
      });
      const data = await response.json();
      const notice = document.querySelector(".yoga-notice")?.textContent || "";
      return {
        status: response.status,
        running: data.running === true,
        error:
          typeof data.error === "string"
            ? permittedErrors.has(data.error)
              ? data.error
              : "Other fixed API error"
            : null,
        notice: notice
          ? permittedErrors.has(notice)
            ? notice
            : "Other fixed UI notice"
          : null,
        capabilities: data.capabilities
          ? {
              presenceAvailable: data.capabilities.presence?.available === true,
              presenceAccess:
                data.capabilities.presence?.access === "Allowed"
                  ? "Allowed"
                  : "Unavailable",
              accelerometerAvailable:
                data.capabilities.accelerometer?.available === true,
              shakenSubscribed:
                data.capabilities.accelerometer?.shakenSubscribed === true,
              lightingAvailable: data.capabilities.lighting?.available === true,
            }
          : null,
        receivedReadingFrame: !!data.reading,
      };
    });
    const summary = JSON.stringify({ ...metadata, pageError });
    receivedReadingFrame ||= metadata.receivedReadingFrame;
    if (summary !== previous) {
      console.log(summary);
      previous = summary;
    }
    if (
      !metadata.running ||
      metadata.error ||
      pageError ||
      metadata.status !== 200
    ) {
      process.exitCode = 1;
      break;
    }
  }
  if (!receivedReadingFrame) process.exitCode = 1;
} catch {
  // Playwright errors can include page excerpts; never echo them on a live run.
  console.log(
    JSON.stringify({
      diagnosticError:
        "Live diagnostic could not finish; no page content or sensor data was exported.",
    }),
  );
  process.exitCode = 1;
} finally {
  if (page) {
    try {
      await bounded(
        page.evaluate(async () => {
          await fetch("/api/yoga-sensors", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ action: "stop" }),
            signal: AbortSignal.timeout(3000),
          });
        }),
        4000,
      );
    } catch {}
  }
  let browserClosed = !browser;
  try {
    await bounded(browser?.close(), 5000);
    browserClosed = true;
  } catch {
    process.exitCode = 1;
  }
  if (!closed) {
    if (server.connected) server.send({ type: "shutdown" }, () => {});
    else server.kill();
    try {
      await bounded(finished, 8000);
    } catch {
      if (
        !closed &&
        server.pid &&
        server.exitCode === null &&
        server.signalCode === null
      ) {
        const killer = spawn(
          path.join(
            process.env.SystemRoot || "C:\\Windows",
            "System32",
            "taskkill.exe",
          ),
          ["/PID", String(server.pid), "/T", "/F"],
          { stdio: "ignore", windowsHide: true },
        );
        await bounded(
          new Promise((resolve) => {
            killer.once("close", resolve);
            killer.once("error", resolve);
          }),
          5000,
        ).catch(() => {});
      }
    }
  }
  let released = false;
  for (let i = 0; i < 40 && !released; i++) {
    try {
      await portFree();
      released = true;
    } catch {
      await delay(100);
    }
  }
  if (!released) process.exitCode = 1;
  console.log(
    JSON.stringify({
      cleanup: {
        browserClosed,
        testServerPortReleased: released,
        existingDemoUntouched: true,
      },
    }),
  );
}
