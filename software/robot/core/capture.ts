import {
  existsSync,
  mkdirSync,
  readFileSync,
  renameSync,
  writeFileSync,
} from "node:fs";
import { dirname } from "node:path";
import type {
  CaptureReport,
  CaptureStatus,
  CaptureState,
} from "../shared/voice-state";

const FRESH_MS = 5000;
type Entry = CaptureReport & { at: number };
/** Browser reports describe capture, not provider inference. Lost leases stay unknown. */
export class CaptureRegistry {
  private entries = new Map<string, Entry>();
  private clearedIds = new Set<string>();
  private ownerClearedAt?: number;
  private fault = false;
  constructor(
    private file?: string,
    private now = Date.now,
  ) {
    if (!file || !existsSync(file)) return;
    try {
      const saved = JSON.parse(readFileSync(file, "utf8"));
      const pending = Array.isArray(saved) ? saved : saved?.pending;
      const cleared = Array.isArray(saved) ? [] : saved?.clearedIds;
      if (
        (!Array.isArray(saved) && saved?.version !== 1) ||
        !Array.isArray(pending) ||
        pending.length > 128 ||
        !Array.isArray(cleared) ||
        cleared.some(
          (id) => typeof id !== "string" || !/^[\w-]{1,80}$/.test(id),
        ) ||
        (saved.ownerClearedAt !== undefined &&
          !Number.isSafeInteger(saved.ownerClearedAt))
      )
        throw new Error();
      this.clearedIds = new Set(cleared);
      this.ownerClearedAt = saved.ownerClearedAt;
      for (const value of pending) {
        this.validate(value);
        if (this.clearedIds.has(value.clientId)) throw new Error();
        if (value.state !== "off")
          this.entries.set(value.clientId, { ...value, at: -Infinity });
      }
    } catch {
      this.fault = true;
    }
  }
  private validate(value: CaptureReport) {
    if (
      !value ||
      typeof value.clientId !== "string" ||
      !/^[\w-]{1,80}$/.test(value.clientId) ||
      !Number.isSafeInteger(value.sequence) ||
      value.sequence < 1 ||
      !["off", "requesting", "live"].includes(value.state) ||
      typeof value.ready !== "boolean" ||
      ![value.inputLevel, value.outputLevel].every(
        (n) => typeof n === "number" && Number.isFinite(n) && n >= 0 && n <= 1,
      )
    )
      throw new Error("Invalid microphone status report.");
  }
  report(value: CaptureReport): CaptureStatus {
    this.validate(value);
    if (this.fault)
      throw new Error(
        "Microphone status is unavailable. Preserve the capture ledger for diagnosis.",
      );
    if (this.clearedIds.has(value.clientId)) {
      if (value.state === "off") return this.status();
      throw new Error(
        "This microphone capture attempt was cleared by its owner.",
      );
    }
    const previous = this.entries.get(value.clientId);
    if (previous && value.sequence <= previous.sequence) return this.status();
    if (previous?.state === "off" && value.state !== "off")
      throw new Error("This microphone capture attempt has ended.");
    if (
      !previous &&
      value.state !== "off" &&
      (value.sequence !== 1 || value.state !== "requesting")
    )
      throw new Error("Register microphone setup before capturing audio.");
    if (!previous && this.entries.size >= 128) {
      for (const [id, entry] of this.entries)
        if (entry.state === "off") this.entries.delete(id);
      if (this.entries.size >= 128)
        throw new Error("Too many unresolved microphone clients.");
    }
    const entry = { ...value, at: this.now() };
    this.entries.set(value.clientId, entry);
    // Persist lifecycle transitions only. No sound, transcripts, levels, or keys.
    if (!previous || previous.state !== value.state) {
      try {
        this.save();
      } catch {
        this.fault = true;
        throw new Error("Microphone status could not be saved.");
      }
    }
    return this.status();
  }
  private save() {
    if (!this.file) return;
    mkdirSync(dirname(this.file), { recursive: true });
    const pending = [...this.entries.values()]
      .filter((e) => e.state !== "off")
      .map((e) => ({
        clientId: e.clientId,
        sequence: e.sequence,
        state: e.state,
        ready: false,
        inputLevel: 0,
        outputLevel: 0,
      }));
    writeFileSync(
      `${this.file}.tmp`,
      JSON.stringify({
        version: 1,
        pending,
        clearedIds: [...this.clearedIds],
        ownerClearedAt: this.ownerClearedAt,
      }),
      { mode: 0o600, flush: true },
    );
    renameSync(`${this.file}.tmp`, this.file);
  }
  /** Owner attestation resolves stale reports; it cannot stop or inspect hardware. */
  clearStale(confirmed: unknown): CaptureStatus {
    if (confirmed !== true)
      throw new Error("Confirm that all robot voice pages are closed.");
    if (this.fault)
      throw new Error(
        "The capture ledger is damaged or unavailable. Preserve it for diagnosis.",
      );
    const now = this.now();
    const pending = [...this.entries.values()].filter(
      (entry) => entry.state !== "off",
    );
    if (pending.some((entry) => now - entry.at < FRESH_MS))
      throw new Error(
        "A robot voice page is still reporting microphone activity or permission setup. Close it first.",
      );
    // Synchronous check, update and persistence prevent a fresh report interleaving.
    for (const entry of pending) {
      this.clearedIds.add(entry.clientId);
      this.entries.delete(entry.clientId);
    }
    this.ownerClearedAt = now;
    try {
      this.save();
    } catch {
      this.fault = true;
      throw new Error("Microphone recovery could not be saved.");
    }
    return this.status();
  }
  isLive(clientId: string) {
    const entry = this.entries.get(clientId);
    return (
      !this.fault && entry?.state === "live" && this.now() - entry.at < FRESH_MS
    );
  }
  status(): CaptureStatus {
    let capture: CaptureState = this.fault ? "unknown" : "off";
    let ready = false,
      inputLevel = 0,
      outputLevel = 0;
    for (const entry of this.entries.values()) {
      if (entry.state === "off") continue;
      const stale = this.now() - entry.at >= FRESH_MS;
      if (stale) {
        if (capture !== "live") capture = "unknown";
        continue;
      }
      if (entry.state === "live") {
        capture = "live";
        ready ||= entry.ready;
        inputLevel = Math.max(inputLevel, entry.inputLevel);
        outputLevel = Math.max(outputLevel, entry.outputLevel);
      } else if (capture === "off") capture = "requesting";
    }
    return {
      enabled: true,
      capture,
      ready,
      inputLevel,
      outputLevel,
      updatedAt: this.now(),
      ...(this.ownerClearedAt !== undefined
        ? { ownerClearedAt: this.ownerClearedAt }
        : {}),
    };
  }
}
