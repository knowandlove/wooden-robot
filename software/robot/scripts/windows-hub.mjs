import { spawn, execFile } from "node:child_process";
import { promisify } from "node:util";
import { createServer } from "node:net";
import {
  appendFile,
  mkdir,
  open,
  readFile,
  unlink,
  writeFile,
} from "node:fs/promises";
import { existsSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { randomBytes } from "node:crypto";

const execute = promisify(execFile);
const here = dirname(fileURLToPath(import.meta.url));
const app = resolve(here, "..");
const delay = (ms) => new Promise((done) => setTimeout(done, ms));

export function selectFaceDisplay(displays) {
  if (displays.Remote)
    throw new Error(
      "Remote Desktop session: sign in at the PC to show the physical face.",
    );
  const matches = displays.Screens.filter(
    (s) => s.Width === 1024 && s.Height === 600,
  );
  if (matches.length !== 1)
    throw new Error(
      `Expected exactly one 1024x600 display at 100% scale; found ${matches.length}. Use Windows Display settings at the PC.`,
    );
  return matches[0];
}

export function edgeArguments(screen, profile, localToken) {
  return [
    "--kiosk",
    "http://127.0.0.1:3000/face" + (localToken ? `#pair=${localToken}` : ""),
    "--edge-kiosk-type=fullscreen",
    "--no-first-run",
    "--no-default-browser-check",
    `--user-data-dir=${profile}`,
    `--window-position=${screen.X},${screen.Y}`,
    "--window-size=1024,600",
  ];
}

async function displays() {
  const { stdout } = await execute(
    process.env.ROBOT_POWERSHELL || "pwsh.exe",
    [
      "-NoProfile",
      "-NonInteractive",
      "-File",
      join(here, "windows-displays.ps1"),
    ],
    { windowsHide: true, timeout: 15000 },
  );
  return JSON.parse(stdout);
}

async function kioskProcesses(edge, profile) {
  const { stdout } = await execute(
    process.env.ROBOT_POWERSHELL || "pwsh.exe",
    [
      "-NoProfile",
      "-NonInteractive",
      "-File",
      join(here, "windows-kiosk-process.ps1"),
      "-BrowserPath",
      edge,
      "-ProfilePath",
      profile,
    ],
    { windowsHide: true, timeout: 15000 },
  );
  return JSON.parse(stdout);
}

async function assertKioskProfileFree(edge, profile) {
  const owners = await kioskProcesses(edge, profile);
  if (owners.length)
    throw new Error(
      `The dedicated robot Edge profile is already running (PID ${owners.map((owner) => owner.pid).join(", ")}). Close that robot face with Alt+F4, then retry. Personal Edge windows are unrelated.`,
    );
}

export function launchedKioskOwner(owners, launcherPid, started) {
  const matches = owners.filter(
    (owner) =>
      (owner.pid === launcherPid || owner.parentPid === launcherPid) &&
      Date.parse(owner.created) >= started - 2000 &&
      Date.parse(owner.created) <= started + 15000,
  );
  return matches.length === 1 ? matches[0] : null;
}

async function waitForKioskOwner(edge, profile, launcherPid, started) {
  while (Date.now() - started < 10000) {
    const owner = launchedKioskOwner(
      await kioskProcesses(edge, profile),
      launcherPid,
      started,
    );
    if (owner) return owner;
    await delay(300);
  }
  throw new Error(
    "Could not verify the new Edge kiosk process. Close any robot face that opened, then retry.",
  );
}

async function ensurePortFree(port) {
  await new Promise((done, fail) => {
    const server = createServer();
    server.once("error", () =>
      fail(
        new Error(
          `Port ${port} is occupied. Stop the existing app before starting the hub.`,
        ),
      ),
    );
    server.listen(port, "127.0.0.1", () => server.close(done));
  });
}

async function healthy() {
  try {
    const responses = await Promise.all(
      [3000, 4100].map((port) =>
        fetch(`http://127.0.0.1:${port}/api/health`, {
          signal: AbortSignal.timeout(2000),
        }),
      ),
    );
    const states = await Promise.all(
      responses.map(async (r) => (r.ok ? r.json() : null)),
    );
    return states.every((state) => state?.ok === true);
  } catch {
    return false;
  }
}

async function main() {
  if (process.platform !== "win32")
    throw new Error("This launcher is for Windows.");
  if (process.argv.includes("--probe")) {
    console.log(JSON.stringify(await displays(), null, 2));
    return;
  }
  const stateRoot = join(process.env.LOCALAPPDATA, "WoodenRobot");
  const lockPath = join(stateRoot, "hub.lock.json");
  const stopPath = join(stateRoot, "stop-request");
  if (process.argv.includes("--stop")) {
    if (!existsSync(lockPath)) {
      console.log("The managed hub is not running.");
      return;
    }
    await writeFile(stopPath, "stop\n");
    const deadline = Date.now() + 75000;
    while (existsSync(lockPath) && Date.now() < deadline) await delay(200);
    if (existsSync(lockPath))
      throw new Error(
        "Hub shutdown timed out. Check hub.log and launcher.stderr.log.",
      );
    console.log("Managed hub stopped; personal browser windows are untouched.");
    return;
  }
  const noKiosk = process.argv.includes("--no-kiosk");
  const profile = join(stateRoot, "edge-profile");
  if (!existsSync(join(app, ".next", "BUILD_ID")))
    throw new Error("Run npm.cmd ci and npm.cmd run build first.");
  const edge = [
    process.env["ProgramFiles(x86)"],
    process.env.ProgramFiles,
    process.env.LOCALAPPDATA,
  ]
    .filter(Boolean)
    .map((base) => join(base, "Microsoft", "Edge", "Application", "msedge.exe"))
    .find(existsSync);
  if (!noKiosk && !edge)
    throw new Error(
      "Microsoft Edge is missing; install it before enabling the face.",
    );
  await mkdir(stateRoot, { recursive: true });
  if (existsSync(lockPath)) {
    const lock = JSON.parse(await readFile(lockPath, "utf8"));
    let alive = true;
    try {
      process.kill(lock.pid, 0);
    } catch (error) {
      if (error.code === "ESRCH") alive = false;
    }
    if (alive)
      throw new Error(
        "A hub launcher is already running. Use start-windows-hub.ps1 -Stop first.",
      );
    await unlink(lockPath);
  }
  const lockFile = await open(lockPath, "wx");
  await lockFile.writeFile(JSON.stringify({ pid: process.pid, app }));
  await lockFile.close();
  await unlink(stopPath).catch((e) => {
    if (e.code !== "ENOENT") throw e;
  });
  const log = async (message) => {
    const line = `${new Date().toISOString()} ${message}\n`;
    console.log(line.trim());
    await appendFile(join(stateRoot, "hub.log"), line);
  };
  let stopping = false;
  let server;
  let browser;
  let browserOwner;
  let browserLaunch;
  const closeBrowser = async () => {
    if (!browserOwner) return;
    const owners = await kioskProcesses(edge, profile);
    if (
      !owners.some(
        (owner) =>
          owner.pid === browserOwner.pid &&
          owner.created === browserOwner.created,
      )
    )
      browserOwner = launchedKioskOwner(
        owners,
        browserLaunch.pid,
        browserLaunch.started,
      );
    if (browserOwner)
      await execute(
        "taskkill.exe",
        ["/PID", String(browserOwner.pid), "/T", "/F"],
        { windowsHide: true },
      ).catch(() => {});
    browserOwner = undefined;
    browser = undefined;
    browserLaunch = undefined;
  };
  const stop = () => {
    stopping = true;
  };
  process.on("SIGINT", stop);
  process.on("SIGTERM", stop);
  const stopPoll = setInterval(() => {
    if (existsSync(stopPath)) stop();
  }, 500);
  try {
    await Promise.all([ensurePortFree(3000), ensurePortFree(4100)]);
    if (!noKiosk) await assertKioskProfileFree(edge, profile);
    const localToken = randomBytes(32).toString("base64url");
    // Local pairing link only; never print it or put it in the repository.
    await writeFile(
      join(stateRoot, "Robot Controls.url"),
      `[InternetShortcut]\r\nURL=http://127.0.0.1:3000/#pair=${localToken}\r\n`,
      { mode: 0o600 },
    );
    let displayProblem = "";
    while (!stopping) {
      server = spawn(
        process.execPath,
        [join(here, "run.mjs"), "--production"],
        {
          cwd: app,
          windowsHide: true,
          stdio: ["ignore", "inherit", "inherit", "ipc"],
          env: {
            ...process.env,
            HOST: "127.0.0.1",
            PORT: "3000",
            CORE_PORT: "4100",
            ROBOT_DATA_DIR: join(stateRoot, "data"),
            ROBOT_LOCAL_TOKEN: localToken,
            ROBOT_VOICE_ENV_FILE: join(stateRoot, "voice.env"),
            ROBOT_REMOTE_ACCESS_FILE: join(stateRoot, "access.env"),
            ROBOT_MEMORY_DB: join(stateRoot, "memory", "memory.sqlite3"),
          },
        },
      );
      let serverClosed = false;
      server.once("close", () => {
        serverClosed = true;
      });
      server.once("error", (error) => {
        void log(error.message);
      });
      const deadline = Date.now() + 60000;
      while (
        !stopping &&
        !serverClosed &&
        !(await healthy()) &&
        Date.now() < deadline
      )
        await delay(500);
      if (!stopping && !serverClosed && !(await healthy()))
        throw new Error(
          "Core/web startup timed out. Read launcher.stderr.log.",
        );
      if (!stopping && !serverClosed)
        await log("Core and web app ready at http://127.0.0.1:3000.");
      while (!stopping && !serverClosed) {
        if (!noKiosk && browserOwner) {
          const owners = await kioskProcesses(edge, profile);
          if (
            !owners.some(
              (owner) =>
                owner.pid === browserOwner.pid &&
                owner.created === browserOwner.created,
            )
          ) {
            browserOwner = launchedKioskOwner(
              owners,
              browserLaunch.pid,
              browserLaunch.started,
            );
          }
        }
        if (!noKiosk && !browserOwner) {
          try {
            const screen = selectFaceDisplay(await displays());
            // A kiosk can outlive a forcibly terminated supervisor. Refuse that
            // existing profile instead of forwarding to it in an endless loop.
            await assertKioskProfileFree(edge, profile);
            const started = Date.now();
            browser = spawn(edge, edgeArguments(screen, profile, localToken), {
              windowsHide: false,
              stdio: "ignore",
            });
            browserLaunch = { pid: browser.pid, started };
            browser.once("error", (error) => {
              void log(error.message);
            });
            // Edge may perform a normal compatibility relaunch. Adopt only the
            // new exact-profile root or direct child of the PID we launched.
            browserOwner = await waitForKioskOwner(
              edge,
              profile,
              browser.pid,
              started,
            );
            displayProblem = "";
            await log(
              `Opened face on ${screen.DeviceName} at ${screen.X},${screen.Y} (1024x600), Edge PID ${browserOwner.pid}.`,
            );
          } catch (error) {
            if (displayProblem !== error.message) await log(error.message);
            displayProblem = error.message;
          }
        }
        await delay(3000);
      }
      if (!stopping) {
        // A fresh web process invalidates its predecessor's cookies. Reopen the
        // dedicated face so it pairs again; never restart a voice conversation.
        await closeBrowser();
        await log("App exited; retrying in five seconds.");
        await delay(5000);
      }
    }
  } finally {
    clearInterval(stopPoll);
    if (server?.connected) {
      const closed = new Promise((done) => server.once("close", done));
      server.send({ type: "shutdown" }, () => {});
      await Promise.race([closed, delay(68000)]);
      if (server.exitCode === null && server.signalCode === null) server.kill();
    }
    // Only our dedicated process tree; never target personal Edge windows.
    await closeBrowser();
    await unlink(lockPath);
    await unlink(stopPath).catch((e) => {
      if (e.code !== "ENOENT") throw e;
    });
    await log("Hub stopped.");
  }
}

if (
  process.argv[1] &&
  resolve(process.argv[1]) === fileURLToPath(import.meta.url)
) {
  main().catch((error) => {
    console.error(error.message);
    process.exitCode = 1;
  });
}
