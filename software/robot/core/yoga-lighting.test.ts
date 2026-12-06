import assert from "node:assert/strict";
import { type ChildProcess, type spawn } from "node:child_process";
import { EventEmitter } from "node:events";
import path from "node:path";
import { PassThrough } from "node:stream";
import { afterEach, beforeEach, describe, test } from "node:test";
import { issueAccess, revokeAccess } from "../lib/local-access";
import {
  decodeLightingStatus,
  isYogaColour,
  YogaLighting,
  type YogaColour,
} from "../lib/yoga-lighting";

// Every process and installed-file check in this file is a synthetic double.
// These tests never launch the native helper or change a physical light.
const nativeStatus = (state = "ready", extra = {}) => ({
  version: 1,
  type: "status",
  state,
  deviceCount: 1,
  lampCount: 24,
  minimumUpdateIntervalMs: 5,
  ...extra,
});

function harness(installed = true) {
  let now = Date.now();
  const children: {
    child: ChildProcess;
    input: PassThrough;
    output: PassThrough;
    commands: string[];
    kills: number;
  }[] = [];
  const calls: {
    executable: string;
    args: string[];
    options: Record<string, unknown>;
  }[] = [];
  const paths: string[] = [];
  const run = ((
    executable: string,
    args: string[],
    options: Record<string, unknown>,
  ) => {
    const child = new EventEmitter() as ChildProcess;
    const input = new PassThrough();
    const output = new PassThrough();
    const item = { child, input, output, commands: [] as string[], kills: 0 };
    input.on("data", (chunk: Buffer) => item.commands.push(chunk.toString()));
    child.stdin = input;
    child.stdout = output;
    child.kill = () => {
      item.kills++;
      return true;
    };
    calls.push({ executable, args, options });
    children.push(item);
    return child;
  }) as unknown as typeof spawn;
  const lighting = new YogaLighting(
    run,
    () => now,
    (file) => {
      paths.push(String(file));
      return installed;
    },
  );
  const cookie = issueAccess();
  const other = issueAccess();
  const current = () => children.at(-1)!;
  return {
    lighting,
    cookie,
    other,
    calls,
    paths,
    children,
    current,
    advance: (milliseconds: number) => {
      now += milliseconds;
    },
    emit: (value: unknown) =>
      current().output.emit("data", `${JSON.stringify(value)}\n`),
    ready: () => {
      lighting.start(cookie);
      current().output.emit("data", `${JSON.stringify(nativeStatus())}\n`);
    },
    command: () => {
      const wire = current().commands.findLast((line) =>
        line.startsWith("colour "),
      );
      assert.ok(wire);
      const [, id, colour] = wire.trim().split(" ");
      return { id: Number(id), colour };
    },
  };
}

test("lighting metadata rejects malformed values and strips identifying native fields", () => {
  const decoded = decodeLightingStatus(
    nativeStatus("waiting", {
      deviceId: "private-device-path",
      detail: "arbitrary native exception",
      presence: "synthetic-private-reading",
      lastCommand: "green",
    }),
  );
  assert.equal(decoded.state, "waiting");
  assert.equal(decoded.deviceCount, 1);
  assert.equal(decoded.lampCount, 24);
  assert.equal(decoded.minimumUpdateIntervalMs, 5);
  assert.equal("deviceId" in decoded, false);
  assert.equal("presence" in decoded, false);
  assert.equal("lastCommand" in decoded, false);
  assert.doesNotMatch(decoded.detail!, /arbitrary|private/);
  for (const extra of [
    { version: 2 },
    { type: "snapshot" },
    { state: "invented" },
    { deviceCount: -1 },
    { deviceCount: 1.5 },
    { deviceCount: 101 },
    { lampCount: "24" },
    { lampCount: 2401 },
    { minimumUpdateIntervalMs: Number.NaN },
    { minimumUpdateIntervalMs: Number.POSITIVE_INFINITY },
    { minimumUpdateIntervalMs: -1 },
    { minimumUpdateIntervalMs: 60001 },
  ])
    assert.throws(() => decodeLightingStatus(nativeStatus("ready", extra)));
});

describe(
  "paired Yoga lighting helper",
  { concurrency: false, skip: process.platform !== "win32" },
  () => {
    const values: Record<string, string> = {
      HOST: "127.0.0.1",
      ROBOT_YOGA_LAB: "1",
      ROBOT_YOGA_ALLOW_LIGHTING: "1",
      LOCALAPPDATA: "C:\\YogaFixture\\AppData\\Local",
      ROBOT_LOCAL_TOKEN: "synthetic-lighting-test-token",
      OPENAI_API_KEY: "synthetic-must-not-reach-lighting",
    };
    let original: Record<string, string | undefined>;
    const active: YogaLighting[] = [];
    beforeEach(() => {
      original = Object.fromEntries(
        Object.keys(values).map((key) => [key, process.env[key]]),
      );
      Object.assign(process.env, values);
    });
    afterEach(() => {
      for (const lighting of active.splice(0)) lighting.stopInternal();
      for (const [key, value] of Object.entries(original)) {
        if (value === undefined) delete process.env[key];
        else process.env[key] = value;
      }
    });
    function fixture(installed = true) {
      const result = harness(installed);
      active.push(result.lighting);
      return result;
    }

    test("idle, unpaired, unapproved, remote-bound or uninstalled tests never launch a helper", () => {
      const f = fixture();
      assert.equal(f.lighting.get(f.cookie).running, false);
      assert.throws(() => f.lighting.start("forged-cookie"), /pairing/);
      for (const [key, value] of [
        ["HOST", "0.0.0.0"],
        ["ROBOT_YOGA_LAB", "0"],
        ["ROBOT_YOGA_ALLOW_LIGHTING", "0"],
        ["LOCALAPPDATA", ""],
      ]) {
        process.env[key] = value;
        assert.equal(f.lighting.get(f.cookie).state, "not-installed");
        assert.throws(
          () => f.lighting.start(f.cookie),
          /installed and enabled/,
        );
        process.env[key] = values[key];
      }
      assert.equal(f.calls.length, 0);
      const missing = fixture(false);
      assert.throws(
        () => missing.lighting.start(missing.cookie),
        /installed and enabled/,
      );
      assert.equal(missing.calls.length, 0);
    });

    test("launch uses the fixed private installation path and a secret-free pipe contract", () => {
      const f = fixture();
      const initial = f.lighting.start(f.cookie);
      assert.equal(initial.state, "starting");
      assert.equal(initial.running, true);
      const call = f.calls[0];
      const executable = path.join(
        values.LOCALAPPDATA,
        "WoodenRobot",
        "Lighting",
        "RobotYogaLighting.exe",
      );
      assert.equal(call.executable, executable);
      assert.ok(f.paths.every((candidate) => candidate === executable));
      assert.deepEqual(call.args, ["--parent-pid", String(process.pid)]);
      assert.equal(call.options.windowsHide, true);
      assert.deepEqual(call.options.stdio, ["pipe", "pipe", "ignore"]);
      assert.deepEqual(Object.keys(call.options.env as object).sort(), [
        "NODE_ENV",
        "SystemRoot",
        "TEMP",
        "TMP",
      ]);
      assert.doesNotMatch(
        JSON.stringify(call),
        /synthetic-lighting-test-token|synthetic-must-not-reach-lighting/,
      );
      assert.deepEqual(f.current().commands, ["ping\n"]);
      assert.throws(() => f.lighting.start(f.other), /Another paired page/);
      assert.throws(() => f.lighting.get(f.other), /Another paired page/);
      assert.throws(() => f.lighting.stop(f.other), /Another paired page/);
      assert.equal(f.calls.length, 1);
    });

    test("detection without Windows ownership cannot send colours; ready enables allowlisted commands", async () => {
      const f = fixture();
      f.lighting.start(f.cookie);
      f.emit(nativeStatus("waiting"));
      assert.equal(f.lighting.get(f.cookie).state, "waiting");
      await assert.rejects(
        f.lighting.colour(f.cookie, "blue"),
        /wait for Windows control/,
      );
      assert.equal(
        f.current().commands.some((line) => line.startsWith("colour ")),
        false,
      );
      f.emit(nativeStatus());
      for (const invalid of [
        "red",
        "BLUE",
        "blue\nstop",
        "#000000",
        "",
        null,
        {},
      ]) {
        assert.equal(isYogaColour(invalid), false);
        await assert.rejects(
          f.lighting.colour(f.cookie, invalid as YogaColour),
          /Unknown colour/,
        );
      }
      let previous: YogaColour | undefined;
      for (const colour of ["blue", "amber", "green", "off"] as const) {
        assert.equal(isYogaColour(colour), true);
        const result = f.lighting.colour(f.cookie, colour);
        assert.equal(f.lighting.get(f.cookie).lastCommand, previous);
        const command = f.command();
        f.emit({
          version: 1,
          type: "ack",
          ...command,
          ok: true,
          physicallyVerified: true,
          deviceId: "private",
        });
        const status = await result;
        assert.equal(status.lastCommand, colour);
        assert.equal("physicallyVerified" in status, false);
        assert.equal("deviceId" in status, false);
        assert.doesNotMatch(
          status.detail,
          /physically verified|confirmed colour/i,
        );
        previous = colour;
        f.advance(201);
      }
    });

    test("negative acknowledgements do not report a successful colour, and concurrent commands are rejected", async () => {
      const f = fixture();
      f.ready();
      const result = f.lighting.colour(f.cookie, "amber");
      const rejected = assert.rejects(result, /Windows did not apply/);
      await assert.rejects(
        f.lighting.colour(f.cookie, "green"),
        /previous colour/,
      );
      f.emit({ version: 1, type: "ack", ...f.command(), ok: false });
      await rejected;
      assert.equal(f.lighting.get(f.cookie).lastCommand, undefined);
      await assert.rejects(f.lighting.colour(f.cookie, "blue"), /Wait briefly/);
      assert.equal(
        f.current().commands.filter((line) => line.startsWith("colour "))
          .length,
        1,
      );
    });

    test("missing identity and ambiguous devices stop without sending a colour", () => {
      for (const unavailable of ["identity-required", "ambiguous", "error"]) {
        const f = fixture();
        f.lighting.start(f.cookie);
        f.emit(nativeStatus(unavailable));
        const status = f.lighting.get(f.cookie);
        assert.equal(status.state, unavailable);
        assert.equal(status.running, false);
        assert.equal(f.current().kills, 1);
        assert.equal(
          f.current().commands.some((line) => line.startsWith("colour ")),
          false,
        );
      }
    });

    test("an unacknowledged colour times out and releases the helper", async (context) => {
      context.mock.timers.enable({ apis: ["setTimeout"] });
      const f = fixture();
      f.ready();
      const result = f.lighting.colour(f.cookie, "blue");
      const rejected = assert.rejects(result, /ended before/);
      context.mock.timers.tick(2501);
      await rejected;
      assert.equal(f.lighting.get(f.cookie).state, "error");
      assert.equal(f.lighting.get(f.cookie).lastCommand, undefined);
      assert.equal(f.current().kills, 1);
      assert.equal(f.current().output.destroyed, true);
      assert.equal(f.current().input.writableEnded, true);
    });

    test("mismatched acknowledgements stop the helper and reject the pending command", async () => {
      for (const change of [{ id: 999 }, { colour: "green" }, { ok: "yes" }]) {
        const f = fixture();
        f.ready();
        const result = f.lighting.colour(f.cookie, "blue");
        const rejected = assert.rejects(result, /ended before/);
        f.emit({
          version: 1,
          type: "ack",
          ...f.command(),
          ok: true,
          ...change,
        });
        await rejected;
        assert.equal(f.lighting.get(f.cookie).state, "error");
        assert.equal(f.lighting.get(f.cookie).lastCommand, undefined);
        assert.equal(f.current().kills, 1);
        assert.equal(f.current().output.destroyed, true);
      }
    });

    test("duplicate acknowledgements fail closed and an old child's output cannot alter a new test", async () => {
      const f = fixture();
      f.ready();
      const result = f.lighting.colour(f.cookie, "blue");
      const ack = { version: 1, type: "ack", ...f.command(), ok: true };
      f.emit(ack);
      await result;
      f.emit(ack);
      assert.equal(f.lighting.get(f.cookie).state, "error");
      const previous = f.current();
      f.ready();
      previous.output.emit("data", `${JSON.stringify(ack)}\n`);
      previous.child.emit("exit", 1);
      assert.equal(f.lighting.get(f.cookie).state, "ready");
      assert.equal(f.current().kills, 0);
    });

    test("malformed or excessive native output closes both pipes without echoing native text", () => {
      for (const output of [
        "not-json private native error\n",
        `${JSON.stringify({ version: 1, type: "unrecognized", secret: "private" })}\n`,
        `${JSON.stringify(nativeStatus("ready", { lampCount: -2 }))}\n`,
        "x".repeat(8193),
      ]) {
        const f = fixture();
        f.ready();
        f.current().output.emit("data", output);
        const status = f.lighting.get(f.cookie);
        assert.equal(status.state, "error");
        assert.equal(status.running, false);
        assert.doesNotMatch(
          JSON.stringify(status),
          /private|not-json|unrecognized/,
        );
        assert.equal(f.current().output.destroyed, true);
        assert.equal(f.current().input.writableEnded, true);
        assert.equal(f.current().commands.at(-1), "stop\n");
        assert.equal(f.current().kills, 1);
      }
    });

    test("revocation and loss of the browser's five-second lease stop control", () => {
      for (const revoke of [false, true]) {
        const f = fixture();
        f.ready();
        if (revoke) revokeAccess(f.cookie);
        else f.advance(5001);
        f.lighting.checkLease();
        assert.equal(f.current().kills, 1);
        assert.equal(f.current().output.destroyed, true);
        assert.equal(f.current().input.writableEnded, true);
        assert.equal(f.lighting.get(f.other).running, false);
        if (revoke) assert.throws(() => f.lighting.get(f.cookie), /pairing/);
      }
    });

    test("five-minute deadline cannot be extended by valid polling and helper status", () => {
      const f = fixture();
      f.ready();
      const expiry = f.lighting.get(f.cookie).expiresAt;
      for (let seconds = 1; seconds < 300; seconds++) {
        f.advance(1000);
        f.emit(nativeStatus());
        const status = f.lighting.get(f.cookie);
        assert.equal(status.running, true);
        assert.equal(status.expiresAt, expiry);
      }
      f.advance(1000);
      assert.equal(f.lighting.get(f.cookie).running, false);
      assert.equal(f.current().kills, 1);
    });

    test("browser polling cannot keep an unresponsive helper alive", () => {
      const f = fixture();
      f.ready();
      f.advance(4000);
      f.lighting.get(f.cookie);
      f.advance(4001);
      assert.equal(f.lighting.get(f.cookie).state, "error");
      assert.equal(f.current().kills, 1);
    });

    test("manual stop and a helper crash reject unfinished commands and release resources", async () => {
      for (const crash of [false, true]) {
        const f = fixture();
        f.ready();
        const result = f.lighting.colour(f.cookie, "green");
        const rejected = assert.rejects(result, /ended before/);
        if (crash) f.current().child.emit("exit", 1);
        else f.lighting.stop(f.cookie);
        await rejected;
        assert.equal(f.current().kills, 1);
        assert.equal(f.current().output.destroyed, true);
        assert.equal(f.current().input.writableEnded, true);
        assert.equal(
          f.lighting.get(f.cookie).state,
          crash ? "error" : "stopped",
        );
        assert.equal(f.lighting.get(f.cookie).lastCommand, undefined);
      }
    });
  },
);
