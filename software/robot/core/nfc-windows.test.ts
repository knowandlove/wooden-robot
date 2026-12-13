import test from "node:test";
import assert from "node:assert/strict";
import { EventEmitter } from "node:events";
import { PassThrough } from "node:stream";
import { setTimeout as sleep } from "node:timers/promises";
import { startWindowsNfc } from "./nfc-windows";

const id = String.raw`USB\VID_10C4&PID_EA60\A1234567`;
const reader = { id, port: "COM5", ok: true };
const motor = {
  id: String.raw`USB\VID_1A86&PID_7523\OTHER`,
  port: "COM4",
  ok: true,
};

// Emulate the child process and actual PN532 bytes. Never invoke Windows,
// launch a subprocess, or open a port, even when tests run on the Yoga.
class FakeBridge extends EventEmitter {
  stdin = new PassThrough();
  stdout = new PassThrough();
  commands: string[] = [];
  killed = 0;
  scans = 0;
  response = "";
  constructor(
    readonly map = [motor, reader],
    readonly opened = map,
  ) {
    super();
    this.stdin.on("data", (b: Buffer) => {
      const cmd = b.toString().trimEnd();
      this.commands.push(cmd);
      queueMicrotask(() => {
        if (this.killed) return;
        const reply = this.handle(cmd);
        if (reply !== undefined) {
          this.stdout.write(reply.slice(0, 3));
          this.stdout.write(reply.slice(3) + "\r\n");
        }
      });
    });
  }
  handle(cmd: string): string | undefined {
    if (cmd === "MAP") return JSON.stringify(this.map);
    if (cmd.startsWith("COM")) return JSON.stringify(this.opened);
    if (cmd === "DRAIN") return "OK";
    if (cmd === "R") return this.response;
    if (!cmd.startsWith("W ")) return "ERR";
    const b = Buffer.from(cmd.slice(2), "base64");
    if (b.length === 1) return b[0] === 0x55 ? "OK" : "ERR";
    const code = b[6];
    if (code === 0x4a) this.scans++;
    const payload =
      code === 2
        ? [0x32, 1, 6, 7]
        : code === 0x4a
          ? [1, 1, 0, 4, 0, 4, 0xaa, 0xbb, 0xcc, 0xdd]
          : [];
    const data = [0xd5, code + 1, ...payload];
    const sum = data.reduce((x, y) => x + y, 0);
    this.response = Buffer.from([
      0,
      0,
      255,
      0,
      255,
      0,
      0,
      0,
      255,
      data.length,
      -data.length,
      ...data,
      -sum,
      0,
    ]).toString("base64");
    return "OK";
  }
  kill() {
    this.killed++;
    queueMicrotask(() => this.emit("close"));
    return true;
  }
}

type Runtime = NonNullable<Parameters<typeof startWindowsNfc>[4]>;
function run(
  bridge: FakeBridge,
  options: Partial<Runtime> = {},
  deviceId = id,
) {
  const events: (string | null)[] = [];
  let launches = 0;
  const stop = startWindowsNfc(
    deviceId,
    ({ tag }) => events.push(tag),
    (status) => events.push(status),
    () => {},
    {
      platform: "win32",
      startupMs: 500,
      retryMs: 5000,
      pollMs: 4,
      launch: () => {
        launches++;
        return bridge;
      },
      ...options,
    },
  );
  return { events, stop, launches: () => launches };
}
async function until(done: () => boolean) {
  for (let i = 0; i < 300; i++) {
    if (done()) return;
    await sleep(5);
  }
  assert.fail("Timed out waiting for simulated NFC event");
}

test("disabled unless Windows and one full, serial-bearing CP2102 ID are configured", () => {
  for (const bad of [
    "",
    "COM5",
    "*",
    id + "\n",
    id + ";exit",
    id.replace("A1234567", "6&007&0&1"),
    motor.id,
    id.replace("EA60", "EA61"),
    id.replace("A1234567", "*"),
    id.replace("USB", "BTH"),
  ]) {
    const session = run(new FakeBridge(), {}, bad);
    assert.equal(session.launches(), 0);
    assert.deepEqual(session.events, ["offline"]);
    session.stop();
  }
  const mac = run(new FakeBridge(), { platform: "darwin" });
  assert.equal(mac.launches(), 0);
  mac.stop();
});

test("no command to a port if absent, ambiguous, mismatched, unavailable, or colliding", async () => {
  for (const ports of [
    [],
    [motor],
    [{ ...reader, id: id + "B" }],
    [{ ...reader, ok: false }],
    [{ ...reader, port: "COM0" }],
    [{ ...reader, port: "COM5\nCOM4" }],
    [reader, reader],
    [reader, { ...reader, port: "COM3", id: id + "B" }],
    [reader, { ...motor, port: "com5" }],
  ]) {
    const b = new FakeBridge(ports);
    const session = run(b);
    try {
      await until(() => b.killed > 0);
      assert.deepEqual(b.commands, ["MAP"]);
      assert.deepEqual(session.events, ["connecting", "offline"]);
    } finally {
      session.stop();
    }
  }
});

test("an ID or COM reassignment while opening aborts before drain or any bytes", async () => {
  for (const second of [
    [motor],
    [{ ...reader, port: "COM6" }],
    [{ ...reader, id: id + "X" }],
  ]) {
    const b = new FakeBridge([motor, reader], second);
    const session = run(b);
    try {
      await until(() => b.killed > 0);
      assert.deepEqual(b.commands, ["MAP", "COM5"]);
      assert.deepEqual(session.events, ["connecting", "offline"]);
    } finally {
      session.stop();
    }
  }
});

test("only the verified adapter, ready before first tag, reconnect follows serial and re-confirms same UID", async () => {
  const first = new FakeBridge(),
    second = new FakeBridge([{ ...reader, port: "COM23" }, motor]);
  let n = 0;
  const s = run(
    first,
    { retryMs: 8, launch: () => (++n === 1 ? first : second) },
    id.toLowerCase(),
  );
  try {
    await until(() => s.events.includes("AABBCCDD"));
    assert.deepEqual(first.commands.slice(0, 4), [
      "MAP",
      "COM5",
      "DRAIN",
      "W VQ==",
    ]);
    assert.equal(first.commands.includes("COM4"), false);
    assert.ok(first.scans >= 2);
    first.stdout.emit("error", new Error("sensitive diagnostic"));
    assert.deepEqual(s.events, ["connecting", "online", "AABBCCDD", "offline"]);
    await until(() => s.events.length >= 7);
    assert.deepEqual(second.commands.slice(0, 3), ["MAP", "COM23", "DRAIN"]);
    assert.deepEqual(s.events.slice(4), ["connecting", "online", "AABBCCDD"]);
    s.stop();
    s.stop();
    await sleep(20);
    assert.equal(n, 2);
    assert.equal(first.killed, 1);
    assert.equal(second.killed, 1);
    assert.equal(s.events.at(-1), "offline");
  } finally {
    s.stop();
  }
});

test("a failed post-tag read goes offline without faking a blank scan", async () => {
  const b = new FakeBridge();
  const reply = b.handle.bind(b);
  b.handle = (cmd) =>
    cmd === "R" && b.scans >= 3 ? "NOT a valid reply" : reply(cmd);
  const s = run(b);
  try {
    await until(() => b.killed > 0);
    assert.deepEqual(s.events, ["connecting", "online", "AABBCCDD", "offline"]);
  } finally {
    s.stop();
  }
});

test("bounded replies, blocked startup and a missing helper all fail offline", async () => {
  for (const fault of [undefined, "x".repeat(16385), "{}\n{}", "null"]) {
    const b = new FakeBridge();
    b.handle = () => fault;
    const s = run(b, { startupMs: 15 });
    try {
      await until(() => b.killed > 0);
      assert.deepEqual(s.events, ["connecting", "offline"]);
    } finally {
      s.stop();
    }
  }
  const missing = run(new FakeBridge(), {
    launch: () => {
      throw new Error("private");
    },
  });
  assert.deepEqual(missing.events, ["connecting", "offline"]);
  missing.stop();
});

test("shutdown cancels a blocked read, ignores stale data and cannot respawn", async () => {
  const b = new FakeBridge();
  const reply = b.handle.bind(b);
  b.handle = (cmd) => (cmd === "R" && b.scans === 1 ? undefined : reply(cmd));
  const s = run(b, { retryMs: 2 });
  try {
    await until(() => b.scans === 1);
    s.stop();
    b.stdout.write("late\n");
    await sleep(20);
    assert.equal(s.launches(), 1);
    assert.deepEqual(s.events, ["connecting", "online", "offline"]);
    assert.equal(b.killed, 1);
  } finally {
    s.stop();
  }
});
