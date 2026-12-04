import test from "node:test";
import assert from "node:assert/strict";
import { spawn, execFile } from "node:child_process";
import { promisify } from "node:util";
import { once } from "node:events";
import { createServer } from "node:net";
import { mkdtemp, rm } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import {
  selectFaceDisplay,
  edgeArguments,
  launchedKioskOwner,
} from "./windows-hub.mjs";

const screen = {
  DeviceName: "display-2",
  X: -1024,
  Y: 100,
  Width: 1024,
  Height: 600,
};
test("kiosk ownership follows a fresh Edge relaunch but excludes unrelated or reused PIDs", () => {
  const started = Date.parse("2026-12-04T12:00:00Z");
  const direct = { pid: 10, parentPid: 1, created: "2026-12-04T12:00:00Z" };
  const relaunched = {
    pid: 11,
    parentPid: 10,
    created: "2026-12-04T12:00:01Z",
  };
  assert.equal(launchedKioskOwner([direct], 10, started), direct);
  assert.equal(launchedKioskOwner([relaunched], 10, started), relaunched);
  assert.equal(
    launchedKioskOwner([{ ...relaunched, parentPid: 99 }], 10, started),
    null,
  );
  assert.equal(
    launchedKioskOwner(
      [{ ...relaunched, created: "2026-12-04T13:00:00Z" }],
      10,
      started,
    ),
    null,
  );
  assert.equal(launchedKioskOwner([direct, relaunched], 10, started), null);
});
test("face selection rejects remote, missing, and ambiguous displays", () => {
  assert.throws(
    () => selectFaceDisplay({ Remote: true, Screens: [screen] }),
    /Remote Desktop/,
  );
  assert.throws(
    () => selectFaceDisplay({ Remote: false, Screens: [] }),
    /found 0/,
  );
  assert.throws(
    () => selectFaceDisplay({ Remote: false, Screens: [screen, screen] }),
    /found 2/,
  );
  assert.equal(
    selectFaceDisplay({
      Remote: false,
      Screens: [{ ...screen, Width: 1920 }, screen],
    }),
    screen,
  );
  const args = edgeArguments(
    screen,
    "C:\\Users\\Test User\\Robot\\edge-profile",
  );
  assert.ok(args.includes("--window-position=-1024,100"));
  assert.ok(
    args.includes("--user-data-dir=C:\\Users\\Test User\\Robot\\edge-profile"),
  );
  assert.ok(args.includes("--kiosk"));
  assert.ok(!args.includes("--no-sandbox"));
});

const app = fileURLToPath(new URL("..", import.meta.url));
test(
  "existing kiosk ownership detection excludes unrelated browser processes",
  { skip: process.platform !== "win32" },
  async () => {
    const { stdout } = await promisify(execFile)(
      process.env.ROBOT_POWERSHELL || "pwsh.exe",
      [
        "-NoProfile",
        "-NonInteractive",
        "-File",
        resolve(app, "scripts/windows-kiosk-process.test.ps1"),
      ],
      { windowsHide: true },
    );
    assert.match(stdout, /PASS exact dedicated-profile owners/);
  },
);
const sleep = (ms) => new Promise((done) => setTimeout(done, ms));
async function freePort() {
  const server = createServer();
  server.listen(0, "127.0.0.1");
  await once(server, "listening");
  const port = server.address().port;
  await new Promise((done) => server.close(done));
  return port;
}
async function waitFor(check, message) {
  const deadline = Date.now() + 20000;
  while (Date.now() < deadline) {
    if (await check()) return;
    await sleep(100);
  }
  throw new Error(message);
}
async function reachable(port) {
  try {
    return (
      await fetch(`http://127.0.0.1:${port}/api/state`, {
        signal: AbortSignal.timeout(500),
      })
    ).ok;
  } catch {
    return false;
  }
}

for (const abrupt of [false, true]) {
  test(
    `production launcher releases both ports after ${abrupt ? "forced parent termination" : "IPC shutdown"}`,
    { timeout: 45000 },
    async () => {
      const data = await mkdtemp(join(tmpdir(), "robot-launcher-"));
      const [port, corePort] = await Promise.all([freePort(), freePort()]);
      let output = "";
      const child = spawn(
        process.execPath,
        [resolve(app, "scripts/run.mjs"), "--production"],
        {
          cwd: app,
          windowsHide: true,
          stdio: ["ignore", "pipe", "pipe", "ipc"],
          env: {
            ...process.env,
            HOST: "127.0.0.1",
            PORT: String(port),
            CORE_PORT: String(corePort),
            ROBOT_DATA_DIR: data,
          },
        },
      );
      child.stdout.on("data", (chunk) => {
        output += chunk;
      });
      child.stderr.on("data", (chunk) => {
        output += chunk;
      });
      const closed = once(child, "close");
      try {
        await waitFor(
          async () => (await reachable(port)) && (await reachable(corePort)),
          `Servers failed to start: ${output}`,
        );
        if (abrupt) child.kill("SIGKILL");
        else child.send({ type: "shutdown" });
        await closed;
        await waitFor(
          async () => !(await reachable(port)) && !(await reachable(corePort)),
          "A child server survived its launcher.",
        );
        // Binding again proves the listeners have actually closed, not just gone unhealthy.
        for (const releasedPort of [port, corePort]) {
          const server = createServer();
          server.listen(releasedPort, "127.0.0.1");
          await once(server, "listening");
          await new Promise((done) => server.close(done));
        }
      } catch (error) {
        error.message += `\n${output}`;
        throw error;
      } finally {
        if (child.exitCode === null && child.signalCode === null) {
          child.kill("SIGKILL");
          await closed;
          await sleep(2500);
        }
        // mkdtemp generated this exact child of the OS temp directory.
        await rm(data, { recursive: true, force: true });
      }
    },
  );
}
