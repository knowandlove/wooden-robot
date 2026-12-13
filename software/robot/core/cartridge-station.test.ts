import { test } from "node:test";
import assert from "node:assert/strict";
import { cartridgeStation } from "./cartridge-station";
import { Robot } from "./robot";
import { defaults } from "./persistence";
import { TagPresence, type TagEvent } from "./tag-presence";

const a = "044B4C4D4E4F50",
  b = "048F00A1";
const paired = {
  ROBOT_LOCAL_TOKEN: "test",
  ROBOT_LOOPBACK_BOUND: "1",
  ROBOT_NFC_DEVICE_ID: "test-id",
};
function setup(env: Readonly<Record<string, string | undefined>> = paired) {
  let attempts = 0,
    stops = 0,
    releases = 0;
  const robot = new Robot(defaults());
  let status!: (s: "online" | "offline" | "connecting") => void;
  let confirmSlot!: (valid: boolean) => void;
  let scan!: (e: TagEvent) => void;
  const station = cartridgeStation(
    robot,
    env,
    (id, emit, notify, confirm) => {
      assert.equal(id, "test-id");
      attempts++;
      status = notify;
      confirmSlot = confirm;
      scan = (e) => {
        emit(e);
        confirm(!!e.tag);
      };
      return () => {
        releases++;
      };
    },
    () => {
      stops++;
    },
  );
  return {
    robot,
    station,
    scan,
    confirmSlot,
    status,
    counts: () => ({ attempts, stops, releases }),
    close() {
      station.close();
      robot.close();
    },
  };
}

test("no reader by default, no unpaired or non-loopback access, no software override", () => {
  const sim = setup({});
  try {
    assert.equal(sim.counts().attempts, 0);
    assert.equal(
      sim.station.command({ type: "insert", id: "music" }).activeCartridge,
      "music",
    );
    sim.station.command({ type: "insert", id: "music" });
    assert.equal(sim.counts().stops, 1);
    assert.throws(
      () => sim.station.save({ ...defaults().cartridges[0], observedTag: a }),
      /configured/,
    );
  } finally {
    sim.close();
  }
  for (const env of [
    { ...paired, ROBOT_LOCAL_TOKEN: "" },
    { ...paired, ROBOT_LOOPBACK_BOUND: "0" },
  ]) {
    const f = setup(env);
    try {
      assert.equal(f.counts().attempts, 0);
      assert.equal(f.robot.snapshot().devices.nfc.status, "offline");
      for (const type of ["insert", "eject", "hub"])
        assert.throws(
          () => f.station.command({ type, id: "focus", connected: false }),
          /physical/,
        );
    } finally {
      f.close();
    }
  }
});
test("existing slot binding never follows a swapped or removed sticker", () => {
  const f = setup();
  try {
    const original = f.robot.snapshot().cartridges[0];
    const bind = {
      ...original,
      tag: a,
      observedTag: a,
      originalTag: original.tag,
    };
    f.scan({ type: "tag", tag: a });
    assert.equal(f.robot.snapshot().devices.nfc.tag, null);
    f.status("online");
    f.scan({ type: "tag", tag: a });
    f.confirmSlot(false);
    assert.throws(() => f.station.save(bind), /changed/);
    f.confirmSlot(true);
    assert.throws(
      () => f.station.save({ ...bind, observedTag: undefined }),
      /changed/,
    );
    assert.throws(() => f.station.save({ ...bind, tag: b }), /changed/);
    f.scan({ type: "tag", tag: b });
    assert.throws(() => f.station.save(bind), /changed/);
    f.scan({ type: "tag", tag: null });
    assert.throws(() => f.station.save(bind), /changed/);
    assert.deepEqual(f.robot.snapshot().cartridges[0], original);
  } finally {
    f.close();
  }
});
test("reader, local editor and voice share the same effective cartridge", () => {
  const f = setup();
  try {
    f.status("online");
    const presence = new TagPresence(f.scan);
    presence.sample(a);
    assert.equal(f.counts().stops, 0);
    presence.sample(a);
    assert.equal(f.robot.snapshot().activeCartridge, null);
    const link = {
      ...defaults().cartridges[1],
      tag: a,
      observedTag: a,
      originalTag: "demo-focus",
    };
    assert.equal(f.station.save(link).activeCartridge, "focus");
    assert.equal(f.counts().stops, 2);
    const until = f.station.command({
      type: "focus",
      running: true,
    }).focusEndsAt;
    for (const sample of [a, null, a, null, null, a]) presence.sample(sample);
    assert.ok(until);
    assert.equal(f.robot.snapshot().focusEndsAt, until);
    f.station.save({
      ...defaults().cartridges[0],
      name: "New name",
      originalTag: "demo-companion",
    });
    assert.equal(f.counts().stops, 2);
    assert.throws(() => f.station.save(link), /saved link changed/);
    f.station.save({ ...link, instructions: "Say less.", originalTag: a });
    assert.equal(f.counts().stops, 3);
    f.station.command({ type: "focus", running: true });
    f.status("offline");
    assert.equal(f.robot.snapshot().focusEndsAt, null);
    assert.equal(f.robot.snapshot().devices.nfc.tag, null);
    assert.equal(f.counts().stops, 4);
    f.status("online");
    f.scan({ type: "tag", tag: a });
    f.robot.deleteCartridge("focus");
    assert.equal(f.robot.snapshot().activeCartridge, null);
    assert.equal(f.counts().stops, 6);
    f.station.close();
    f.scan({ type: "tag", tag: b });
    assert.equal(f.robot.snapshot().devices.nfc.tag, a);
  } finally {
    f.close();
  }
  assert.deepEqual(f.counts(), { attempts: 1, stops: 6, releases: 1 });
});
test("a new sticker activates only a saved, valid local mode", () => {
  const f = setup();
  try {
    f.status("online");
    f.scan({ type: "tag", tag: b });
    const card = {
      ...defaults().cartridges[0],
      id: undefined,
      tag: b,
      observedTag: b,
      name: "Supper",
    };
    assert.throws(
      () => f.station.save({ ...card, mode: ["companion"] }),
      /Choose/,
    );
    const s = f.station.save(card);
    assert.ok(s.activeCartridge);
    assert.equal(s.cartridges.at(-1)?.name, "Supper");
    assert.equal("observedTag" in s.cartridges.at(-1)!, false);
    f.scan({ type: "tag", tag: null });
    assert.equal(f.robot.snapshot().activeCartridge, null);
  } finally {
    f.close();
  }
});
