import { spawn, type ChildProcess } from "node:child_process";
import { readAccess } from "./local-access";
import {
  resolveInstalledYogaLighting,
  type LightingResolution,
} from "./yoga-lighting-package";

export const YOGA_COLOURS = ["blue", "amber", "green", "off"] as const;
export type YogaColour = (typeof YOGA_COLOURS)[number];
export type LightingState =
  | "not-installed"
  | "stopped"
  | "starting"
  | "ready"
  | "waiting"
  | "no-device"
  | "identity-required"
  | "ambiguous"
  | "error";
export type YogaLightingStatus = {
  running: boolean;
  state: LightingState;
  detail: string;
  expiresAt?: number;
  deviceCount?: number;
  lampCount?: number;
  minimumUpdateIntervalMs?: number;
  lastCommand?: YogaColour;
};
const details: Record<LightingState, string> = {
  "not-installed":
    "The Store lighting helper must be installed for this Windows user and this local test enabled before it can run.",
  stopped: "Light test stopped. Windows controls the ring.",
  starting: "Opening the registered Windows lighting helper…",
  ready: "Ready for a colour command. Brightness is limited to 20%.",
  waiting:
    "Ring detected. Windows has not given this helper control; check Background light control in Dynamic Lighting settings.",
  "no-device": "The Yoga ring is not currently exposed to this helper.",
  "identity-required":
    "The installed Store package, execution alias or configured identity does not match this helper. No colour was sent.",
  ambiguous:
    "More than one Windows lighting device was found. This demo requires a single attached lighting device.",
  error:
    "The lighting helper stopped or returned an invalid response. No security setting was changed.",
};
const state = (name: LightingState): YogaLightingStatus => ({
  running: false,
  state: name,
  detail: details[name],
});
const nativeStates = [
  "ready",
  "waiting",
  "no-device",
  "identity-required",
  "ambiguous",
  "error",
] as const;
const boundedInteger = (value: unknown, max: number): value is number =>
  Number.isSafeInteger(value) &&
  (value as number) >= 0 &&
  (value as number) <= max;
export function isYogaColour(value: unknown): value is YogaColour {
  return YOGA_COLOURS.includes(value as YogaColour);
}

// Allowlisted metadata only. No native messages, device paths or activity data.
export function decodeLightingStatus(
  value: Record<string, unknown>,
): Partial<YogaLightingStatus> {
  if (
    value.version !== 1 ||
    value.type !== "status" ||
    !nativeStates.includes(value.state as (typeof nativeStates)[number]) ||
    !boundedInteger(value.deviceCount, 100) ||
    !boundedInteger(value.lampCount, 2400) ||
    typeof value.minimumUpdateIntervalMs !== "number" ||
    !Number.isFinite(value.minimumUpdateIntervalMs) ||
    value.minimumUpdateIntervalMs < 0 ||
    value.minimumUpdateIntervalMs > 60_000
  )
    throw new Error("Invalid lighting status");
  const next = value.state as LightingState;
  return {
    state: next,
    detail: details[next],
    deviceCount: value.deviceCount,
    lampCount: value.lampCount,
    minimumUpdateIntervalMs: value.minimumUpdateIntervalMs,
  };
}

type Pending = {
  id: number;
  colour: YogaColour;
  resolve: () => void;
  reject: (error: Error) => void;
  timer: ReturnType<typeof setTimeout>;
};
export class YogaLighting {
  private child?: ChildProcess;
  private owner?: {
    cookie: string;
    nonce: string;
    expires: number;
    touched: number;
  };
  private status = state("stopped");
  private timer?: ReturnType<typeof setInterval>;
  private buffer = "";
  private lastMessage = 0;
  private lastColour = -Infinity;
  private sequence = 0;
  private pending?: Pending;
  private lookup?: AbortController;

  constructor(
    private readonly run = spawn,
    private readonly now = Date.now,
    private readonly resolvePackage: (
      signal: AbortSignal,
    ) => Promise<LightingResolution> = resolveInstalledYogaLighting,
  ) {}

  private enabled() {
    return (
      process.platform === "win32" &&
      process.env.HOST === "127.0.0.1" &&
      process.env.ROBOT_YOGA_LAB === "1" &&
      process.env.ROBOT_YOGA_ALLOW_LIGHTING === "1"
    );
  }

  get(cookie: string): YogaLightingStatus {
    this.checkLease();
    const session = readAccess(cookie);
    if (!session) throw new Error("Local pairing required.");
    if (this.owner && session.nonce !== this.owner.nonce)
      throw new Error("Another paired page owns this light test.");
    if (this.owner) this.owner.touched = this.now();
    // GET is memory-only: the page polls frequently. Package registration is
    // inspected only after an explicit Start, never while viewing this status.
    if (!this.owner && this.status.state === "stopped" && !this.enabled())
      return state("not-installed");
    return structuredClone(this.status);
  }

  start(cookie: string): YogaLightingStatus {
    this.get(cookie);
    if (this.owner) return this.get(cookie);
    if (!this.enabled()) throw new Error(details["not-installed"]);
    const session = readAccess(cookie)!;
    const now = this.now();
    this.owner = {
      cookie,
      nonce: session.nonce,
      expires: now + 300_000,
      touched: now,
    };
    this.status = {
      ...state("starting"),
      running: true,
      expiresAt: this.owner.expires,
    };
    this.buffer = "";
    this.lastMessage = now;
    this.lastColour = -Infinity;
    const lookup = new AbortController();
    this.lookup = lookup;
    // Re-resolve on every new test so a Store update/uninstall cannot leave a
    // stale executable path cached. Concurrent Start requests share this lookup.
    this.timer = setInterval(() => {
      this.checkLease();
      if (this.child) this.write("ping\n");
    }, 500);
    this.timer.unref();
    void this.prepare(lookup);
    return this.get(cookie);
  }

  private async prepare(lookup: AbortController) {
    let resolution: LightingResolution;
    try {
      resolution = await this.resolvePackage(lookup.signal);
    } catch {
      resolution = { state: "error" };
    }
    // A stopped/revoked/replaced test must never spawn after a slow query ends.
    if (lookup.signal.aborted || this.lookup !== lookup) return;
    this.checkLease();
    if (this.lookup !== lookup) return;
    this.lookup = undefined;
    if (resolution.state !== "resolved") {
      this.stopInternal(resolution.state);
      return;
    }
    this.launch(resolution.executable);
  }

  private launch(executable: string) {
    this.lastMessage = this.now();
    let child: ChildProcess;
    try {
      child = this.run(executable, ["--parent-pid", String(process.pid)], {
        windowsHide: true,
        stdio: ["pipe", "pipe", "ignore"],
        env: {
          NODE_ENV: "production",
          SystemRoot: "C:\\Windows",
          WINDIR: "C:\\Windows",
        },
      });
    } catch {
      this.stopInternal("error");
      return;
    }
    this.child = child;
    child.stdout?.setEncoding("utf8");
    child.stdout?.on("data", (chunk: string) => {
      if (this.child !== child) return;
      this.buffer += chunk;
      if (this.buffer.length > 8192) return this.stopInternal("error");
      let end: number;
      while ((end = this.buffer.indexOf("\n")) >= 0) {
        const line = this.buffer.slice(0, end).trim();
        this.buffer = this.buffer.slice(end + 1);
        if (!line) continue;
        try {
          const value = JSON.parse(line);
          if (!value || value.version !== 1) throw new Error("protocol");
          if (value.type === "status") {
            const next = decodeLightingStatus(value);
            this.status = { ...this.status, ...next };
            this.lastMessage = this.now();
            if (
              next.state === "identity-required" ||
              next.state === "error" ||
              next.state === "ambiguous"
            ) {
              this.stopInternal(next.state);
              return;
            }
          } else if (value.type === "ack") {
            const pending = this.pending;
            if (
              !pending ||
              value.id !== pending.id ||
              value.colour !== pending.colour ||
              typeof value.ok !== "boolean"
            )
              throw new Error("ack");
            clearTimeout(pending.timer);
            this.pending = undefined;
            this.lastMessage = this.now();
            if (value.ok) {
              this.status.lastCommand = pending.colour;
              pending.resolve();
            } else
              pending.reject(
                new Error(
                  "Windows did not apply this command. Check whether the helper has control.",
                ),
              );
          } else throw new Error("protocol");
        } catch {
          this.stopInternal("error");
          return;
        }
      }
    });
    child.stdin?.on("error", () => {
      if (this.child === child) this.stopInternal("error");
    });
    child.on("error", () => {
      if (this.child === child) this.stopInternal("error");
    });
    child.on("exit", () => {
      if (this.child === child) this.stopInternal("error");
    });
    this.write("ping\n");
  }

  async colour(
    cookie: string,
    colour: YogaColour,
  ): Promise<YogaLightingStatus> {
    const current = this.get(cookie);
    if (!isYogaColour(colour)) throw new Error("Unknown colour.");
    if (!this.child || current.state !== "ready")
      throw new Error(
        "Start the light test and wait for Windows control first.",
      );
    if (this.pending) throw new Error("Wait for the previous colour command.");
    const now = this.now();
    if (
      now - this.lastColour <
      Math.max(200, current.minimumUpdateIntervalMs || 0)
    )
      throw new Error("Wait briefly before changing colour again.");
    this.lastColour = now;
    const id = ++this.sequence;
    await new Promise<void>((resolve, reject) => {
      const timer = setTimeout(() => this.stopInternal("error"), 2500);
      timer.unref();
      this.pending = { id, colour, resolve, reject, timer };
      this.write(`colour ${id} ${colour}\n`);
    });
    return this.get(cookie);
  }

  private write(message: string) {
    const stream = this.child?.stdin;
    if (!stream || stream.destroyed || stream.writableLength > 512) {
      this.stopInternal("error");
      return;
    }
    stream.write(message, (error) => {
      if (error && this.child?.stdin === stream) this.stopInternal("error");
    });
  }
  checkLease() {
    if (!this.owner) return;
    const now = this.now();
    if (
      !this.enabled() ||
      !readAccess(this.owner.cookie) ||
      now >= this.owner.expires ||
      now - this.owner.touched > 5000
    )
      this.stopInternal();
    else if (this.child && now - this.lastMessage > 8000)
      this.stopInternal("error");
  }
  stop(cookie: string) {
    this.get(cookie);
    this.stopInternal();
    return state("stopped");
  }
  stopInternal(reason: LightingState = "stopped") {
    const lookup = this.lookup;
    this.lookup = undefined;
    lookup?.abort();
    const child = this.child;
    this.child = undefined;
    this.owner = undefined;
    this.buffer = "";
    if (this.timer) clearInterval(this.timer);
    this.timer = undefined;
    if (this.pending) {
      clearTimeout(this.pending.timer);
      this.pending.reject(
        new Error("Light test ended before the colour command was confirmed."),
      );
      this.pending = undefined;
    }
    this.status = {
      ...state(reason),
      deviceCount: this.status.deviceCount,
      lampCount: this.status.lampCount,
    };
    child?.stdout?.destroy();
    // Closing the process releases Windows ownership even if the native loop is stuck.
    child?.stdin?.end("stop\n");
    child?.kill();
  }
}
const global = globalThis as typeof globalThis & {
  yogaLighting?: YogaLighting;
};
export const yogaLighting = (global.yogaLighting ??= new YogaLighting());
