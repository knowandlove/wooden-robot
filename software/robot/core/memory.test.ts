import test from "node:test";
import assert from "node:assert/strict";
import {
  mkdtempSync,
  mkdirSync,
  existsSync,
  readFileSync,
  readdirSync,
  realpathSync,
  rmSync,
  symlinkSync,
  unlinkSync,
  writeFileSync,
} from "node:fs";
import { dirname, join, resolve } from "node:path";
import { tmpdir } from "node:os";
import { randomUUID } from "node:crypto";
import { fileURLToPath } from "node:url";
import { DatabaseSync } from "node:sqlite";
import {
  assertMemoryRuntime,
  MEMORY_MIN_NODE_VERSION,
  MemoryError,
  MemoryStore,
} from "./memory";
import type { MemoryProposal } from "../shared/memory";

const owner = "owner-browser-a";
const confirmation = (proposal: MemoryProposal) => ({
  proposalId: proposal.id,
  fingerprint: proposal.fingerprint,
  confirmed: true as const,
});
const status = (expected: number) => (error: unknown) =>
  error instanceof MemoryError && error.status === expected;

test("memory runtime floor rejects older and unrecognized versions with a service error", () => {
  assert.equal(MEMORY_MIN_NODE_VERSION, "24.18.0");
  for (const version of [
    "22.13.0",
    "23.11.0",
    "24.0.0",
    "24.17.99",
    "24.18.0-rc.1",
    "not-a-version",
  ])
    assert.throws(() => assertMemoryRuntime(version), status(503));
  for (const version of ["24.18.0", "24.18.1", "24.23.0", "25.0.0", "26.14.0"])
    assert.doesNotThrow(() => assertMemoryRuntime(version));
});
function fixture() {
  const directory = mkdtempSync(join(tmpdir(), "robot-memory-test-"));
  const path = join(directory, "private", "memory.sqlite3");
  const stores: MemoryStore[] = [];
  const notices: number[] = [];
  let now = Date.UTC(2026, 11, 4, 12);
  const open = (
    onRevision = (revision: number) => {
      notices.push(revision);
    },
  ) => {
    const store = new MemoryStore(path, { now: () => now, onRevision });
    stores.push(store);
    return store;
  };
  const store = open();
  return {
    directory,
    path,
    store,
    open,
    notices,
    tick(ms = 1) {
      now += ms;
    },
    cleanup() {
      stores.forEach((item) => item.close());
      assert.equal(dirname(realpathSync(directory)), realpathSync(tmpdir()));
      assert.ok(directory.includes("robot-memory-test-"));
      rmSync(directory, { recursive: true, force: true });
    },
  };
}
function add(store: MemoryStore, text: string, actor = owner) {
  return store.confirm(
    confirmation(store.propose({ operation: "add", content: text }, actor)),
    actor,
  );
}

test("preview is exact, RAM-only, actor-bound, fingerprint-bound and one-use", () => {
  const f = fixture();
  try {
    const text =
      "  The kitchen plant needs water on Fridays.\nKeep its saucer dry.  ";
    const proposal = f.store.propose(
      { operation: "add", content: text },
      owner,
    );
    assert.equal(proposal.before, null);
    assert.equal(proposal.afterContent, text);
    assert.equal(f.store.getRevision(), 0);
    assert.deepEqual(f.store.list(), []);
    assert.deepEqual(f.notices, []);
    for (const name of readdirSync(dirname(f.path))) {
      const bytes = readFileSync(join(dirname(f.path), name));
      assert.equal(
        bytes.includes(Buffer.from(text)),
        false,
        "Unconfirmed content never enters database or WAL",
      );
      assert.equal(
        bytes.includes(Buffer.from(owner)),
        false,
        "Owner session binding is not persisted",
      );
    }
    assert.throws(
      () => f.store.confirm(confirmation(proposal), "owner-browser-b"),
      status(403),
    );
    assert.throws(
      () =>
        f.store.confirm(
          { ...confirmation(proposal), fingerprint: "0".repeat(64) },
          owner,
        ),
      status(409),
    );
    assert.throws(
      () =>
        f.store.confirm({ ...confirmation(proposal), confirmed: false }, owner),
      status(400),
    );
    assert.throws(
      () =>
        f.store.confirm(
          { ...confirmation(proposal), content: "Changed without a preview" },
          owner,
        ),
      status(400),
    );
    proposal.afterContent =
      "Changing the returned preview cannot mutate the stored intent";
    const saved = f.store.confirm(confirmation(proposal), owner);
    assert.equal(saved.memory?.content, text);
    assert.deepEqual(saved.memory?.source, {
      kind: "owner_app",
      label: "Owner app",
    });
    assert.equal(saved.memory?.revision, 1);
    assert.equal(saved.revision, 1);
    assert.deepEqual(f.notices, [1]);
    assert.throws(
      () => f.store.confirm(confirmation(proposal), owner),
      status(410),
    );
    assert.equal(f.store.list().length, 1);
    assert.equal(f.store.getRevision(), 1);
  } finally {
    f.cleanup();
  }
});

test("add, literal search, edit and delete survive reopening with source and revisions", () => {
  const f = fixture();
  try {
    const first = add(
      f.store,
      "Tea is kept at 100% humidity_guide; café cupboard.",
    ).memory!;
    f.tick();
    add(f.store, "The garage shelf has a spare bulb.");
    assert.equal(f.store.list("TEA")[0].id, first.id);
    assert.equal(f.store.list("café")[0].id, first.id);
    assert.equal(f.store.list("%").length, 1);
    assert.equal(f.store.list("_").length, 1);
    assert.deepEqual(f.store.list("' OR 1=1 --"), []);
    assert.equal(f.store.list("", 1).length, 1);
    const edit = f.store.propose(
      {
        operation: "edit",
        id: first.id,
        expectedRevision: 1,
        content: "Tea is now in the blue cupboard.",
      },
      owner,
    );
    assert.equal(edit.before?.content, first.content);
    assert.equal(f.store.list("blue").length, 0);
    f.tick();
    const edited = f.store.confirm(confirmation(edit), owner);
    assert.equal(edited.memory?.revision, 2);
    assert.equal(edited.revision, 3);
    assert.equal(edited.memory?.createdAt, first.createdAt);
    assert.notEqual(edited.memory?.updatedAt, first.updatedAt);
    f.store.close();
    const reopened = f.open();
    assert.equal(reopened.getRevision(), 3);
    assert.deepEqual(reopened.list("blue")[0], edited.memory);
    const deletion = reopened.propose(
      { operation: "delete", id: first.id, expectedRevision: 2 },
      owner,
    );
    assert.equal(deletion.afterContent, null);
    assert.equal(deletion.before?.content, edited.memory?.content);
    const removed = reopened.confirm(confirmation(deletion), owner);
    assert.equal(removed.memory, null);
    assert.equal(removed.revision, 4);
    assert.deepEqual(reopened.list("blue"), []);
    reopened.close();
    const final = f.open();
    assert.equal(final.list().length, 1);
    assert.equal(final.getRevision(), 4);
    assert.throws(
      () =>
        final.propose(
          { operation: "delete", id: first.id, expectedRevision: 2 },
          owner,
        ),
      status(404),
    );
  } finally {
    f.cleanup();
  }
});

test("proposals expire after two minutes, on clock rollback, and on restart", () => {
  const f = fixture();
  try {
    const expired = f.store.propose(
      { operation: "add", content: "Expired preview." },
      owner,
    );
    f.tick(120000);
    assert.throws(
      () => f.store.confirm(confirmation(expired), owner),
      status(410),
    );
    const rollback = f.store.propose(
      { operation: "add", content: "Clock moved backwards." },
      owner,
    );
    f.tick(-1);
    assert.throws(
      () => f.store.confirm(confirmation(rollback), owner),
      status(410),
    );
    const restart = f.store.propose(
      { operation: "add", content: "Never confirmed." },
      owner,
    );
    f.store.close();
    const reopened = f.open();
    assert.throws(
      () => reopened.confirm(confirmation(restart), owner),
      status(410),
    );
    assert.deepEqual(reopened.list(), []);
    assert.equal(reopened.getRevision(), 0);
  } finally {
    f.cleanup();
  }
});

test("two connections cannot confirm stale edits or deletes and global revision commits once", () => {
  const f = fixture();
  try {
    const original = add(f.store, "Original household fact.").memory!;
    const other = f.open();
    const edit = f.store.propose(
      {
        operation: "edit",
        id: original.id,
        expectedRevision: 1,
        content: "First reviewed change.",
      },
      owner,
    );
    const staleEdit = other.propose(
      {
        operation: "edit",
        id: original.id,
        expectedRevision: 1,
        content: "Second reviewed change.",
      },
      "owner-browser-b",
    );
    const staleDelete = other.propose(
      { operation: "delete", id: original.id, expectedRevision: 1 },
      "owner-browser-b",
    );
    f.store.confirm(confirmation(edit), owner);
    assert.throws(
      () => other.confirm(confirmation(staleEdit), "owner-browser-b"),
      status(409),
    );
    assert.throws(
      () => other.confirm(confirmation(staleDelete), "owner-browser-b"),
      status(409),
    );
    assert.throws(
      () => other.confirm(confirmation(staleEdit), "owner-browser-b"),
      status(410),
    );
    assert.throws(
      () =>
        other.propose(
          {
            operation: "edit",
            id: original.id,
            expectedRevision: 1,
            content: "Old revision",
          },
          owner,
        ),
      status(409),
    );
    assert.equal(other.list()[0].content, "First reviewed change.");
    assert.equal(other.getRevision(), 2);
    assert.deepEqual(f.notices, [1, 2]);
  } finally {
    f.cleanup();
  }
});

test("a committed edit or delete removes every actor's obsolete preview", () => {
  const f = fixture();
  try {
    const original = add(f.store, "Original shared fact.").memory!;
    assert.deepEqual(f.store.get(original.id), original);
    assert.equal(f.store.get(randomUUID()), null);
    assert.throws(() => f.store.get("' OR 1=1 --"), status(400));
    const unrelated = f.store.propose(
      { operation: "add", content: "Unrelated preview." },
      owner,
    );
    for (const operation of ["edit", "delete"] as const) {
      const current = f.store.get(original.id)!;
      const staleEdit = f.store.propose(
        {
          operation: "edit",
          id: current.id,
          expectedRevision: current.revision,
          content: "Other browser's draft.",
        },
        "owner-browser-b",
      );
      const staleDelete = f.store.propose(
        {
          operation: "delete",
          id: current.id,
          expectedRevision: current.revision,
        },
        "owner-browser-c",
      );
      const accepted = f.store.propose(
        {
          operation,
          id: current.id,
          expectedRevision: current.revision,
          ...(operation === "edit" ? { content: "Updated shared fact." } : {}),
        },
        owner,
      );
      f.store.confirm(confirmation(accepted), owner);
      assert.throws(
        () => f.store.confirm(confirmation(staleEdit), "owner-browser-b"),
        status(410),
      );
      assert.throws(
        () => f.store.confirm(confirmation(staleDelete), "owner-browser-c"),
        status(410),
      );
    }
    assert.equal(f.store.get(original.id), null);
    assert.equal(
      f.store.confirm(confirmation(unrelated), owner).memory?.content,
      "Unrelated preview.",
    );
    assert.equal(f.store.getRevision(), 4);
  } finally {
    f.cleanup();
  }
});

test("bounded context returns whole facts with a stable global revision and never writes", () => {
  const f = fixture();
  try {
    const short = add(f.store, "Short fact").memory!;
    f.tick();
    add(f.store, "Long ".repeat(30));
    assert.deepEqual(f.store.readContext("", { limit: 2, maxCharacters: 20 }), {
      revision: 2,
      memories: [short],
    });
    assert.deepEqual(f.store.readContext("Long", { maxCharacters: 20 }), {
      revision: 2,
      memories: [],
    });
    assert.throws(() => f.store.readContext("", { limit: 21 }), status(400));
    assert.throws(
      () => f.store.readContext("", { maxCharacters: 10001 }),
      status(400),
    );
    assert.deepEqual(f.notices, [1, 2]);
    assert.equal(f.store.getRevision(), 2);
  } finally {
    f.cleanup();
  }
});

test("invalid input cannot create previews or forge source metadata", () => {
  const f = fixture();
  try {
    for (const text of ["", "   ", "x".repeat(2001), "bad\0text", "\ud800"])
      assert.throws(
        () => f.store.propose({ operation: "add", content: text }, owner),
        status(400),
      );
    assert.throws(
      () =>
        f.store.propose(
          {
            operation: "add",
            content: "Fact",
            source: { kind: "voice", label: "Jason" },
          },
          owner,
        ),
      status(400),
    );
    assert.throws(
      () => f.store.propose({ operation: "add", content: "Fact" }, ""),
      status(401),
    );
    assert.throws(() => f.store.list("", 101), status(400));
    assert.throws(() => f.store.list("x".repeat(2001)), status(400));
    assert.throws(
      () =>
        f.store.propose(
          { operation: ["add"], content: "Not a valid operation" },
          owner,
        ),
      status(400),
    );
    assert.deepEqual(f.store.list(), []);
    assert.equal(f.store.getRevision(), 0);
  } finally {
    f.cleanup();
  }
});

test("pagination reaches every fact past 100 and detects changes before a later page", () => {
  const f = fixture();
  try {
    const inserted: string[] = [];
    for (let i = 0; i < 123; i++) {
      f.tick();
      inserted.push(
        add(f.store, `Household fact ${i}${i % 10 === 0 ? " literal%" : ""}`)
          .memoryId,
      );
    }
    const first = f.store.listPage();
    assert.equal(first.memories.length, 50);
    assert.equal(first.total, 123);
    assert.equal(first.nextOffset, 50);
    assert.equal(first.revision, 123);
    const second = f.store.listPage("", {
      offset: first.nextOffset!,
      expectedRevision: first.revision,
    });
    const third = f.store.listPage("", {
      offset: second.nextOffset!,
      expectedRevision: first.revision,
    });
    assert.equal(third.memories.length, 23);
    assert.equal(third.nextOffset, null);
    assert.deepEqual(
      [...first.memories, ...second.memories, ...third.memories].map(
        (item) => item.id,
      ),
      inserted.reverse(),
    );
    assert.equal(f.store.listPage("literal%").total, 13);
    assert.equal(f.store.listPage("' OR 1=1 --").total, 0);
    for (const offset of [-1, 1.5, Infinity, NaN, Number.MAX_SAFE_INTEGER + 1])
      assert.throws(() => f.store.listPage("", { offset }), status(400));
    add(f.store, "A newly committed fact.");
    assert.throws(
      () =>
        f.store.listPage("", { offset: 50, expectedRevision: first.revision }),
      status(409),
    );
    const refreshed = f.store.listPage();
    assert.equal(refreshed.total, 124);
    assert.equal(refreshed.revision, 124);
    assert.deepEqual(f.store.listPage("", { offset: 1000 }).memories, []);
  } finally {
    f.cleanup();
  }
});

test("database paths cannot be relative, inside Git/app roots, or junctions into them", () => {
  const f = fixture();
  const app = resolve(dirname(fileURLToPath(import.meta.url)), "..");
  const forbidden = join(
    app,
    `memory-should-not-exist-${randomUUID()}.sqlite3`,
  );
  const linked = join(f.directory, "linked-app");
  try {
    assert.throws(() => new MemoryStore("relative.sqlite3"), status(400));
    assert.throws(() => new MemoryStore(":memory:"), status(400));
    assert.throws(() => new MemoryStore(forbidden), status(400));
    assert.equal(existsSync(forbidden), false);
    const fakeRepo = join(f.directory, "checkout");
    mkdirSync(join(fakeRepo, ".git"), { recursive: true });
    assert.throws(
      () => new MemoryStore(join(fakeRepo, "data", "memory.sqlite3")),
      status(400),
    );
    assert.equal(existsSync(join(fakeRepo, "data")), false);
    assert.throws(
      () =>
        new MemoryStore(join(f.directory, "forbidden", "memory.sqlite3"), {
          forbiddenRoots: [f.directory],
        }),
      status(400),
    );
    symlinkSync(app, linked, "junction");
    assert.throws(
      () => new MemoryStore(join(linked, "no-memory.sqlite3")),
      status(400),
    );
  } finally {
    if (existsSync(linked)) unlinkSync(linked);
    f.cleanup();
  }
});

test("corrupt and unrelated databases are preserved; notification failure cannot undo a commit", () => {
  const f = fixture();
  try {
    const corrupt = join(f.directory, "corrupt.sqlite3");
    writeFileSync(corrupt, "preserve-this-invalid-database");
    assert.throws(() => new MemoryStore(corrupt), status(503));
    assert.equal(
      readFileSync(corrupt, "utf8"),
      "preserve-this-invalid-database",
    );
    const unrelated = join(f.directory, "unrelated.sqlite3");
    const database = new DatabaseSync(unrelated);
    database.exec(
      "CREATE TABLE unrelated(value TEXT); INSERT INTO unrelated VALUES('preserve');",
    );
    database.close();
    assert.throws(() => new MemoryStore(unrelated), status(503));
    const stored = new DatabaseSync(unrelated, { readOnly: true });
    assert.equal(
      stored.prepare("SELECT value FROM unrelated").get()?.value,
      "preserve",
    );
    stored.close();
    const observerFails = f.open(() => {
      throw new Error("Notification unavailable");
    });
    assert.equal(add(observerFails, "Still committed.").revision, 1);
    assert.equal(f.store.list()[0].content, "Still committed.");
  } finally {
    f.cleanup();
  }
});
