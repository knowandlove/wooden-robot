import test from "node:test";
import assert from "node:assert/strict";
import { EventEmitter } from "node:events";
import { PassThrough } from "node:stream";
import { type ChildProcess, type spawn } from "node:child_process";
import { decodeYogaMessage, YogaObserver } from "../lib/yoga-observer";
import { issueAccess, revokeAccess } from "../lib/local-access";

// All worker launches below are synthetic child-process doubles.
process.env.HOST = "127.0.0.1";
process.env.ROBOT_YOGA_LAB = "1";

const capabilities = JSON.stringify({
  type: "capabilities",
  version: 1,
  presence: { available: true, access: "Allowed" },
  accelerometer: {
    available: true,
    minimumReportIntervalMs: 5,
    currentReportIntervalMs: 100,
    shakenSubscribed: false,
  },
  lighting: { available: false },
});
const snapshot = (overrides = {}) =>
  JSON.stringify({
    type: "snapshot",
    version: 1,
    presence: {
      state: "Present",
      distanceMm: null,
      ageMs: 5000,
      stale: true,
      reason: "stale-reading",
    },
    accelerometer: { x: 0, y: 0, z: 1, stale: false },
    shaken: { count: 10 },
    ...overrides,
  });
test("only supported fields survive; unknown distance and unavailable taps stay null", () => {
  const initial = decodeYogaMessage(capabilities, { running: true });
  const actual = decodeYogaMessage(snapshot(), initial);
  assert.equal(actual.reading?.presence, "Present");
  assert.equal(actual.reading?.presenceStale, true);
  assert.equal(actual.reading?.distanceMm, null);
  assert.equal(actual.reading?.shakeCount, null);
  assert.equal(actual.capabilities?.lighting.available, false);
  const denied = decodeYogaMessage(
    snapshot({
      presence: {
        state: "Present",
        distanceMm: 55,
        stale: false,
        reason: "access-denied",
      },
      accelerometer: { x: 1, y: 2, z: 3, stale: true },
    }),
    initial,
  );
  assert.equal(denied.reading?.presence, "Unknown");
  assert.equal(denied.reading?.distanceMm, null);
  assert.equal(denied.reading?.acceleration, null);
  assert.throws(() => decodeYogaMessage(snapshot(), { running: true }));
  assert.throws(() =>
    decodeYogaMessage('{"type":"other","version":1}', initial),
  );
});

test(
  "worker requires explicit launch approval and pairs its lease to one browser",
  { skip: process.platform !== "win32" },
  () => {
    process.env.ROBOT_LOCAL_TOKEN = "synthetic-yoga-test-token";
    const cookie = issueAccess();
    const other = issueAccess();
    let now = Date.now();
    let killed = false;
    let calls = 0;
    const child = new EventEmitter() as ChildProcess;
    child.stdout = new PassThrough();
    child.kill = () => {
      killed = true;
      return true;
    };
    const fake = ((
      _exe: string,
      args: string[],
      options: { stdio: string[]; env: Record<string, string> },
    ) => {
      calls++;
      assert.equal(args.includes("Bypass"), false);
      assert.equal(args[args.indexOf("-ExecutionPolicy") + 1], "RemoteSigned");
      assert.deepEqual(options.stdio, ["ignore", "pipe", "ignore"]);
      assert.equal(options.env.OPENAI_API_KEY, undefined);
      return child;
    }) as unknown as typeof spawn;
    const observer = new YogaObserver(fake, () => now);
    try {
      delete process.env.ROBOT_YOGA_ALLOW_LOCAL_SCRIPT;
      assert.throws(() => observer.start(cookie), /disabled/);
      assert.equal(calls, 0);
      process.env.ROBOT_YOGA_ALLOW_LOCAL_SCRIPT = "1";
      observer.start(cookie);
      child.stdout.emit("data", capabilities + "\n" + snapshot() + "\n");
      assert.ok(observer.get(cookie).reading);
      assert.throws(() => observer.get(other), /another|Another/);
      now += 5_001;
      observer.checkLease();
      assert.equal(killed, true);
      assert.deepEqual(observer.get(cookie), { running: false });
    } finally {
      observer.stopInternal();
      delete process.env.ROBOT_YOGA_ALLOW_LOCAL_SCRIPT;
      delete process.env.ROBOT_LOCAL_TOKEN;
    }
  },
);

test(
  "pairing revocation and five minute cap clear all retained readings",
  { skip: process.platform !== "win32" },
  () => {
    process.env.ROBOT_LOCAL_TOKEN = "synthetic-yoga-test-token";
    process.env.ROBOT_YOGA_ALLOW_LOCAL_SCRIPT = "1";
    let now = Date.now();
    const children: ChildProcess[] = [];
    const fake = (() => {
      const child = new EventEmitter() as ChildProcess;
      child.stdout = new PassThrough();
      child.kill = () => true;
      children.push(child);
      return child;
    }) as unknown as typeof spawn;
    const observer = new YogaObserver(fake, () => now);
    try {
      let cookie = issueAccess();
      observer.start(cookie);
      revokeAccess(cookie);
      observer.checkLease();
      cookie = issueAccess();
      assert.deepEqual(observer.get(cookie), { running: false });
      observer.start(cookie);
      for (let i = 0; i < 299; i++) {
        now += 1000;
        children.at(-1)!.stdout!.emit("data", capabilities + "\n");
        observer.get(cookie);
      }
      now += 1001;
      assert.deepEqual(observer.get(cookie), { running: false });
    } finally {
      observer.stopInternal();
      delete process.env.ROBOT_LOCAL_TOKEN;
      delete process.env.ROBOT_YOGA_ALLOW_LOCAL_SCRIPT;
    }
  },
);
