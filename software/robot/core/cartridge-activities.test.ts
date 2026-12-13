import test from "node:test";
import assert from "node:assert/strict";
import { playLoop, TABLE_QUESTIONS } from "../shared/cartridge-activities";

function fakeAudio() {
  let starts = 0,
    closes = 0,
    disconnected = 0;
  const gain = {
    value: 0,
    setValueAtTime() {},
    exponentialRampToValueAtTime() {},
    setTargetAtTime(v: number) {
      this.value = v;
    },
  };
  let start!: () => void;
  let fail!: (e: Error) => void;
  const resumed = new Promise<void>((resolve, reject) => {
    start = resolve;
    fail = reject;
  });
  const ctx = {
    currentTime: 1000,
    state: "running",
    resume: () => resumed,
    createGain: () => ({
      connect() {},
      disconnect() {
        disconnected++;
      },
      gain,
    }),
    createOscillator: () => ({
      frequency: { value: 0 },
      connect() {},
      start() {
        starts++;
      },
      stop() {},
    }),
    close() {
      closes++;
      return Promise.resolve();
    },
  };
  return {
    start,
    fail,
    gain,
    create: () => ctx as unknown as AudioContext,
    counts: () => ({ starts, closes, disconnected }),
  };
}
test("companion starters can advance without repeating", () => {
  assert.ok(TABLE_QUESTIONS.length >= 5);
  assert.equal(new Set(TABLE_QUESTIONS).size, TABLE_QUESTIONS.length);
});
test("play waits for audio and stop immediately disconnects the output once", async () => {
  const f = fakeAudio();
  const seq = playLoop(0.4, f.create);
  try {
    assert.equal(f.counts().starts, 0);
    f.start();
    await seq.ready;
    assert.equal(f.counts().starts, 6);
    seq.setVolume(2);
    assert.equal(f.gain.value, 0.7);
    seq.setVolume(0);
    assert.equal(f.gain.value, 0);
    seq.stop();
    seq.stop();
    assert.deepEqual(f.counts(), { starts: 6, closes: 1, disconnected: 1 });
  } finally {
    seq.stop();
  }
});
test("an ejection while awaiting audio never plays a late note", async () => {
  const f = fakeAudio();
  const seq = playLoop(0.5, f.create);
  seq.stop();
  f.start();
  await seq.ready;
  assert.deepEqual(f.counts(), { starts: 0, closes: 1, disconnected: 1 });
});
test("denied audio releases the graph and permits retry", async () => {
  const f = fakeAudio();
  const seq = playLoop(0.5, f.create);
  f.fail(new Error("denied"));
  await assert.rejects(seq.ready, /denied/);
  assert.deepEqual(f.counts(), { starts: 0, closes: 1, disconnected: 1 });
});
