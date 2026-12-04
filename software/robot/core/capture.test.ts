import test from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { tmpdir } from "node:os";
import { CaptureRegistry } from "./capture";
const report = (
  clientId: string,
  sequence: number,
  state: "off" | "requesting" | "live",
) => ({
  clientId,
  sequence,
  state,
  ready: state === "live",
  inputLevel: 0.2,
  outputLevel: 0.3,
});
test("capture covers setup, independent clients, stale uncertainty and reordered releases", () => {
  let now = 10000;
  const capture = new CaptureRegistry(undefined, () => now);
  capture.report(report("one", 1, "requesting"));
  assert.equal(capture.status().capture, "requesting");
  capture.report(report("one", 2, "live"));
  capture.report(report("two", 1, "off"));
  assert.equal(capture.status().capture, "live");
  now += 5000;
  assert.equal(capture.status().capture, "unknown");
  assert.equal(capture.isLive("one"), false);
  capture.report(report("one", 4, "off"));
  capture.report(report("one", 3, "live"));
  assert.equal(capture.status().capture, "off");
  assert.throws(() => capture.report(report("one", 5, "live")), /ended/);
});
test("late setup cannot reopen a canceled attempt; capture requires registration", () => {
  const capture = new CaptureRegistry();
  capture.report(report("late", 2, "off"));
  capture.report(report("late", 1, "requesting"));
  assert.equal(capture.status().capture, "off");
  assert.throws(() => capture.report(report("new", 2, "live")), /Register/);
  assert.throws(
    () =>
      capture.report({ ...report("bad", 1, "requesting"), inputLevel: NaN }),
    /Invalid/,
  );
});
test("core restart preserves unresolved capture as unknown until its owner reports", () => {
  const dir = mkdtempSync(join(tmpdir(), "robot-capture-"));
  try {
    const file = join(dir, "capture.json");
    const before = new CaptureRegistry(file);
    before.report(report("one", 1, "requesting"));
    before.report(report("one", 2, "live"));
    const after = new CaptureRegistry(file);
    assert.equal(after.status().capture, "unknown");
    after.report(report("other", 1, "off"));
    assert.equal(after.status().capture, "unknown");
    after.report(report("one", 3, "off"));
    assert.equal(after.status().capture, "off");
    assert.equal(new CaptureRegistry(file).status().capture, "off");
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});
test("a damaged capture ledger stays unknown and is preserved for diagnosis", () => {
  const dir = mkdtempSync(join(tmpdir(), "robot-capture-"));
  try {
    const file = join(dir, "capture.json");
    writeFileSync(file, "invalid-ledger");
    const capture = new CaptureRegistry(file);
    assert.equal(capture.status().capture, "unknown");
    assert.equal(capture.isLive("one"), false);
    assert.throws(() => capture.clearStale(true), /damaged/);
    assert.throws(
      () => capture.report(report("one", 1, "requesting")),
      /unavailable/,
    );
    assert.equal(readFileSync(file, "utf8"), "invalid-ledger");
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});
test("owner recovery requires confirmation, rejects fresh captures, and survives restart", () => {
  let now = 10000;
  const dir = mkdtempSync(join(tmpdir(), "robot-capture-reset-"));
  try {
    const file = join(dir, "capture.json");
    const capture = new CaptureRegistry(file, () => now);
    capture.report(report("old", 1, "requesting"));
    assert.throws(() => capture.clearStale(false), /Confirm/);
    assert.throws(() => capture.clearStale(true), /still reporting/);
    capture.report(report("old", 2, "live"));
    assert.throws(() => capture.clearStale(true), /still reporting/);
    now += 5000;
    capture.report(report("new", 1, "requesting"));
    assert.throws(() => capture.clearStale(true), /still reporting/);
    assert.equal(capture.status().capture, "unknown");
    capture.report(report("new", 2, "off"));
    assert.equal(capture.clearStale(true).capture, "off");
    assert.equal(capture.status().ownerClearedAt, now);
    const restarted = new CaptureRegistry(file, () => now);
    assert.equal(restarted.status().capture, "off");
    assert.equal(restarted.status().ownerClearedAt, now);
    assert.throws(() => restarted.report(report("old", 3, "live")), /cleared/);
    assert.throws(
      () => restarted.report(report("old", 1, "requesting")),
      /cleared/,
    );
    assert.equal(restarted.report(report("old", 4, "off")).capture, "off");
    restarted.report(report("fresh", 1, "requesting"));
    assert.equal(restarted.report(report("fresh", 2, "live")).capture, "live");
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});
