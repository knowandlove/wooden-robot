import {
  mkdirSync,
  readFileSync,
  renameSync,
  writeFileSync,
  existsSync,
} from "node:fs";
import { join } from "node:path";
import { randomUUID } from "node:crypto";
import { LED_CAP, type Cartridge, type Settings } from "../shared/types";

export interface Configuration {
  version: 1;
  settings: Settings;
  cartridges: Cartridge[];
}
export const defaults = (): Configuration => ({
  version: 1,
  settings: {
    name: "Wooden Robot",
    ledBrightness: 0.15,
    volume: 0.5,
    screenRotation: 0,
  },
  cartridges: [
    {
      id: "companion",
      name: "Companion",
      tag: "demo-companion",
      mode: "companion",
      instructions: "Be a warm, curious desk companion. Keep replies short.",
      focusMinutes: 25,
    },
    {
      id: "focus",
      name: "Focus",
      tag: "demo-focus",
      mode: "focus",
      instructions: "Help me protect a quiet block of focused work.",
      focusMinutes: 25,
    },
    {
      id: "music",
      name: "Music demo",
      tag: "demo-music",
      mode: "music",
      instructions: "Describe a calm soundtrack. Playback is simulated.",
      focusMinutes: 25,
    },
  ],
});
export function object(value: unknown): Record<string, unknown> {
  if (!value || typeof value !== "object" || Array.isArray(value))
    throw new Error("Expected a JSON object.");
  return value as Record<string, unknown>;
}
export function text(
  value: unknown,
  name: string,
  max: number,
  allowEmpty = false,
): string {
  if (
    typeof value !== "string" ||
    value.length > max ||
    (!allowEmpty && !value.trim())
  )
    throw new Error(
      `${name} must be ${allowEmpty ? "at most" : "1–"}${max} characters.`,
    );
  return value.trim();
}
export function number(
  value: unknown,
  name: string,
  min: number,
  max: number,
): number {
  if (
    typeof value !== "number" ||
    !Number.isFinite(value) ||
    value < min ||
    value > max
  )
    throw new Error(`${name} must be between ${min} and ${max}.`);
  return value;
}
export function boolean(value: unknown, name: string): boolean {
  if (typeof value !== "boolean")
    throw new Error(`${name} must be true or false.`);
  return value;
}
/** A PN532 UID is 4, 7 or 10 bytes. Keep other simulator labels case-sensitive. */
export function nfcTag(value: unknown): string {
  const tag = text(value, "NFC tag", 100);
  const bytes = tag.replace(/^0x/i, "");
  if (!/^[a-f\d]{2}(?:[\s:-]?[a-f\d]{2})+$/i.test(bytes)) return tag;
  const hex = bytes.replace(/[\s:-]/g, "");
  return [8, 14, 20].includes(hex.length) ? hex.toUpperCase() : tag;
}
export function cartridge(value: unknown, create = false): Cartridge {
  const c = object(value);
  const mode = c.mode;
  if (
    typeof mode !== "string" ||
    !["companion", "focus", "music"].includes(mode)
  )
    throw new Error("Choose Companion, Focus, or Music mode.");
  const id =
    c.id === undefined && create
      ? randomUUID()
      : text(c.id, "Cartridge ID", 80);
  if (!/^[a-zA-Z0-9_-]+$/.test(id))
    throw new Error("Cartridge ID contains unsupported characters.");
  return {
    id,
    name: text(c.name, "Name", 60),
    tag: nfcTag(c.tag),
    mode: mode as Cartridge["mode"],
    instructions: text(c.instructions, "Instructions", 2000, true),
    focusMinutes: number(c.focusMinutes, "Focus minutes", 1, 180),
  };
}
export function settings(value: unknown): Settings {
  const s = object(value);
  // Existing simulator configurations predate rotation; migrate to upright.
  const rotation = s.screenRotation === undefined ? 0 : s.screenRotation;
  if (rotation !== 0 && rotation !== 180)
    throw new Error("Screen rotation must be 0 or 180 degrees.");
  return {
    screenRotation: rotation,
    name: text(s.name, "Robot name", 60),
    ledBrightness: number(s.ledBrightness, "LED brightness", 0, LED_CAP),
    volume: number(s.volume, "Volume", 0, 1),
  };
}
export function configuration(value: unknown): Configuration {
  const c = object(value);
  if (
    c.version !== 1 ||
    !Array.isArray(c.cartridges) ||
    c.cartridges.length > 100
  )
    throw new Error("Unsupported or invalid configuration.");
  const cartridges = c.cartridges.map((v) => cartridge(v));
  if (
    new Set(cartridges.map((c) => c.id)).size !== cartridges.length ||
    new Set(cartridges.map((c) => c.tag)).size !== cartridges.length
  )
    throw new Error("Cartridge IDs and NFC tags must be unique.");
  return { version: 1, settings: settings(c.settings), cartridges };
}
export class ConfigStore {
  readonly file: string;
  constructor(directory: string) {
    mkdirSync(directory, { recursive: true, mode: 0o700 });
    this.file = join(directory, "config.json");
  }
  load(): Configuration {
    if (!existsSync(this.file)) {
      const value = defaults();
      this.save(value);
      return value;
    }
    try {
      return configuration(JSON.parse(readFileSync(this.file, "utf8")));
    } catch {
      throw new Error(
        `Cannot read valid configuration at ${this.file}. Preserve it and repair it before starting; it has not been overwritten.`,
      );
    }
  }
  save(value: Configuration): void {
    const validated = configuration(value);
    const temp = `${this.file}.${randomUUID()}.tmp`;
    writeFileSync(temp, JSON.stringify(validated, null, 2) + "\n", {
      mode: 0o600,
    });
    renameSync(temp, this.file);
  }
}
