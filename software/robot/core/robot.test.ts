import test from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { Robot } from "./robot";
import { createSimulatedHardware } from "./drivers";
import { ConfigStore, defaults } from "./persistence";
import { createFakeProviders } from "./providers";
const wait = (ms: number) => new Promise((r) => setTimeout(r, ms));
function make() {
  return new Robot(defaults(), () => {}, createFakeProviders(5));
}

test("conversation traverses all states and returns idle", async () => {
  const r = make();
  const states: string[] = [];
  r.on("snapshot", (s) => states.push(s.state));
  try {
    r.command({ type: "utterance", text: "Hello" });
    await wait(90);
    assert.equal(r.snapshot().state, "idle");
    assert.deepEqual(
      [...new Set(states)],
      ["listening", "thinking", "speaking", "idle"],
    );
    assert.ok(r.snapshot().reply);
  } finally {
    r.close();
  }
});
test("mute interrupts delayed provider completion and does not revive on unmute", async () => {
  const r = make();
  try {
    r.command({ type: "utterance", text: "Hello" });
    await wait(7);
    r.command({ type: "mute", muted: true });
    await wait(60);
    assert.equal(r.snapshot().state, "muted");
    assert.equal(r.snapshot().devices.speaker.playing, false);
    assert.equal(r.snapshot().reply, "");
    r.command({ type: "mute", muted: false });
    await wait(30);
    assert.equal(r.snapshot().state, "idle");
    assert.equal(r.snapshot().reply, "");
  } finally {
    r.close();
  }
});
test("cartridge replacement cancels old interaction and mode timers", async () => {
  const r = make();
  try {
    r.command({ type: "insert", id: "focus" });
    r.command({ type: "focus", running: true });
    assert.ok(r.snapshot().focusEndsAt);
    r.command({ type: "utterance", text: "Hello" });
    r.command({ type: "insert", id: "music" });
    await wait(70);
    assert.equal(r.snapshot().focusEndsAt, null);
    assert.equal(r.snapshot().reply, "");
    assert.equal(r.snapshot().devices.screen.mood, "music");
    r.command({ type: "music", playing: true });
    assert.equal(r.snapshot().musicPlaying, true);
    r.command({ type: "mute", muted: true });
    assert.equal(r.snapshot().musicPlaying, false);
  } finally {
    r.close();
  }
});
test("driver boundaries and camera privacy are enforced", () => {
  const r = make();
  try {
    assert.throws(() => r.command({ type: "move", pan: 91, tilt: 0 }));
    assert.throws(() => r.command({ type: "move", pan: 0, tilt: NaN }));
    assert.throws(() => r.saveSettings({ ledBrightness: 0.21 }));
    assert.throws(() =>
      r.command({ type: "recognize", identity: "Synthetic Jason" }),
    );
    r.command({ type: "camera", enabled: true });
    r.command({ type: "recognize", identity: "Synthetic Jason" });
    assert.equal(r.snapshot().devices.camera.identity, "Synthetic Jason");
    r.command({ type: "camera", enabled: false });
    assert.equal(r.snapshot().devices.camera.identity, null);
  } finally {
    r.close();
  }
});
test("hub disconnect stops work and reconnect does not restart speech", async () => {
  const r = make();
  try {
    r.command({ type: "utterance", text: "hello" });
    r.command({ type: "hub", connected: false });
    assert.throws(() => r.command({ type: "utterance", text: "hello" }));
    await wait(60);
    assert.equal(r.snapshot().state, "idle");
    assert.equal(r.snapshot().devices.mic.connected, false);
    r.command({ type: "hub", connected: true });
    assert.equal(r.snapshot().reply, "");
  } finally {
    r.close();
  }
});
test("cartridges and settings survive restart; duplicate tags fail; corrupt file is preserved", () => {
  const dir = mkdtempSync(join(tmpdir(), "robot-test-"));
  const store = new ConfigStore(dir);
  try {
    const r = new Robot(
      store.load(),
      (c) => store.save(c),
      createFakeProviders(1),
    );
    r.saveCartridge({
      name: "Evening",
      tag: "evening",
      mode: "companion",
      instructions: "Speak softly.",
      focusMinutes: 20,
    });
    r.saveSettings({ name: "Birch" });
    assert.throws(() =>
      r.saveCartridge({
        name: "Duplicate",
        tag: "evening",
        mode: "companion",
        instructions: "",
        focusMinutes: 20,
      }),
    );
    r.close();
    const next = new Robot(store.load());
    assert.equal(next.snapshot().settings.name, "Birch");
    assert.equal(next.snapshot().cartridges.length, 4);
    assert.equal(next.snapshot().state, "idle");
    next.close();
    writeFileSync(store.file, "broken");
    assert.throws(() => store.load(), /not been overwritten/);
    assert.equal(readFileSync(store.file, "utf8"), "broken");
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});
test("failed persistence never changes live configuration", () => {
  const r = new Robot(defaults(), () => {
    throw new Error("Disk full");
  });
  try {
    assert.throws(() => r.saveSettings({ name: "Lost" }));
    assert.equal(r.snapshot().settings.name, "Wooden Robot");
  } finally {
    r.close();
  }
});

test("hardware observations and UI insertion share the same core path", () => {
  const hardware = createSimulatedHardware();
  const r = new Robot(defaults(), () => {}, createFakeProviders(1), hardware);
  try {
    hardware.emitInput({ type: "tag", tag: "demo-focus" });
    assert.equal(r.snapshot().activeCartridge, "focus");
    hardware.emitInput({ type: "direction", degrees: 45 });
    assert.equal(r.snapshot().devices.mic.direction, 45);
    hardware.emitInput({ type: "hardware-mute", muted: true });
    assert.equal(r.snapshot().state, "muted");
    assert.throws(() => r.command({ type: "mute", muted: false }));
    assert.throws(() => r.command({ type: "utterance", text: "hello" }));
    hardware.emitInput({ type: "hardware-mute", muted: false });
    assert.equal(r.snapshot().state, "idle");
    hardware.emitInput({ type: "tag", tag: "unknown" });
    assert.equal(r.snapshot().activeCartridge, null);
    assert.equal(r.snapshot().devices.nfc.tag, "unknown");
  } finally {
    r.close();
  }
});
test("disconnecting the hub stops music and blocks restart", () => {
  const r = make();
  try {
    r.command({ type: "insert", id: "music" });
    r.command({ type: "music", playing: true });
    r.command({ type: "hub", connected: false });
    assert.equal(r.snapshot().musicPlaying, false);
    assert.throws(() => r.command({ type: "music", playing: true }));
  } finally {
    r.close();
  }
});
test("editing the active cartridge cancels stale provider output", async () => {
  const r = make();
  try {
    r.command({ type: "insert", id: "companion" });
    r.command({ type: "utterance", text: "old" });
    r.saveCartridge({ ...r.snapshot().cartridges[0], instructions: "new" });
    await wait(70);
    assert.equal(r.snapshot().reply, "");
    assert.equal(r.snapshot().state, "idle");
  } finally {
    r.close();
  }
});

test("music demo drives speaker and face, and a new utterance stops the demo", () => {
  const r = make();
  try {
    r.command({ type: "insert", id: "music" });
    r.command({ type: "music", playing: true });
    assert.equal(r.snapshot().devices.speaker.playing, true);
    assert.equal(r.snapshot().state, "speaking");
    r.command({ type: "utterance", text: "pause the demo" });
    assert.equal(r.snapshot().musicPlaying, false);
    assert.equal(r.snapshot().devices.speaker.playing, false);
  } finally {
    r.close();
  }
});

test("screen defaults upright, migrates old config and persists configurable rotation", () => {
  const dir = mkdtempSync(join(tmpdir(), "robot-rotation-"));
  const store = new ConfigStore(dir);
  try {
    const old = defaults();
    const { screenRotation: unused, ...settingsWithoutRotation } = old.settings;
    writeFileSync(
      store.file,
      JSON.stringify({ ...old, settings: settingsWithoutRotation }),
    );
    const r = new Robot(store.load(), (config) => store.save(config));
    assert.equal(r.snapshot().devices.screen.rotation, 0);
    assert.equal(r.snapshot().settings.screenRotation, 0);
    r.saveSettings({ screenRotation: 180 });
    assert.equal(r.snapshot().devices.screen.rotation, 180);
    assert.equal(store.load().settings.screenRotation, 180);
    assert.throws(() => r.saveSettings({ screenRotation: 90 }));
    assert.throws(() => r.saveSettings({ screenRotation: "180" }));
    assert.throws(() => r.saveSettings({ screenRotation: null }));
    assert.equal(r.snapshot().devices.screen.rotation, 180);
    r.close();
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});
