import {
  existsSync,
  mkdirSync,
  readFileSync,
  renameSync,
  writeFileSync,
} from "node:fs";
import { join } from "node:path";
import { randomUUID } from "node:crypto";
import { parseEnv } from "node:util";
import {
  BACKEND_INSTRUCTIONS,
  INPUT_TOKEN_LIMIT,
  ReasoningContext,
  isBackchannel,
  speakable,
} from "./reasoning-context";
import {
  OpenAIReasoningProvider,
  ReasoningRejected,
  answerText,
  responseId,
  type ReasoningProvider,
  type ReasoningResult,
} from "./reasoning-provider";
import type { VoiceProviderEvent, VoiceContextEvent } from "./voice-provider";

// USD nanodollars avoid floating point accounting. Prices verified 2026-12-04.
const PRICES = {
  version: "gpt-6-luna-standard-2026-12-04",
  input: 100,
  cached: 10,
  write: 125,
  output: 500,
};
const RESERVATION = 2_000_000; // $0.002; 6000 * 125 + 2048 * 500 = 1,774,000.
const MAX_OUTPUT = 2048;
const WORK_MS = 25_000;
const ACK_MS = 5_000;
type Config = {
  enabled: boolean;
  daily: number;
  attempts: number;
  timezone: string;
};
type Reservation = {
  id: string;
  day: string;
  startedAt: number;
  responseId?: string;
  amount: number;
  prices: typeof PRICES;
};
type Ledger = {
  version: 1;
  days: Record<string, { spent: number; attempts: number }>;
  reservations: Reservation[];
  fault?: boolean;
};
export interface ReasoningStatus {
  enabled: boolean;
  available: boolean;
  state: "disabled" | "idle" | "working" | "delivering" | "failed";
  working: boolean;
  dailyDollars: number;
  usedDollars: number;
  reservedDollars: number;
  remainingDollars: number;
  attempts: number;
  dailyAttempts: number;
  uncertain: boolean;
  message?: string;
}
type Session = {
  id: string;
  apiKey: string;
  deadline: number;
  send: (event: VoiceContextEvent) => void;
  onActivity: () => void;
  context: ReasoningContext;
  delegations: Set<string>;
  contextEvents: Set<string>;
};
type Task = {
  session: Session;
  delegationId: string;
  started: number;
  deadline: number;
  controller: AbortController;
  phase: "preparing" | "working" | "delivering";
  reservation?: Reservation;
  timer?: ReturnType<typeof setTimeout>;
  prepare?: ReturnType<typeof setTimeout>;
  inputTimer?: ReturnType<typeof setTimeout>;
  ackId?: string;
  extraInput: string;
  sentRevision?: number;
  result?: string;
};
function config(path: string): Config {
  const env = existsSync(path) ? parseEnv(readFileSync(path, "utf8")) : {};
  if (
    env.ROBOT_REASONING_ENABLED !== undefined &&
    !["true", "false"].includes(env.ROBOT_REASONING_ENABLED)
  )
    throw new Error("Invalid reasoning settings.");
  const number = (name: string, fallback: number, max: number) => {
    const value = env[name] === undefined ? fallback : Number(env[name]);
    if (env[name] === "" || !Number.isFinite(value) || value < 0 || value > max)
      throw new Error("Invalid reasoning settings.");
    return value;
  };
  const attempts = number("ROBOT_REASONING_DAILY_ATTEMPTS", 50, 500);
  if (!Number.isInteger(attempts))
    throw new Error("Invalid reasoning settings.");
  const timezone = env.ROBOT_VOICE_TIMEZONE ?? "America/Phoenix";
  new Intl.DateTimeFormat("en-US", { timeZone: timezone }).format();
  return {
    enabled: env.ROBOT_REASONING_ENABLED === "true",
    daily: Math.floor(number("ROBOT_REASONING_DAILY_DOLLARS", 0.25, 10) * 1e9),
    attempts,
    timezone,
  };
}
function dayAt(time: number, timezone: string) {
  const parts = new Intl.DateTimeFormat("en-US", {
    timeZone: timezone,
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  }).formatToParts(time);
  return ["year", "month", "day"]
    .map((type) => parts.find((p) => p.type === type)!.value)
    .join("-");
}
const integer = (value: unknown): value is number =>
  typeof value === "number" && Number.isSafeInteger(value) && value >= 0;
const dateKey = (value: unknown): value is string =>
  typeof value === "string" && /^\d{4}-\d{2}-\d{2}$/.test(value);
function validate(value: unknown): Ledger {
  const l = value as Ledger;
  if (
    !l ||
    l.version !== 1 ||
    !l.days ||
    typeof l.days !== "object" ||
    Array.isArray(l.days) ||
    !Array.isArray(l.reservations) ||
    l.reservations.length > 5000 ||
    (l.fault !== undefined && typeof l.fault !== "boolean")
  )
    throw new Error("Invalid reasoning ledger.");
  for (const [day, row] of Object.entries(l.days))
    if (!dateKey(day) || !row || !integer(row.spent) || !integer(row.attempts))
      throw new Error("Invalid reasoning ledger.");
  const ids = new Set<string>();
  for (const r of l.reservations) {
    if (
      !responseId(r.id) ||
      ids.has(r.id) ||
      !dateKey(r.day) ||
      !integer(r.startedAt) ||
      !integer(r.amount) ||
      r.amount < RESERVATION ||
      (r.responseId !== undefined && !responseId(r.responseId)) ||
      !r.prices ||
      typeof r.prices.version !== "string" ||
      r.amount !== RESERVATION ||
      r.prices.version !== PRICES.version ||
      r.prices.input !== PRICES.input ||
      r.prices.cached !== PRICES.cached ||
      r.prices.write !== PRICES.write ||
      r.prices.output !== PRICES.output
    )
      throw new Error("Invalid reasoning ledger.");
    ids.add(r.id);
  }
  return l;
}

/** Reservations contain metadata only. Transcripts, prompts, keys and answers stay in RAM. */
export class ReasoningManager {
  private readonly path: string;
  private readonly provider: ReasoningProvider;
  private readonly now: () => number;
  private readonly configPath: string;
  private readonly settleMs: number;
  private readonly workMs: number;
  private readonly ackMs: number;
  private ledger: Ledger = { version: 1, days: {}, reservations: [] };
  private fault = false;
  private session?: Session;
  private task?: Task;
  private state: ReasoningStatus["state"] = "idle";
  private message?: string;

  constructor(options: {
    dataDirectory: string;
    configPath: string;
    provider?: ReasoningProvider;
    now?: () => number;
    settleMs?: number;
    workMs?: number;
    ackMs?: number;
  }) {
    this.path = join(options.dataDirectory, "reasoning-usage.json");
    this.configPath = options.configPath;
    this.provider = options.provider ?? new OpenAIReasoningProvider();
    this.now = options.now ?? Date.now;
    this.settleMs = options.settleMs ?? 350;
    this.workMs = options.workMs ?? WORK_MS;
    this.ackMs = options.ackMs ?? ACK_MS;
    try {
      mkdirSync(options.dataDirectory, { recursive: true, mode: 0o700 });
      if (existsSync(this.path))
        this.ledger = validate(JSON.parse(readFileSync(this.path, "utf8")));
      this.fault = this.ledger.fault === true;
    } catch {
      this.fault = true;
    }
  }

  private save() {
    const temp = `${this.path}.${randomUUID()}.tmp`;
    try {
      writeFileSync(temp, JSON.stringify(this.ledger) + "\n", {
        mode: 0o600,
        flush: true,
      });
      renameSync(temp, this.path);
    } catch {
      this.fault = true;
      throw new Error("Reasoning accounting is unavailable.");
    }
  }
  private failClosed() {
    this.fault = true;
    this.ledger.fault = true;
    try {
      this.save();
    } catch {
      /* Remain disabled in memory, even if storage failed. */
    }
  }
  status(): ReasoningStatus {
    let c: Config;
    let invalid = false;
    try {
      c = config(this.configPath);
    } catch {
      invalid = true;
      c = {
        enabled: false,
        daily: 250_000_000,
        attempts: 50,
        timezone: "America/Phoenix",
      };
    }
    const row = this.ledger.days[dayAt(this.now(), c.timezone)] ?? {
      spent: 0,
      attempts: 0,
    };
    const reserved = this.ledger.reservations.reduce(
      (sum, r) => sum + r.amount,
      0,
    );
    const remaining = Math.max(0, c.daily - row.spent - reserved);
    const uncertain =
      this.fault ||
      this.ledger.reservations.some((r) => r !== this.task?.reservation);
    const available =
      c.enabled &&
      !invalid &&
      !this.fault &&
      !this.task &&
      remaining >= RESERVATION &&
      row.attempts < c.attempts;
    const message = invalid
      ? "Reasoning settings are invalid."
      : this.fault
        ? "Reasoning accounting needs review; no further requests will start."
        : !c.enabled
          ? "Reasoning is off until the dedicated project key and allowance are ready."
          : (this.message ??
            (remaining < RESERVATION || row.attempts >= c.attempts
              ? "The daily reasoning allowance has been reached."
              : undefined));
    return {
      enabled: c.enabled,
      available,
      state: !c.enabled ? "disabled" : this.state,
      working: c.enabled && this.task?.phase === "working",
      dailyDollars: c.daily / 1e9,
      usedDollars: row.spent / 1e9,
      reservedDollars: reserved / 1e9,
      remainingDollars: remaining / 1e9,
      attempts: row.attempts,
      dailyAttempts: c.attempts,
      uncertain,
      ...(message ? { message } : {}),
    };
  }

  beginSession(
    input: Omit<Session, "context" | "delegations" | "contextEvents">,
  ) {
    this.endSession();
    this.session = {
      ...input,
      context: new ReasoningContext(),
      delegations: new Set(),
      contextEvents: new Set(),
    };
    this.message = undefined;
    this.state = "idle";
  }
  endSession(id?: string) {
    if (id !== undefined && this.session?.id !== id) return;
    this.cancel();
    this.session = undefined;
  }
  /** Only bounded active work defers conversational quiet; it never extends a hard deadline. */
  busy(): boolean {
    return !!this.task && this.now() < this.task.deadline + this.ackMs;
  }

  event(event: VoiceProviderEvent): boolean {
    const session = this.session;
    if (!session) return false;
    const role = session.context.add(event);
    const task = this.task;
    if (role === "invalid_input" && task) {
      task.controller.abort();
      task.extraInput = "";
      task.result = undefined;
      if (task.ackId)
        this.finish(
          task,
          "Part of the conversation was missing. Start a fresh conversation.",
        );
      else
        this.deliver(
          task,
          "I missed part of that conversation. Please end it, tap again, and ask one short question.",
        );
      return true;
    }
    if (role === "user" && task) {
      if (task.phase === "preparing") {
        clearTimeout(task.prepare);
        task.prepare = setTimeout(() => void this.run(task), this.settleMs);
      } else if (task.sentRevision !== session.context.revision) {
        task.extraInput += event.delta ?? "";
        clearTimeout(task.inputTimer);
        task.inputTimer = setTimeout(() => {
          if (this.task !== task) return;
          if (isBackchannel(task.extraInput)) {
            task.extraInput = "";
            task.sentRevision = session.context.revision;
            if (task.result) this.deliver(task, task.result);
          } else {
            // New substantive speech invalidates old work. Live decides whether a
            // corrected request needs a fresh delegation; no automatic paid retry.
            this.cancel();
            this.state = "idle";
            this.message =
              "The earlier reasoning request was canceled after new speech.";
            session.onActivity();
          }
        }, this.settleMs);
      }
    }
    if (event.type === "session.delegation.created") {
      const d = event.delegation;
      if (!d || d.target !== "client" || !responseId(d.id)) return false;
      if (session.delegations.has(d.id)) return true;
      if (session.delegations.size >= 256) {
        this.failClosed();
        return false;
      }
      session.delegations.add(d.id);
      this.cancel();
      const now = this.now();
      const next: Task = {
        session,
        delegationId: d.id,
        started: now,
        deadline: Math.min(now + this.workMs, session.deadline - 1000),
        controller: new AbortController(),
        phase: "preparing",
        extraInput: "",
      };
      this.task = next;
      this.message = undefined;
      this.state = "idle";
      next.timer = setTimeout(
        () => this.timeout(next),
        Math.max(0, next.deadline - now),
      );
      next.prepare = setTimeout(() => void this.run(next), this.settleMs);
      return true;
    }
    const ack =
      event.type === "error"
        ? event.error?.client_event_id
        : event.type === "session.commentary.appended"
          ? event.client_event_id
          : undefined;
    if (ack && session.contextEvents.has(ack)) {
      if (task?.ackId === ack)
        this.finish(
          task,
          event.type === "error"
            ? "The answer could not be delivered to the voice session."
            : undefined,
        );
      // Duplicate/late ACKs or errors belong to this old command, not a new task.
      return true;
    }
    return false;
  }

  checkLimits() {
    const t = this.task;
    if (!t) return;
    let c: Config;
    try {
      c = config(this.configPath);
    } catch {
      this.cancel();
      this.state = "failed";
      return;
    }
    const day = dayAt(this.now(), c.timezone);
    const reserved = this.ledger.reservations.reduce(
      (sum, r) => sum + r.amount,
      0,
    );
    const row = this.ledger.days[day] ?? { spent: 0, attempts: 0 };
    if (
      !c.enabled ||
      this.fault ||
      this.now() < t.started ||
      (t.reservation && day !== t.reservation.day) ||
      row.spent + reserved > c.daily ||
      row.attempts > c.attempts
    ) {
      this.cancel();
      this.state = "idle";
      return;
    }
    if (t.phase !== "delivering" && this.now() >= t.deadline) this.timeout(t);
  }

  private cancel() {
    const task = this.task;
    if (!task) return;
    this.task = undefined;
    clearTimeout(task.timer);
    clearTimeout(task.prepare);
    clearTimeout(task.inputTimer);
    task.controller.abort();
    this.state = "idle";
  }
  private finish(task: Task, error?: string) {
    if (this.task !== task) return;
    this.cancel();
    this.state = error ? "failed" : "idle";
    this.message = error;
    task.session.onActivity();
  }
  private timeout(task: Task) {
    if (this.task !== task) return;
    task.controller.abort();
    this.deliver(
      task,
      "I couldn't finish that reasoning request in time. Please try a smaller question.",
    );
  }
  private deliver(task: Task, text: string) {
    if (this.task !== task || this.session !== task.session || task.ackId)
      return;
    if (this.now() >= task.session.deadline) {
      this.finish(
        task,
        "The conversation ended before the result could be delivered.",
      );
      return;
    }
    if (task.extraInput) {
      task.result = text;
      task.phase = "delivering";
      this.state = "delivering";
      return;
    }
    clearTimeout(task.prepare);
    clearTimeout(task.timer);
    task.result = undefined;
    task.phase = "delivering";
    this.state = "delivering";
    task.ackId = randomUUID();
    task.session.contextEvents.add(task.ackId);
    // No retry: loss of the ACK must not produce duplicate spoken answers.
    task.timer = setTimeout(
      () =>
        this.finish(
          task,
          "Voice did not confirm delivery of the reasoning result.",
        ),
      this.ackMs,
    );
    try {
      task.session.send({
        type: "session.commentary.append",
        event_id: task.ackId,
        delegation_id: task.delegationId,
        content: text,
      });
      task.session.onActivity();
    } catch {
      this.finish(
        task,
        "The reasoning result could not reach the voice session.",
      );
    }
  }

  private async run(task: Task) {
    if (this.task !== task || task.phase !== "preparing") return;
    if (task.controller.signal.aborted || this.now() >= task.deadline) {
      this.timeout(task);
      return;
    }
    const status = this.status();
    // available excludes this pending task; inspect the other admission conditions.
    if (
      !status.enabled ||
      this.fault ||
      status.remainingDollars < RESERVATION / 1e9 ||
      status.attempts >= status.dailyAttempts
    ) {
      this.deliver(
        task,
        status.enabled
          ? "My reasoning allowance isn't available right now. I can still have a simple conversation."
          : "My reasoning helper isn't enabled yet. I can still have a simple conversation.",
      );
      return;
    }
    const request = task.session.context.request();
    if (!request) {
      this.deliver(
        task,
        "I don't have a complete question within my helper's context limit. Please end this conversation, tap again, and ask one short question.",
      );
      return;
    }
    let c: Config;
    try {
      c = config(this.configPath);
    } catch {
      this.finish(task, "Reasoning settings are invalid.");
      return;
    }
    const reservation: Reservation = {
      id: randomUUID(),
      day: dayAt(this.now(), c.timezone),
      startedAt: this.now(),
      amount: RESERVATION,
      prices: { ...PRICES },
    };
    task.reservation = reservation;
    this.ledger.reservations.push(reservation);
    const row = (this.ledger.days[reservation.day] ??= {
      spent: 0,
      attempts: 0,
    });
    row.attempts++;
    try {
      this.save();
    } catch {
      this.finish(task, "Reasoning accounting could not be saved.");
      return;
    }
    task.phase = "working";
    task.sentRevision = task.session.context.revision;
    this.state = "working";
    let abortListener!: () => void;
    const aborted = new Promise<never>((_, reject) => {
      abortListener = () => reject(new Error("Reasoning request canceled."));
      task.controller.signal.addEventListener("abort", abortListener, {
        once: true,
      });
    });
    try {
      const result = await Promise.race([
        this.provider.run({
          apiKey: task.session.apiKey,
          instructions: BACKEND_INSTRUCTIONS,
          context: request.context,
          signal: task.controller.signal,
          onResponseId: (id) => {
            if (!this.ledger.reservations.includes(reservation)) return;
            if (
              !responseId(id) ||
              (reservation.responseId && reservation.responseId !== id)
            ) {
              this.failClosed();
              throw new Error("Invalid reasoning response ID.");
            }
            reservation.responseId = id;
            this.save();
          },
        }),
        aborted,
      ]);
      this.reconcile(reservation, result);
      if (
        this.task !== task ||
        task.controller.signal.aborted ||
        task.phase !== "working"
      )
        return;
      const text = answerText(result);
      const answer = text && speakable(text);
      this.deliver(
        task,
        answer ??
          (result.status === "completed"
            ? "That answer was too long for a reliable voice reply. Please ask for one smaller part."
            : "I couldn't complete that reasoning request within its limits. Please try a smaller question."),
      );
    } catch (error) {
      if (error instanceof ReasoningRejected && !reservation.responseId) {
        this.ledger.reservations = this.ledger.reservations.filter(
          (r) => r !== reservation,
        );
        try {
          this.save();
        } catch {
          /* Fault already set. */
        }
      }
      if (
        this.task === task &&
        task.phase === "working" &&
        !task.controller.signal.aborted
      )
        this.deliver(
          task,
          "My reasoning helper couldn't finish that request. No action was performed.",
        );
    } finally {
      task.controller.signal.removeEventListener("abort", abortListener);
    }
  }

  private reconcile(reservation: Reservation, result: ReasoningResult) {
    if (!this.ledger.reservations.includes(reservation)) return;
    const usage = result.usage;
    const cached = usage?.input_tokens_details?.cached_tokens ?? 0;
    // Missing cache-write details receive the highest input rate, never a discount.
    const written =
      usage?.input_tokens_details?.cache_write_tokens ??
      (usage ? usage.input_tokens - cached : 0);
    if (
      !responseId(result.id) ||
      (reservation.responseId && result.id !== reservation.responseId) ||
      result.model !== "gpt-6-luna" ||
      (result.service_tier !== undefined &&
        result.service_tier !== "default") ||
      !usage ||
      !integer(usage.input_tokens) ||
      !integer(usage.output_tokens) ||
      !integer(cached) ||
      !integer(written) ||
      cached + written > usage.input_tokens ||
      usage.input_tokens > INPUT_TOKEN_LIMIT ||
      usage.output_tokens > MAX_OUTPUT
    ) {
      this.failClosed();
      throw new Error("Reasoning usage exceeded validated bounds.");
    }
    const p = reservation.prices;
    const cost =
      (usage.input_tokens - cached - written) * p.input +
      cached * p.cached +
      written * p.write +
      usage.output_tokens * p.output;
    if (!integer(cost) || cost > reservation.amount) {
      this.failClosed();
      throw new Error("Reasoning cost exceeded its reservation.");
    }
    const row = this.ledger.days[reservation.day];
    row.spent += cost;
    // Full charge on both dates at a boundary: no refund from rolling a clock/day.
    const today = dayAt(this.now(), config(this.configPath).timezone);
    if (today !== reservation.day)
      (this.ledger.days[today] ??= { spent: 0, attempts: 0 }).spent += cost;
    this.ledger.reservations = this.ledger.reservations.filter(
      (r) => r !== reservation,
    );
    try {
      this.save();
    } catch {
      this.ledger.reservations.push(reservation);
      throw new Error("Reasoning accounting could not be saved.");
    }
  }
}
