import { spawn, type ChildProcess } from "node:child_process";
import path from "node:path";
import { readAccess } from "./local-access";

export type YogaStatus = {
  running: boolean;
  expiresAt?: number;
  error?: string;
  capabilities?: {
    presence: { available: boolean; access?: string; detail?: string };
    accelerometer: {
      available: boolean;
      minimumReportIntervalMs?: number;
      currentReportIntervalMs?: number;
      shakenSubscribed?: boolean;
      detail?: string;
    };
    lighting: { available: boolean; deviceCount: number; detail: string };
  };
  reading?: {
    presence: string;
    presenceAgeMs: number | null;
    presenceStale: boolean;
    distanceMm: number | null;
    acceleration: { x: number; y: number; z: number } | null;
    shakeCount: number | null;
  };
};

const number = (value: unknown) =>
  typeof value === "number" && Number.isFinite(value);
const interval = (value: unknown) =>
  number(value) && (value as number) >= 0 ? (value as number) : undefined;

// Only this schema crosses the pipe. No device IDs, native errors or arbitrary
// worker text may reach the browser, app logs, or global robot state.
export function decodeYogaMessage(
  line: string,
  status: YogaStatus,
): YogaStatus {
  const value = JSON.parse(line);
  if (value.version !== 1) throw new Error("Unknown worker format");
  if (value.type === "capabilities") {
    return {
      ...status,
      capabilities: {
        presence: {
          available: value.presence?.available === true,
          access:
            value.presence?.access === "Allowed" ? "Allowed" : "Unavailable",
        },
        accelerometer: {
          available: value.accelerometer?.available === true,
          minimumReportIntervalMs: interval(
            value.accelerometer?.minimumReportIntervalMs,
          ),
          currentReportIntervalMs: interval(
            value.accelerometer?.currentReportIntervalMs,
          ),
          shakenSubscribed: value.accelerometer?.shakenSubscribed === true,
          detail:
            value.accelerometer?.shakenSubscribed === true
              ? "Windows shake events; not Lenovo case taps."
              : value.accelerometer?.shakenReason === "event-bridge-unavailable"
                ? "The local shake-event adapter could not load. No shake count is available."
                : "Windows shake subscription is unavailable. Lenovo tap events are not exposed here.",
        },
        lighting: {
          available: false,
          deviceCount: interval(value.lighting?.deviceCount) ?? 0,
          detail:
            (interval(value.lighting?.deviceCount) ?? 0) > 0
              ? "Lighting detected. Use the separate light test after the Windows helper is installed. Observation sends no light commands."
              : "No Windows lighting device was detected. Observation sends no light commands.",
        },
      },
    };
  }
  if (value.type === "snapshot") {
    if (!status.capabilities) throw new Error("Missing capability handshake");
    const p = value.presence;
    const a = value.accelerometer;
    const usablePresence =
      status.capabilities.presence.available &&
      p &&
      (!p.reason || p.reason === "stale-reading");
    const freshMotion =
      status.capabilities.accelerometer.available && a?.stale === false;
    return {
      ...status,
      reading: {
        presence:
          usablePresence && ["Present", "NotPresent"].includes(p?.state)
            ? p.state
            : "Unknown",
        presenceAgeMs: interval(p?.ageMs) ?? null,
        presenceStale: p?.stale !== false,
        distanceMm:
          usablePresence && number(p?.distanceMm) && p.distanceMm >= 0
            ? p.distanceMm
            : null,
        acceleration:
          freshMotion && [a.x, a.y, a.z].every(number)
            ? { x: a.x, y: a.y, z: a.z }
            : null,
        shakeCount:
          status.capabilities.accelerometer.shakenSubscribed &&
          Number.isSafeInteger(value.shaken?.count) &&
          value.shaken.count >= 0
            ? value.shaken.count
            : null,
      },
    };
  }
  throw new Error("Unexpected worker message");
}

type Owner = {
  cookie: string;
  nonce: string;
  expires: number;
  touched: number;
};
export class YogaObserver {
  private child?: ChildProcess;
  private owner?: Owner;
  private status: YogaStatus = { running: false };
  private timer?: ReturnType<typeof setInterval>;
  private buffer = "";
  private lastMessage = 0;
  constructor(
    private readonly run = spawn,
    private readonly now = Date.now,
  ) {}

  start(cookie: string): YogaStatus {
    const session = readAccess(cookie);
    if (!session) throw new Error("Local pairing required.");
    if (this.child) return this.get(cookie);
    if (process.platform !== "win32")
      throw new Error("Yoga observation needs Windows on the Yoga.");
    if (process.env.HOST !== "127.0.0.1" || process.env.ROBOT_YOGA_LAB !== "1")
      throw new Error("Use the isolated loopback Yoga demo launcher.");
    // This session-only flag is set by the explicit, reviewed launcher switch.
    // Never silently change machine/user policy or use ExecutionPolicy Bypass.
    if (process.env.ROBOT_YOGA_ALLOW_LOCAL_SCRIPT !== "1")
      throw new Error(
        "Observation is disabled. Approve the local worker before launching this demo with --allow-local-script.",
      );
    const now = this.now();
    this.owner = {
      cookie,
      nonce: session.nonce,
      expires: now + 300_000,
      touched: now,
    };
    this.status = { running: true, expiresAt: this.owner.expires };
    this.buffer = "";
    this.lastMessage = now;
    const child = this.run(
      path.join(
        process.env.SystemRoot || "C:\\Windows",
        "System32",
        "WindowsPowerShell",
        "v1.0",
        "powershell.exe",
      ),
      [
        "-NoProfile",
        "-NonInteractive",
        "-ExecutionPolicy",
        "RemoteSigned",
        "-File",
        path.join(process.cwd(), "scripts", "yoga-observe.ps1"),
        "-DurationSeconds",
        "300",
        "-ParentProcessId",
        String(process.pid),
      ],
      {
        windowsHide: true,
        stdio: ["ignore", "pipe", "ignore"],
        env: {
          NODE_ENV: process.env.NODE_ENV,
          SystemRoot: process.env.SystemRoot,
          TEMP: process.env.TEMP,
          TMP: process.env.TMP,
        },
      },
    );
    this.child = child;
    child.stdout?.setEncoding("utf8");
    child.stdout?.on("data", (chunk: string) => {
      if (this.child !== child) return;
      this.buffer += chunk;
      if (this.buffer.length > 32_768)
        return this.stopInternal("Worker output exceeded its limit.");
      let end: number;
      while ((end = this.buffer.indexOf("\n")) >= 0) {
        const line = this.buffer.slice(0, end).trim();
        this.buffer = this.buffer.slice(end + 1);
        if (!line) continue;
        try {
          this.status = decodeYogaMessage(line, this.status);
          this.lastMessage = this.now();
        } catch {
          this.stopInternal(
            "The sensor worker could not provide a supported reading.",
          );
          return;
        }
      }
    });
    child.on("error", () => {
      if (this.child === child)
        this.stopInternal(
          "The sensor worker could not start. No security setting was changed.",
        );
    });
    child.on("exit", (code) => {
      if (this.child === child)
        this.stopInternal(
          code
            ? "Windows stopped the sensor worker. Check its script policy or security notification; do not disable protection."
            : undefined,
        );
    });
    this.timer = setInterval(() => this.checkLease(), 500);
    this.timer.unref();
    return this.get(cookie);
  }

  checkLease() {
    const now = this.now();
    if (!this.owner) return;
    if (
      !readAccess(this.owner.cookie) ||
      now >= this.owner.expires ||
      now - this.owner.touched > 5_000
    )
      this.stopInternal();
    else if (now - this.lastMessage > 15_000)
      this.stopInternal("The sensor worker stopped responding.");
  }

  get(cookie: string): YogaStatus {
    this.checkLease();
    const session = readAccess(cookie);
    if (!session) throw new Error("Local pairing required.");
    if (this.owner && session.nonce !== this.owner.nonce)
      throw new Error(
        "Another paired page owns this observation. Stop it there first.",
      );
    if (this.owner) this.owner.touched = this.now();
    return structuredClone(this.status);
  }

  stop(cookie: string): YogaStatus {
    this.get(cookie);
    this.stopInternal();
    return { running: false };
  }

  stopInternal(error?: string) {
    const child = this.child;
    this.child = undefined;
    this.owner = undefined;
    this.buffer = "";
    if (this.timer) clearInterval(this.timer);
    this.timer = undefined;
    this.status = { running: false, ...(error ? { error } : {}) };
    child?.stdout?.destroy();
    child?.kill();
  }
}

const global = globalThis as typeof globalThis & {
  yogaObserver?: YogaObserver;
};
export const yogaObserver = (global.yogaObserver ??= new YogaObserver());
