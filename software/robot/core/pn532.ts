// NXP UM0701-02 §§6.1–6.2, 7.2.10–11, 7.3.1 and 7.3.5.
// https://www.nxp.com/docs/en/user-guide/141520.pdf
import { setTimeout as sleep } from "node:timers/promises";
import { TagPresence, type TagEvent } from "./tag-presence";

// Caller owns an exclusive, drained CP2102 HSU stream (115200 8N1). Reject on
// loss, honor cancellation, and retire the stream after disconnect. No probing.
export interface Pn532Transport {
  write(bytes: Uint8Array, signal: AbortSignal): Promise<void>;
  read(signal: AbortSignal): Promise<Uint8Array>;
}

const ACK = [0, 0, 0xff, 0, 0xff, 0];
const sum = (bytes: number[]) => bytes.reduce((a, b) => a + b, 0) & 255;

function check(ok: boolean): asserts ok {
  if (!ok) throw new Error("Invalid or unexpected PN532 response.");
}

// The only commands sent are reader setup, identity check, Type A inventory
// and RF field off. No card data is read or written beyond anti-collision.
async function command(
  io: Pn532Transport,
  signal: AbortSignal,
  code: number,
  ...args: number[]
): Promise<number[]> {
  const data = [0xd4, code, ...args];
  const len = data.length;
  signal.throwIfAborted();
  await io.write(
    Uint8Array.of(0, 0, 0xff, len, -len, ...data, -sum(data), 0),
    signal,
  );

  // Strictly one ACK + one normal response per request. Chunks can split
  // anywhere, including inside the ACK, or contain both frames together.
  const bytes: number[] = [];
  for (;;) {
    signal.throwIfAborted();
    const chunk = await io.read(signal);
    signal.throwIfAborted();
    check(
      chunk instanceof Uint8Array &&
        chunk.length > 0 &&
        bytes.length + chunk.length <= 268,
    );
    bytes.push(...chunk);
    if (bytes.length < ACK.length) continue;
    check(ACK.every((b, i) => bytes[i] === b));
    if (bytes.length < 11) continue;
    const n = bytes[9];
    check(bytes[6] === 0 && bytes[7] === 0 && bytes[8] === 0xff);
    check(n >= 2 && n < 255 && ((n + bytes[10]) & 255) === 0);
    if (bytes.length < n + 13) continue;
    check(bytes.length === n + 13 && bytes[n + 12] === 0);
    check(bytes[11] === 0xd5 && bytes[12] === code + 1);
    check(sum(bytes.slice(11, -1)) === 0);
    return bytes.slice(13, -2);
  }
}

// Only a complete zero-target packet means empty. Multiple targets are
// inconclusive: neither select an arbitrary cartridge nor count a removal.
function identify(data: number[]): string | null | undefined {
  const count = data[0];
  check(count === 0 || count === 1 || count === 2);
  let at = 1;
  let uid = "";
  for (let target = 1; target <= count; target++) {
    check(data[at] === target);
    const sak = data[at + 3];
    const length = data[at + 4];
    check(length === 4 || length === 7 || length === 10);
    at += 5;
    check(at + length <= data.length);
    uid = data
      .slice(at, at + length)
      .map((b) => b.toString(16).padStart(2, "0"))
      .join("")
      .toUpperCase();
    at += length;
    if (sak & 0x20) {
      const ats = data[at]; // The ATS length includes its own byte.
      check(ats >= 1 && at + ats <= data.length);
      at += ats;
    }
  }
  check(at === data.length);
  return count === 0 ? null : count === 1 ? uid : undefined;
}

export class Pn532Reader {
  private port?: Pn532Transport;
  private active?: AbortController;
  private readonly presence: TagPresence;

  constructor(emit: (event: TagEvent) => void) {
    this.presence = new TagPresence(emit);
  }

  get connected() {
    return this.port !== undefined;
  }

  // Last confirmed cartridge. Treat as stale when disconnected.
  get current() {
    return this.presence.current;
  }

  get linkable() {
    return this.connected && this.presence.linkable;
  }

  disconnect() {
    const operation = this.active;
    this.active = undefined;
    this.port = undefined;
    this.presence.disconnect();
    operation?.abort(new Error("PN532 disconnected."));
  }

  // Reuse the reader with a fresh transport to avoid replaying an insertion.
  async connect(io: Pn532Transport): Promise<void> {
    if (this.port) throw new Error("PN532 is already connected.");
    await this.run(2000, async (signal) => {
      await io.write(Uint8Array.of(0x55), signal);
      await sleep(10, undefined, { signal });
      check((await command(io, signal, 0x14, 1)).length === 0);
      const fw = await command(io, signal, 0x02);
      check(fw.length === 4 && fw[0] === 0x32 && (fw[3] & 1) !== 0);
      // Keep default ATR/PSL values. Bound passive activation to one attempt.
      check((await command(io, signal, 0x32, 5, 0xff, 1, 0)).length === 0);
      signal.throwIfAborted();
      this.port = io;
    });
  }

  // Schedule sequentially from the owner, typically every 150–250 ms.
  async poll(): Promise<void> {
    const io = this.port;
    if (!io) throw new Error("PN532 is disconnected.");
    await this.run(800, async (signal) => {
      const data = await command(io, signal, 0x4a, 2, 0);
      // Drop the field so halted cards reset between inventory rounds.
      check((await command(io, signal, 0x32, 1, 0)).length === 0);
      const uid = identify(data);
      signal.throwIfAborted();
      if (uid === undefined) this.presence.disconnect();
      else this.presence.sample(uid);
    });
  }

  private async run(ms: number, op: (signal: AbortSignal) => Promise<void>) {
    if (this.active) throw new Error("PN532 is busy.");
    const current = new AbortController();
    const { signal } = current;
    this.active = current;
    const timeout = setTimeout(
      () => current.abort(new Error("PN532 timeout.")),
      ms,
    );
    const cancelled = new Promise<never>((_, reject) => {
      signal.addEventListener("abort", () => reject(signal.reason), {
        once: true,
      });
    });
    try {
      await Promise.race([cancelled, op(signal)]);
    } catch (error) {
      if (this.active === current) this.disconnect();
      throw error;
    } finally {
      clearTimeout(timeout);
      if (this.active === current) this.active = undefined;
    }
  }
}
