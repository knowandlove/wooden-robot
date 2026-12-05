import { createHash, randomUUID, timingSafeEqual } from "node:crypto";
import { existsSync, mkdirSync, realpathSync } from "node:fs";
import {
  basename,
  dirname,
  isAbsolute,
  join,
  relative,
  resolve,
  sep,
} from "node:path";
import { DatabaseSync, type StatementSync } from "node:sqlite";
import { fileURLToPath } from "node:url";
import type {
  MemoryCommit,
  MemoryContext,
  MemoryPage,
  MemoryProposal,
  MemoryProposalInput,
  MemoryRecord,
} from "../shared/memory";

const PROPOSAL_MS = 120_000;
const MAX_PENDING = 256;
const APPLICATION_ID = 0x524f424d;
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const APP_ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "..");
export const MEMORY_MIN_NODE_VERSION = "24.18.0";

export class MemoryError extends Error {
  constructor(
    message: string,
    public status = 400,
  ) {
    super(message);
    this.name = "MemoryError";
  }
}

/** The memory component has a stricter floor than the optional simulator core. */
export function assertMemoryRuntime(version = process.versions.node): void {
  const parts = /^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$/.exec(version);
  const numbers = parts?.slice(1).map(Number);
  if (
    !numbers ||
    !numbers.every(Number.isSafeInteger) ||
    numbers[0] < 24 ||
    (numbers[0] === 24 && numbers[1] < 18)
  )
    throw new MemoryError(
      `Robot memory requires Node ${MEMORY_MIN_NODE_VERSION} or newer. The simulator can continue without memory.`,
      503,
    );
}

function object(value: unknown): Record<string, unknown> {
  if (!value || typeof value !== "object" || Array.isArray(value))
    throw new MemoryError("Invalid memory request.");
  return value as Record<string, unknown>;
}
function only(value: Record<string, unknown>, keys: string[]) {
  if (Object.keys(value).some((key) => !keys.includes(key)))
    throw new MemoryError("Unexpected memory request field.");
}
function content(value: unknown): string {
  if (
    typeof value !== "string" ||
    !value.trim() ||
    value.length > 2000 ||
    !value.isWellFormed() ||
    /[\u0000-\u0008\u000b\u000c\u000e-\u001f]/.test(value)
  )
    throw new MemoryError(
      "Memory content must contain 1–2000 characters of text.",
    );
  // Preserve exactly the text shown in the confirmation preview.
  return value;
}
function actorHash(actor: string) {
  if (typeof actor !== "string" || !actor.trim() || actor.length > 256)
    throw new MemoryError("An authenticated owner session is required.", 401);
  return createHash("sha256").update(actor).digest("hex");
}
function searchParameters(query: string, limit: number) {
  if (
    typeof query !== "string" ||
    query.length > 2000 ||
    !query.isWellFormed() ||
    query.includes("\0") ||
    !Number.isSafeInteger(limit) ||
    limit < 1 ||
    limit > 100
  )
    throw new MemoryError(
      "Search needs a text query and a limit between 1 and 100.",
    );
}
function inside(root: string, path: string) {
  const part = relative(root, path);
  return (
    !part ||
    (!isAbsolute(part) && part !== ".." && !part.startsWith(`..${sep}`))
  );
}
/** Resolve existing ancestors so a junction or symlink cannot put data in Git. */
function canonical(path: string): string {
  const missing: string[] = [];
  let cursor = resolve(path);
  while (!existsSync(cursor)) {
    const parent = dirname(cursor);
    if (parent === cursor)
      throw new MemoryError("Memory directory is unavailable.", 503);
    missing.unshift(basename(cursor));
    cursor = parent;
  }
  return resolve(realpathSync(cursor), ...missing);
}
function safePath(path: string, forbiddenRoots: string[]) {
  if (
    typeof path !== "string" ||
    !isAbsolute(path) ||
    path.includes("\0") ||
    (process.platform === "win32" &&
      (path.startsWith("\\\\") || path.slice(2).includes(":")))
  )
    throw new MemoryError(
      "Memory database needs an absolute local file path outside the repository.",
    );
  const target = canonical(path);
  for (const root of [APP_ROOT, ...forbiddenRoots]) {
    if (!isAbsolute(root) || inside(canonical(root), target))
      throw new MemoryError(
        "Memory database must stay outside the repository and app directory.",
      );
  }
  for (let dir = dirname(target); ; dir = dirname(dir)) {
    if (existsSync(join(dir, ".git")))
      throw new MemoryError(
        "Memory database must stay outside Git repositories.",
      );
    if (dirname(dir) === dir) break;
  }
  return target;
}
function record(row: Record<string, unknown>): MemoryRecord {
  if (
    typeof row.id !== "string" ||
    !UUID.test(row.id) ||
    typeof row.created_at !== "string" ||
    !Number.isFinite(Date.parse(row.created_at)) ||
    typeof row.updated_at !== "string" ||
    !Number.isFinite(Date.parse(row.updated_at)) ||
    !Number.isSafeInteger(row.revision) ||
    Number(row.revision) < 1 ||
    row.source_kind !== "owner_app"
  )
    throw new MemoryError("Stored memory data needs review.", 503);
  let text: string;
  try {
    text = content(row.content);
  } catch {
    throw new MemoryError("Stored memory data needs review.", 503);
  }
  return {
    id: row.id,
    content: text,
    source: { kind: "owner_app", label: "Owner app" },
    createdAt: row.created_at,
    updatedAt: row.updated_at,
    revision: Number(row.revision),
  };
}

type Pending = { proposal: MemoryProposal; actor: string };
/** Household facts only. Unconfirmed previews and owner-session bindings never enter SQLite. */
export class MemoryStore {
  readonly path: string;
  private readonly database: DatabaseSync;
  private readonly getOne: StatementSync;
  private readonly search: StatementSync;
  private readonly pageQuery: StatementSync;
  private readonly countQuery: StatementSync;
  private readonly revisionQuery: StatementSync;
  private readonly pending = new Map<string, Pending>();
  private readonly now: () => number;
  private readonly onRevision?: (revision: number) => void;
  private closed = false;

  constructor(
    databasePath: string,
    options: {
      now?: () => number;
      forbiddenRoots?: string[];
      onRevision?: (revision: number) => void;
    } = {},
  ) {
    // Check before resolving or creating any private storage paths. timeout and
    // defensive are newer than the simulator's minimum supported Node release.
    assertMemoryRuntime();
    try {
      this.path = safePath(databasePath, options.forbiddenRoots ?? []);
    } catch (error) {
      if (error instanceof MemoryError) throw error;
      throw new MemoryError("Memory directory is unavailable.", 503);
    }
    this.now = options.now ?? Date.now;
    this.onRevision = options.onRevision;
    let database: DatabaseSync | undefined;
    try {
      mkdirSync(dirname(this.path), { recursive: true, mode: 0o700 });
      database = new DatabaseSync(this.path, {
        timeout: 1500,
        allowExtension: false,
        enableDoubleQuotedStringLiterals: false,
        defensive: true,
      });
      database.exec(
        "PRAGMA trusted_schema=OFF; PRAGMA foreign_keys=ON; PRAGMA secure_delete=ON; PRAGMA temp_store=MEMORY;",
      );
      const appId = database
        .prepare("PRAGMA application_id")
        .get()?.application_id;
      const version = database
        .prepare("PRAGMA user_version")
        .get()?.user_version;
      if (
        (appId !== 0 && appId !== APPLICATION_ID) ||
        (version !== 0 && version !== 1)
      )
        throw new MemoryError(
          "Unsupported memory database. Preserve it for review.",
          503,
        );
      if (version === 0) {
        if (
          database
            .prepare(
              "SELECT name FROM sqlite_schema WHERE name NOT LIKE 'sqlite_%' LIMIT 1",
            )
            .get()
        )
          throw new MemoryError(
            "The memory file contains an unrelated database.",
            503,
          );
        database.exec(`BEGIN IMMEDIATE;
          CREATE TABLE memories (
            id TEXT PRIMARY KEY NOT NULL,
            content TEXT NOT NULL CHECK(length(content) BETWEEN 1 AND 2000),
            source_kind TEXT NOT NULL CHECK(source_kind = 'owner_app'),
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            revision INTEGER NOT NULL CHECK(revision > 0)
          ) STRICT;
          CREATE INDEX memories_updated ON memories(updated_at DESC, id);
          CREATE TABLE memory_state (id INTEGER PRIMARY KEY CHECK(id=1), revision INTEGER NOT NULL CHECK(revision>=0)) STRICT;
          INSERT INTO memory_state(id,revision) VALUES(1,0);
          PRAGMA application_id=${APPLICATION_ID}; PRAGMA user_version=1;
          COMMIT;`);
      } else if (appId !== APPLICATION_ID) {
        throw new MemoryError(
          "The memory file is not a robot memory database.",
          503,
        );
      }
      database.exec("PRAGMA journal_mode=WAL; PRAGMA synchronous=FULL;");
      this.database = database;
      this.getOne = database.prepare("SELECT * FROM memories WHERE id = ?");
      this.search = database.prepare(
        "SELECT * FROM memories WHERE instr(lower(content), lower(?)) > 0 ORDER BY updated_at DESC, id LIMIT ?",
      );
      this.pageQuery = database.prepare(
        "SELECT * FROM memories WHERE instr(lower(content), lower(?)) > 0 ORDER BY updated_at DESC, id ASC LIMIT ? OFFSET ?",
      );
      this.countQuery = database.prepare(
        "SELECT count(*) AS total FROM memories WHERE instr(lower(content), lower(?)) > 0",
      );
      this.revisionQuery = database.prepare(
        "SELECT revision FROM memory_state WHERE id=1",
      );
      this.getRevision();
    } catch (error) {
      try {
        database?.close();
      } catch {}
      if (error instanceof MemoryError) throw error;
      throw new MemoryError(
        "Memory storage could not be opened. Preserve the database for review.",
        503,
      );
    }
  }

  private open() {
    if (this.closed) throw new MemoryError("Memory storage is closed.", 503);
  }
  private clock() {
    const now = this.now();
    if (
      !Number.isSafeInteger(now) ||
      now < 0 ||
      now > 8_640_000_000_000_000 - PROPOSAL_MS
    )
      throw new MemoryError("The memory clock is unavailable.", 503);
    return now;
  }
  get(id: string): MemoryRecord | null {
    this.open();
    if (typeof id !== "string" || !UUID.test(id))
      throw new MemoryError("A valid memory ID is required.");
    try {
      const row = this.getOne.get(id);
      return row ? record(row) : null;
    } catch (error) {
      if (error instanceof MemoryError) throw error;
      throw new MemoryError("Memory storage is unavailable.", 503);
    }
  }

  list(query = "", limit = 100): MemoryRecord[] {
    this.open();
    searchParameters(query, limit);
    try {
      return this.search.all(query, limit).map(record);
    } catch (error) {
      if (error instanceof MemoryError) throw error;
      throw new MemoryError("Memory search is unavailable.", 503);
    }
  }

  /** All pages are reachable; a changed revision requires restarting pagination. */
  listPage(
    query = "",
    options: {
      limit?: number;
      offset?: number;
      expectedRevision?: number;
    } = {},
  ): MemoryPage {
    this.open();
    const limit = options.limit ?? 50;
    const offset = options.offset ?? 0;
    searchParameters(query, limit);
    if (
      !Number.isSafeInteger(offset) ||
      offset < 0 ||
      (options.expectedRevision !== undefined &&
        (!Number.isSafeInteger(options.expectedRevision) ||
          options.expectedRevision < 0))
    )
      throw new MemoryError(
        "Page offsets and revisions must be non-negative safe integers.",
      );
    let transaction = false;
    try {
      this.database.exec("BEGIN");
      transaction = true;
      const revision = this.getRevision();
      if (
        options.expectedRevision !== undefined &&
        options.expectedRevision !== revision
      )
        throw new MemoryError(
          "Memories changed. Reload the first page before continuing.",
          409,
        );
      const total = this.countQuery.get(query)?.total;
      if (
        typeof total !== "number" ||
        !Number.isSafeInteger(total) ||
        total < 0
      )
        throw new MemoryError("Memory count is unavailable.", 503);
      const memories = this.pageQuery.all(query, limit, offset).map(record);
      const next = offset + memories.length;
      this.database.exec("COMMIT");
      transaction = false;
      return {
        memories,
        total,
        offset,
        nextOffset: next < total ? next : null,
        revision,
      };
    } catch (error) {
      if (transaction) {
        try {
          this.database.exec("ROLLBACK");
        } catch {}
      }
      if (error instanceof MemoryError) throw error;
      throw new MemoryError("Memory page is unavailable.", 503);
    }
  }

  getRevision(): number {
    this.open();
    try {
      const revision = this.revisionQuery.get()?.revision;
      if (
        typeof revision !== "number" ||
        !Number.isSafeInteger(revision) ||
        revision < 0
      )
        throw new Error();
      return revision;
    } catch {
      throw new MemoryError("Memory revision is unavailable.", 503);
    }
  }

  /** A single read snapshot for future consumers. The budget counts complete fact content only. */
  readContext(
    query = "",
    options: { limit?: number; maxCharacters?: number } = {},
  ): MemoryContext {
    this.open();
    const limit = options.limit ?? 10;
    const maximum = options.maxCharacters ?? 6000;
    if (
      !Number.isSafeInteger(limit) ||
      limit < 1 ||
      limit > 20 ||
      !Number.isSafeInteger(maximum) ||
      maximum < 1 ||
      maximum > 10000
    )
      throw new MemoryError(
        "Memory context allows 1–20 whole facts and at most 10000 content characters.",
      );
    let transaction = false;
    try {
      this.database.exec("BEGIN");
      transaction = true;
      const revision = this.getRevision();
      const memories: MemoryRecord[] = [];
      let characters = 0;
      for (const item of this.list(query, limit)) {
        if (characters + item.content.length > maximum) continue;
        memories.push(item);
        characters += item.content.length;
      }
      this.database.exec("COMMIT");
      transaction = false;
      return { revision, memories };
    } catch (error) {
      if (transaction) {
        try {
          this.database.exec("ROLLBACK");
        } catch {}
      }
      if (error instanceof MemoryError) throw error;
      throw new MemoryError("Memory context is unavailable.", 503);
    }
  }

  propose(input: unknown, actor: string): MemoryProposal {
    this.open();
    const owner = actorHash(actor);
    const now = this.clock();
    for (const [id, item] of this.pending)
      if (
        now >= item.proposal.expiresAt ||
        now < item.proposal.expiresAt - PROPOSAL_MS
      )
        this.pending.delete(id);
    if (this.pending.size >= MAX_PENDING)
      throw new MemoryError(
        "Too many open previews. Wait two minutes and try again.",
        429,
      );
    const value = object(input);
    only(value, ["operation", "id", "expectedRevision", "content"]);
    if (
      typeof value.operation !== "string" ||
      !["add", "edit", "delete"].includes(value.operation)
    )
      throw new MemoryError("Choose add, edit, or delete.");
    const operation = value.operation as MemoryProposalInput["operation"];
    let before: MemoryRecord | null = null;
    if (operation === "add") {
      if (value.id !== undefined || value.expectedRevision !== undefined)
        throw new MemoryError(
          "A new memory cannot replace an existing record.",
        );
    } else {
      if (
        typeof value.id !== "string" ||
        !UUID.test(value.id) ||
        !Number.isSafeInteger(value.expectedRevision) ||
        Number(value.expectedRevision) < 1 ||
        Number(value.expectedRevision) >= Number.MAX_SAFE_INTEGER
      )
        throw new MemoryError(
          "A memory ID and its current revision are required.",
        );
      try {
        const row = this.getOne.get(value.id);
        if (!row) throw new MemoryError("That memory no longer exists.", 404);
        before = record(row);
      } catch (error) {
        if (error instanceof MemoryError) throw error;
        throw new MemoryError("Memory storage is unavailable.", 503);
      }
      if (before.revision !== value.expectedRevision)
        throw new MemoryError(
          "That memory changed. Review it again before confirming.",
          409,
        );
    }
    if (operation === "delete" && value.content !== undefined)
      throw new MemoryError(
        "A delete preview cannot include replacement content.",
      );
    const intent = {
      id: randomUUID(),
      operation,
      memoryId: before?.id ?? randomUUID(),
      ...(before ? { expectedRevision: before.revision } : {}),
      before,
      afterContent: operation === "delete" ? null : content(value.content),
      expiresAt: now + PROPOSAL_MS,
    };
    const fingerprint = createHash("sha256")
      .update(JSON.stringify({ actor: owner, intent }))
      .digest("hex");
    const proposal: MemoryProposal = { ...intent, fingerprint };
    this.pending.set(proposal.id, { actor: owner, proposal });
    return structuredClone(proposal);
  }

  confirm(input: unknown, actor: string): MemoryCommit {
    this.open();
    const owner = actorHash(actor);
    const value = object(input);
    only(value, ["proposalId", "fingerprint", "confirmed"]);
    if (
      typeof value.proposalId !== "string" ||
      !UUID.test(value.proposalId) ||
      typeof value.fingerprint !== "string" ||
      !/^[0-9a-f]{64}$/.test(value.fingerprint) ||
      value.confirmed !== true
    )
      throw new MemoryError(
        "Confirm the exact preview before changing a memory.",
      );
    const pending = this.pending.get(value.proposalId);
    if (!pending)
      throw new MemoryError(
        "That preview expired or was already used. Review again.",
        410,
      );
    if (pending.actor !== owner)
      throw new MemoryError(
        "Confirm this preview from the same owner session.",
        403,
      );
    const proposal = pending.proposal;
    const now = this.clock();
    if (now >= proposal.expiresAt || now < proposal.expiresAt - PROPOSAL_MS) {
      this.pending.delete(proposal.id);
      throw new MemoryError("That preview expired. Review again.", 410);
    }
    if (
      !timingSafeEqual(
        Buffer.from(value.fingerprint, "hex"),
        Buffer.from(proposal.fingerprint, "hex"),
      )
    )
      throw new MemoryError(
        "The confirmation does not match the preview. Review again.",
        409,
      );
    // A submitted confirmation is consumed even if storage or revision checks fail.
    this.pending.delete(proposal.id);
    let transaction = false;
    try {
      this.database.exec("BEGIN IMMEDIATE");
      transaction = true;
      const row = this.getOne.get(proposal.memoryId);
      const current = row ? record(row) : null;
      if (JSON.stringify(current) !== JSON.stringify(proposal.before))
        throw new MemoryError(
          "That memory changed. Review it again before confirming.",
          409,
        );
      const timestamp = new Date(now).toISOString();
      if (proposal.operation === "add") {
        this.database
          .prepare(
            "INSERT INTO memories(id,content,source_kind,created_at,updated_at,revision) VALUES(?,?,'owner_app',?,?,1)",
          )
          .run(proposal.memoryId, proposal.afterContent, timestamp, timestamp);
      } else if (proposal.operation === "edit") {
        const changed = this.database
          .prepare(
            "UPDATE memories SET content=?,updated_at=?,revision=revision+1 WHERE id=? AND revision=?",
          )
          .run(
            proposal.afterContent,
            timestamp,
            proposal.memoryId,
            proposal.expectedRevision!,
          );
        if (changed.changes !== 1)
          throw new MemoryError("That memory changed. Review it again.", 409);
      } else {
        const changed = this.database
          .prepare("DELETE FROM memories WHERE id=? AND revision=?")
          .run(proposal.memoryId, proposal.expectedRevision!);
        if (changed.changes !== 1)
          throw new MemoryError("That memory changed. Review it again.", 409);
      }
      const saved = this.getOne.get(proposal.memoryId);
      const memory = saved ? record(saved) : null;
      const previousRevision = this.getRevision();
      if (previousRevision >= Number.MAX_SAFE_INTEGER)
        throw new MemoryError(
          "Memory revision is exhausted. Preserve the database for review.",
          503,
        );
      const revision = previousRevision + 1;
      this.database
        .prepare("UPDATE memory_state SET revision=? WHERE id=1")
        .run(revision);
      this.database.exec("COMMIT");
      transaction = false;
      // Discard every browser's obsolete before/after copy once a fact changes.
      // The committed record can only be reviewed again from its current value.
      for (const [id, item] of this.pending)
        if (item.proposal.memoryId === proposal.memoryId)
          this.pending.delete(id);
      try {
        this.onRevision?.(revision);
      } catch {
        /* Notification failure cannot undo a committed fact. */
      }
      return {
        operation: proposal.operation,
        memoryId: proposal.memoryId,
        memory,
        revision,
      };
    } catch (error) {
      if (transaction) {
        try {
          this.database.exec("ROLLBACK");
        } catch {}
      }
      if (error instanceof MemoryError) throw error;
      throw new MemoryError(
        "Memory change could not be completed. Refresh and review before trying again.",
        503,
      );
    }
  }

  close() {
    if (this.closed) return;
    this.pending.clear();
    this.database.close();
    this.closed = true;
  }
}
