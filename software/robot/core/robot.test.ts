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

test("reader polls never restart focus, stop music, or interrupt conversation", () => {
  const r = make();
  const scan = (tag: string | null) =>
    r.handleHardwareInput({ type: "tag", tag });
  try {
    for (const tag of [
      null,
      "unknown",
      "demo-companion",
      "demo-focus",
      "demo-music",
    ]) {
      scan(tag);
      if (tag === "demo-focus") r.command({ type: "focus", running: true });
      else if (tag === "demo-music")
        r.command({ type: "music", playing: true });
      else r.command({ type: "utterance", text: "Continue this thought" });
      const before = r.snapshot();
      scan(tag);
      scan(tag);
      assert.deepEqual(r.snapshot(), before);
    }
    const music = r.snapshot();
    assert.deepEqual(r.command({ type: "insert", id: "music" }), music);
  } finally {
    r.close();
  }
});

test("swaps, unrecognized tags and ejection clear the previous interaction", async () => {
  const r = make();
  try {
    r.command({ type: "insert", id: "focus" });
    r.command({ type: "focus", running: true });
    const ended = new Promise<void>((resolve) => {
      r.on("snapshot", (s) => {
        if (s.state === "idle" && s.reply) resolve();
      });
    });
    r.command({ type: "utterance", text: "Focus only" });
    await ended;
    assert.ok(r.snapshot().reply);
    const music = r.command({ type: "insert", id: "music" });
    assert.equal(music.transcript, "");
    assert.equal(music.reply, "");
    assert.equal(music.focusEndsAt, null);
    r.command({ type: "music", playing: true });
    r.handleHardwareInput({ type: "tag", tag: "unassigned" });
    const unknown = r.snapshot();
    assert.equal(unknown.activeCartridge, null);
    assert.equal(unknown.devices.nfc.tag, "unassigned");
    assert.equal(unknown.musicPlaying, false);
    assert.equal(unknown.devices.speaker.playing, false);
    assert.equal(unknown.devices.screen.mood, "companion");
    r.command({ type: "utterance", text: "In flight" });
    const empty = r.command({ type: "eject" });
    assert.equal(empty.transcript, "");
    assert.equal(empty.state, "idle");
    assert.equal(empty.devices.mic.capturing, false);
    assert.equal(empty.devices.nfc.tag, null);
    await wait(60);
    assert.deepEqual(r.snapshot(), empty);
  } finally {
    r.close();
  }
});

test("4, 7 and 10 byte UIDs match across formats without folding symbolic tags", () => {
  const r = make();
  const [base] = r.snapshot().cartridges;
  try {
    for (const [tag, compact] of [
      ["00:aa:bb:cc", "00AABBCC"],
      ["04-ad-00-12-e3-a4-0f", "04AD0012E3A40F"],
      ["01 02 03 04 05 06 07 08 09 0a", "0102030405060708090A"],
    ]) {
      r.saveCartridge({ ...base, tag });
      r.handleHardwareInput({ type: "tag", tag: compact });
      const bound = r.snapshot();
      assert.equal(bound.activeCartridge, base.id);
      assert.equal(bound.devices.nfc.tag, compact);
      assert.equal(bound.cartridges[0].tag, compact);
      r.handleHardwareInput({ type: "tag", tag });
      assert.deepEqual(r.snapshot(), bound);
      assert.throws(
        () =>
          r.saveCartridge({ ...base, id: "copy", tag: compact.toLowerCase() }),
        /already assigned/,
      );
    }
    r.saveCartridge({ ...base, tag: "MiX-demo" });
    r.handleHardwareInput({ type: "tag", tag: "mix-demo" });
    assert.equal(r.snapshot().activeCartridge, null);
    r.handleHardwareInput({ type: "tag", tag: "MiX-demo" });
    assert.equal(r.snapshot().activeCartridge, base.id);
  } finally {
    r.close();
  }
});

test("a tag stays in the slot when a binding changes, is deleted or is restored", () => {
  const r = make();
  const [, focus, music] = r.snapshot().cartridges;
  try {
    r.handleHardwareInput({ type: "tag", tag: "DEADBEEF" });
    const assigned = r.saveCartridge({ ...focus, tag: "de:ad:be:ef" });
    assert.equal(assigned.activeCartridge, focus.id);
    const timer = r.command({ type: "focus", running: true }).focusEndsAt;
    assert.ok(timer);
    r.saveCartridge({ ...focus, tag: "deadbeef" });
    r.saveCartridge({ ...music, name: "Record player" });
    assert.equal(r.snapshot().focusEndsAt, timer);
    const changed = r.saveCartridge({ ...focus, tag: "11223344" });
    assert.equal(changed.activeCartridge, null);
    assert.equal(changed.devices.nfc.tag, "DEADBEEF");
    assert.equal(changed.focusEndsAt, null);
    assert.equal(changed.devices.screen.mood, "companion");
    r.saveCartridge({ ...music, tag: "DEADBEEF" });
    r.command({ type: "music", playing: true });
    const removed = r.deleteCartridge(music.id);
    assert.equal(removed.activeCartridge, null);
    assert.equal(removed.devices.nfc.tag, "DEADBEEF");
    assert.equal(removed.musicPlaying, false);
    assert.equal(removed.devices.speaker.playing, false);
    const restored = r.saveCartridge({ ...music, tag: "DEADBEEF" });
    assert.equal(restored.activeCartridge, music.id);
    assert.equal(restored.musicPlaying, false);
    assert.equal(r.command({ type: "eject" }).devices.nfc.tag, null);
  } finally {
    r.close();
  }
});

test("failed binding edits leave the current slot and timer intact", () => {
  const r = new Robot(defaults(), () => {
    throw new Error("Disk full");
  });
  try {
    r.command({ type: "insert", id: "focus" });
    const before = r.command({ type: "focus", running: true });
    assert.throws(
      () => r.saveCartridge({ ...before.cartridges[1], tag: "11223344" }),
      /Disk full/,
    );
    assert.throws(() => r.deleteCartridge("focus"), /Disk full/);
    assert.deepEqual(r.snapshot(), before);
  } finally {
    r.close();
  }
});

test("legacy UID formats load canonically and conflicting files stay intact", () => {
  const dir = mkdtempSync(join(tmpdir(), "robot-tags-"));
  const store = new ConfigStore(dir);
  try {
    const config = defaults();
    config.cartridges[0].tag = "a0-b1-c2-d3";
    writeFileSync(store.file, JSON.stringify(config));
    assert.equal(store.load().cartridges[0].tag, "A0B1C2D3");
    config.cartridges[1].tag = "A0B1C2D3";
    const conflict = JSON.stringify(config);
    writeFileSync(store.file, conflict);
    assert.throws(() => store.load(), /not been overwritten/);
    assert.equal(readFileSync(store.file, "utf8"), conflict);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

test("NFC connection status updates once per transition and keeps slot state independent", () => {
  const r = make();
  try {
    r.command({ type: "insert", id: "focus" });
    const timer = r.command({ type: "focus", running: true }).focusEndsAt;
    for (const status of ["connecting", "online", "offline"] as const) {
      const before = r.snapshot().revision;
      r.setNfcStatus(status);
      r.setNfcStatus(status);
      const snapshot = r.snapshot();
      assert.equal(snapshot.devices.nfc.status, status);
      assert.equal(snapshot.revision, before + 1);
      assert.equal(snapshot.focusEndsAt, timer);
    }
  } finally {
    r.close();
  }
});
