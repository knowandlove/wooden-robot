import test from "node:test";
import assert from "node:assert/strict";
import { Pn532Reader, type Pn532Transport } from "./pn532";
import { TagPresence, type TagEvent } from "./tag-presence";

const A = "002E5832";
const B = "04AB12CCDEF001";
const tag = (tag: string | null): TagEvent => ({ type: "tag", tag });
const hex = (s: string) =>
  Uint8Array.from(Buffer.from(s.replaceAll(" ", ""), "hex"));
const ack = "0000ff00ff00";
const empty = hex(ack + "0000ff03fdd54b00e000");
const setup = [
  hex(ack + "0000ff02fed5151600"),
  hex(ack + "0000ff06fad50332010607e800"),
  hex(ack + "0000ff02fed533f800"),
];
const off = setup[2];

function inventory(body: string) {
  const payload = hex("d54b" + body);
  const len = payload.length;
  return Uint8Array.of(
    ...hex(ack + "0000ff"),
    len,
    256 - len,
    ...payload,
    -payload.reduce((s, b) => s + b, 0),
    0,
  );
}

const one = inventory("01 01 0400 08 04 " + A);
const seven = inventory("01 01 4400 00 07 " + B);
const two = inventory("02 01 0400 08 04 " + A + " 02 4400 00 07 " + B);

class Wire implements Pn532Transport {
  written: string[] = [];
  chunks: Uint8Array[] = [...setup];
  async write(bytes: Uint8Array, signal: AbortSignal) {
    signal.throwIfAborted();
    this.written.push(Buffer.from(bytes).toString("hex"));
  }
  async read(signal: AbortSignal): Promise<Uint8Array> {
    signal.throwIfAborted();
    const next = this.chunks.shift();
    if (!next) throw new Error("Unexpected read");
    return next;
  }
}

async function fixture() {
  const events: TagEvent[] = [];
  const reader = new Pn532Reader((event) => events.push(event));
  const wire = new Wire();
  await reader.connect(wire);
  const poll = async (...rows: Uint8Array[]) => {
    for (const row of rows) {
      wire.chunks.push(row, off);
      await reader.poll();
    }
  };
  return { reader, wire, events, poll };
}

test("HSU initialization, bounded retries and exact two-target Type A command", async () => {
  const { wire, events, reader } = await fixture();
  wire.chunks.push(...Array.from(one, (b) => Uint8Array.of(b)), off);
  await reader.poll();
  assert.deepEqual(wire.written, [
    "55",
    "0000ff03fdd414011700",
    "0000ff02fed4022a00",
    "0000ff06fad43205ff0100f500",
    "0000ff04fcd44a0200e000",
    "0000ff04fcd4320100f900",
  ]);
  assert.deepEqual(events, []);
  wire.chunks.push(one, off);
  await reader.poll();
  assert.deepEqual(events, [tag(A)]);
});

test("held, bouncing, ambiguous, swapped and removed cards produce only confirmed changes", async () => {
  const { events, poll, reader } = await fixture();
  await poll(empty, empty, one, empty, one, seven, one);
  assert.deepEqual(events, []);
  await poll(one, one, one, empty, empty, one, seven, two, seven);
  assert.deepEqual(events, [tag(A)]);
  await poll(seven, empty, empty, two, empty, empty);
  assert.deepEqual(events, [tag(A), tag(B)]);
  await poll(empty, empty, empty);
  assert.deepEqual(events, [tag(A), tag(B), tag(null)]);
  assert.equal(reader.current, null);
  assert.equal(reader.connected, true);
});

test("10-byte UID with optional ATS is distinct from card metadata", async () => {
  const { events, poll } = await fixture();
  const uid = "0099AB2301DEADBE00EF";
  const withAts = inventory("01 01 8400 20 0A " + uid + " 03 78 80");
  await poll(withAts, withAts);
  assert.deepEqual(events, [tag(uid)]);
});

test("invalid UID samples interrupt a run without changing the confirmed cartridge", () => {
  const events: TagEvent[] = [];
  const presence = new TagPresence((e) => events.push(e));
  presence.sample(A);
  presence.sample(A);
  for (const bad of [
    "",
    "aabbccdd",
    "----0000",
    "04AB",
    "99123456\n",
    "000000000000",
  ]) {
    presence.sample(null);
    presence.sample(null);
    assert.throws(() => presence.sample(bad));
    presence.sample(null);
    assert.equal(presence.current, A);
    presence.disconnect();
  }
  assert.deepEqual(events, [tag(A)]);
});

test("bad framing, response identity, payload or link loss never simulates removal", async () => {
  const corrupt = (index: number) => {
    const packet = empty.slice();
    packet[index] ^= 1;
    return packet;
  };
  for (const bad of [
    ...[3, 8, 10, 11, 12, 14, 15].map(corrupt),
    hex("0000ffff0000"),
    hex(ack + "0000ff01ff7f8100"),
    new Uint8Array(0),
    new Uint8Array(513),
    empty.subarray(0, 12),
    Uint8Array.of(...empty, ...empty),
    setup[0],
    inventory("00 01"),
    inventory("01 02 0400 08 04 " + A),
    inventory("01 01 0400 08 03 001122"),
    inventory("01 01 0400 08 07 " + A),
    inventory("01 01 0400 20 04 " + A + " 04 55"),
  ]) {
    const { reader, events, poll } = await fixture();
    await poll(one, one, empty, empty);
    await assert.rejects(poll(bad));
    assert.equal(reader.connected, false);
    assert.equal(reader.current, A);
    assert.deepEqual(events, [tag(A)]);
  }
});

test("reconnect requires fresh evidence, without replaying the current UID", async () => {
  const { reader, events, wire, poll } = await fixture();
  await poll(one, one, empty, empty);
  await assert.rejects(reader.poll(), /Unexpected read/);
  await assert.rejects(reader.poll(), /disconnected/);
  wire.chunks.push(...setup);
  await reader.connect(wire);
  await poll(empty, one, one, seven);
  reader.disconnect();
  const other = new Wire();
  await reader.connect(other);
  other.chunks.push(seven, off, seven, off);
  await reader.poll();
  assert.deepEqual(events, [tag(A)]);
  await reader.poll();
  assert.deepEqual(events, [tag(A), tag(B)]);
});

test("reject overlapping reads, retire a stuck stream and discard a late reply", async () => {
  const { reader, events, wire, poll } = await fixture();
  await poll(one);
  let release!: (chunk: Uint8Array) => void;
  let reading!: () => void;
  const waiting = new Promise<void>((resolve) => {
    reading = resolve;
  });
  wire.read = () =>
    new Promise((resolve) => {
      release = resolve;
      reading();
    });
  const stale = reader.poll();
  await waiting;
  await assert.rejects(reader.poll(), /busy/);
  reader.disconnect();
  const replacement = new Wire();
  const connecting = reader.connect(replacement);
  await assert.rejects(stale, /disconnected/);
  await connecting;
  release(one);
  replacement.chunks.push(one, off);
  await reader.poll();
  assert.equal(reader.connected, true);
  assert.deepEqual(events, []);
  assert.equal(wire.written.length, 7);
});

test("deadline aborts silent transport even when it ignores cancellation", async () => {
  const { reader, wire, events } = await fixture();
  let readSignal: AbortSignal | undefined;
  wire.read = (signal) => {
    readSignal = signal;
    return new Promise(() => {});
  };
  await assert.rejects(reader.poll(), /timeout/);
  assert.equal(readSignal?.aborted, true);
  assert.equal(reader.connected, false);
  assert.deepEqual(events, []);
});

test("wrong IC, missing Type A support or bad setup response cannot enter ready state", async () => {
  for (const response of [
    hex(ack + "0000ff06fad50333010607e700"),
    hex(ack + "0000ff06fad50332010606e900"),
    empty,
  ]) {
    const io = new Wire();
    io.chunks[1] = response;
    const reader = new Pn532Reader(() => assert.fail("unexpected tag"));
    await assert.rejects(reader.connect(io), /Invalid/);
    assert.equal(reader.connected, false);
    assert.equal(io.written.length, 3);
  }
});

test("an ambiguous or missed read suspends linking immediately without restarting the activity", async () => {
  const { reader, poll, events } = await fixture();
  await poll(one, one);
  assert.equal(reader.linkable, true);
  for (const miss of [two, empty, seven]) {
    await poll(miss);
    assert.equal(reader.linkable, false);
    await poll(one);
    assert.equal(reader.linkable, false);
    await poll(one);
    assert.equal(reader.linkable, true);
  }
  assert.deepEqual(events, [tag(A)]);
  reader.disconnect();
  assert.equal(reader.linkable, false);
});
