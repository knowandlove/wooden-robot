// Separate local lab: no core, no voice key, no Tailscale route, no saved token.
import { randomBytes } from "node:crypto";
import { spawn } from "node:child_process";
import { fileURLToPath } from "node:url";
import { existsSync } from "node:fs";
import { createServer } from "node:net";
import path from "node:path";

process.chdir(fileURLToPath(new URL("..", import.meta.url)));
const origin = "http://127.0.0.1:3100";
const token = randomBytes(32).toString("base64url");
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
    .filter((k) => process.env[k])
    .map((k) => [k, process.env[k]]),
);
const delay = (milliseconds) =>
  new Promise((resolve) => setTimeout(resolve, milliseconds));
let child;
let closed = false;
let stopping = false;

async function ensurePortFree() {
  await new Promise((resolve, reject) => {
    const probe = createServer();
    probe.once("error", () =>
      reject(
        new Error(
          "Port 3100 is already in use. Stop that local demo before starting another one.",
        ),
      ),
    );
    probe.listen({ host: "127.0.0.1", port: 3100, exclusive: true }, () =>
      probe.close(resolve),
    );
  });
}

async function stop(code = 0) {
  if (stopping) return;
  stopping = true;
  process.exitCode = code;
  const ownedChild = child;
  if (!ownedChild || closed) return;
  // Windows SIGTERM forcibly ends a process. IPC reaches the imported cleanup
  // handler instead. Production Next runs the server in this owned process.
  const finished = new Promise((resolve) => ownedChild.once("close", resolve));
  if (ownedChild.connected) ownedChild.send({ type: "shutdown" }, () => {});
  else ownedChild.kill();
  let timer;
  await Promise.race([
    finished,
    new Promise((resolve) => {
      timer = setTimeout(resolve, 8000);
    }),
  ]);
  clearTimeout(timer);
  if (closed || ownedChild.exitCode !== null || ownedChild.signalCode !== null)
    return;
  // Only the process tree this launcher created; never kill by process name or
  // touch a pre-existing server/browser. No elevation or policy change.
  if (process.platform === "win32" && ownedChild.pid) {
    const killer = spawn(
      path.join(
        process.env.SystemRoot || "C:\\Windows",
        "System32",
        "taskkill.exe",
      ),
      ["/PID", String(ownedChild.pid), "/T", "/F"],
      { windowsHide: true, stdio: "ignore" },
    );
    await new Promise((resolve) => {
      killer.once("error", resolve);
      killer.once("close", resolve);
    });
  } else ownedChild.kill("SIGKILL");
}

process.on("SIGINT", () => void stop());
process.on("SIGTERM", () => void stop());
process.on("message", (message) => {
  if (message?.type === "shutdown") void stop();
});
if (process.channel) {
  process.on("disconnect", () => void stop());
  process.channel.unref();
}

async function main() {
  if (!existsSync(path.join(".next", "BUILD_ID")))
    throw new Error(
      "Build the robot app first: npm run build. Then start the Yoga demo again.",
    );
  await ensurePortFree();
  if (stopping) return;
  child = spawn(
    process.execPath,
    [
      "--import",
      "./scripts/managed-child.mjs",
      "node_modules/next/dist/bin/next",
      "start",
      "--hostname",
      "127.0.0.1",
      "--port",
      "3100",
    ],
    {
      env: {
        ...environment,
        PORT: "3100",
        HOST: "127.0.0.1",
        CORE_PORT: "42999",
        ROBOT_LOCAL_TOKEN: token,
        ROBOT_YOGA_LAB: "1",
        // Only after a separately approved, signed helper installation.
        ROBOT_YOGA_ALLOW_LIGHTING: process.argv.includes("--allow-lighting")
          ? "1"
          : "0",
        NEXT_TELEMETRY_DISABLED: "1",
        ROBOT_YOGA_ALLOW_LOCAL_SCRIPT: process.argv.includes(
          "--allow-local-script",
        )
          ? "1"
          : "0",
      },
      stdio: ["ignore", "ignore", "ignore", "ipc"],
      windowsHide: true,
    },
  );
  child.on("error", () => {
    console.error("The local demo could not start.");
    void stop(1);
  });
  child.on("close", (code) => {
    closed = true;
    if (!stopping) void stop(code || 1);
  });

  for (let attempt = 0; attempt < 60 && !stopping && !closed; attempt++) {
    try {
      // Readiness must accept this launch's fresh secret and lab cookie name,
      // not merely return HTTP 200 from some other service. This transient
      // cookie stays in this process; the browser pairs itself separately.
      const response = await fetch(`${origin}/api/local-access`, {
        method: "POST",
        headers: { "Content-Type": "application/json", Origin: origin },
        body: JSON.stringify({ token }),
        signal: AbortSignal.timeout(1000),
        redirect: "error",
      });
      const data = response.ok ? await response.json() : null;
      const labCookie = response.headers
        .getSetCookie()
        .some((value) => value.startsWith("robot_yoga_session="));
      if (
        !stopping &&
        !closed &&
        response.ok &&
        data?.required === true &&
        data.authenticated === true &&
        labCookie
      ) {
        const chrome = [
          process.env.ProgramFiles,
          process.env["ProgramFiles(x86)"],
        ]
          .filter(Boolean)
          .map((root) =>
            path.join(root, "Google", "Chrome", "Application", "chrome.exe"),
          )
          .find(existsSync);
        if (chrome && !process.argv.includes("--no-browser")) {
          const browser = spawn(
            chrome,
            ["--new-window", `${origin}/yoga-sensors#pair=${token}`],
            { windowsHide: true, stdio: "ignore" },
          );
          browser.on("error", () =>
            console.error(
              "Chrome could not open the paired demo window. No observation started.",
            ),
          );
          browser.unref();
        }
        console.log(
          `Yoga demo ready on ${origin}/yoga-sensors. Pairing stays in this local browser. Observation starts only when you press Start.`,
        );
        return;
      }
    } catch {
      /* Startup only. Never log tokens, readings, or native errors. */
    }
    await delay(1000);
  }
  if (!stopping) {
    console.error(
      "The local demo did not become ready in time. Stopping its process tree.",
    );
    await stop(1);
  }
}

try {
  await main();
} catch (error) {
  console.error(
    [
      "Port 3100 is already in use. Stop that local demo before starting another one.",
      "Build the robot app first: npm run build. Then start the Yoga demo again.",
    ].includes(error.message)
      ? error.message
      : "The local demo could not start.",
  );
  await stop(1);
}
