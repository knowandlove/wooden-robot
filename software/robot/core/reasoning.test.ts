import test from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync, readFileSync, writeFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { ReasoningManager } from "./reasoning";
import {
  ReasoningContext,
  BACKEND_INSTRUCTIONS,
  FRAMING_TOKEN_RESERVE,
  speakable,
} from "./reasoning-context";
import {
  OpenAIReasoningProvider,
  ReasoningRejected,
  type ReasoningProvider,
  type ReasoningResult,
} from "./reasoning-provider";
import type { VoiceContextEvent } from "./voice-provider";
const wait = (ms = 10) => new Promise((resolve) => setTimeout(resolve, ms));
const result = (
  id = "resp_test",
  text = "Two plus two is four.",
): ReasoningResult => ({
  id,
  model: "gpt-6-luna",
  service_tier: "default",
  status: "completed",
  output: [
    {
      type: "message",
      role: "assistant",
      status: "completed",
      content: [{ type: "output_text", text }],
    },
  ],
  usage: {
    input_tokens: 2000,
    output_tokens: 100,
    input_tokens_details: { cached_tokens: 500, cache_write_tokens: 1000 },
  },
});
class FakeProvider implements ReasoningProvider {
  calls: Array<Parameters<ReasoningProvider["run"]>[0]> = [];
  completes: Array<(value: ReasoningResult) => void> = [];
  rejects: Array<(error: Error) => void> = [];
  async run(input: Parameters<ReasoningProvider["run"]>[0]) {
    this.calls.push(input);
    return new Promise<ReasoningResult>((resolve, reject) => {
      this.completes.push(resolve);
      this.rejects.push(reject);
    });
  }
}
function fixture(
  options: { settings?: string; workMs?: number; ackMs?: number } = {},
) {
  const directory = mkdtempSync(join(tmpdir(), "robot-reasoning-test-"));
  const configPath = join(directory, "fixture.env");
  const provider = new FakeProvider();
  let time = Date.UTC(2026, 11, 4, 12);
  const configure = (
    extra = options.settings ?? "ROBOT_REASONING_ENABLED=true\n",
  ) => writeFileSync(configPath, `ROBOT_VOICE_TIMEZONE=UTC\n${extra}`);
  configure();
  const make = () =>
    new ReasoningManager({
      dataDirectory: directory,
      configPath,
      provider,
      now: () => time,
      settleMs: 2,
      workMs: options.workMs ?? 1000,
      ackMs: options.ackMs ?? 100,
    });
  const manager = make();
  const sent: VoiceContextEvent[] = [];
  let event = 0;
  const begin = (m = manager) =>
    m.beginSession({
      id: "local_session",
      apiKey: "fixture-not-real",
      deadline: time + 300000,
      send: (e) => sent.push(e),
      onActivity() {},
    });
  begin();
  const user = (delta: string, start = ++event * 100) =>
    manager.event({
      type: "session.input_transcript.delta",
      event_id: `input_${event++}`,
      delta,
      start_ms: start,
      end_ms: start + 50,
    });
  const delegate = (id = `del_${event++}`) =>
    manager.event({
      type: "session.delegation.created",
      event_id: `event_${id}`,
      offset_ms: 2000,
      delegation: { id, target: "client" },
    });
  return {
    directory,
    configPath,
    provider,
    manager,
    sent,
    configure,
    make,
    begin,
    user,
    delegate,
    advance: (ms: number) => {
      time += ms;
    },
    setTime: (value: number) => {
      time = value;
    },
    cleanup: () => {
      manager.endSession();
      rmSync(directory, { recursive: true, force: true });
    },
  };
}

test("disabled by default; delegation gets an explanation without spending or closing", async () => {
  const f = fixture({ settings: "" });
  try {
    f.user("What is two plus two?");
    f.delegate();
    await wait();
    assert.equal(f.provider.calls.length, 0);
    assert.equal(f.manager.status().enabled, false);
    assert.match(f.sent[0].content, /isn't enabled/);
    assert.equal(f.manager.status().usedDollars, 0);
  } finally {
    f.cleanup();
  }
});

test("real work state, correlated ACK, exact cache accounting and no transcripts on disk", async () => {
  const f = fixture();
  try {
    f.user("What is two plus two?");
    f.delegate("del_first");
    f.delegate("del_first");
    await wait();
    assert.equal(f.provider.calls.length, 1);
    assert.equal(f.manager.status().working, true);
    assert.equal(f.manager.status().reservedDollars, 0.002);
    assert.match(f.provider.calls[0].context, /two plus two/);
    f.provider.calls[0].onResponseId("resp_test");
    f.provider.completes[0](result());
    await wait();
    assert.equal(f.sent.length, 1);
    assert.equal(f.sent[0].delegation_id, "del_first");
    assert.equal(f.manager.status().working, false);
    assert.equal(f.manager.status().state, "delivering");
    assert.equal(f.manager.status().usedDollars, 0.00023);
    f.manager.event({
      type: "session.commentary.appended",
      client_event_id: "wrong_id",
    });
    assert.equal(f.manager.status().state, "delivering");
    f.manager.event({
      type: "session.commentary.appended",
      client_event_id: f.sent[0].event_id,
    });
    assert.equal(f.manager.status().state, "idle");
    const disk = readFileSync(
      join(f.directory, "reasoning-usage.json"),
      "utf8",
    );
    assert.doesNotMatch(
      disk,
      /two plus two|fixture-not-real|Two plus|transcript|instructions/,
    );
  } finally {
    f.cleanup();
  }
});

test("new delegation supersedes and aborts old work; late old answer cannot speak or refund", async () => {
  const f = fixture();
  try {
    f.user("What is two plus two?");
    f.delegate("del_old");
    await wait();
    f.user("Actually, three plus three.");
    f.delegate("del_new");
    await wait();
    assert.equal(f.provider.calls.length, 2);
    assert.equal(f.provider.calls[0].signal.aborted, true);
    f.provider.completes[0](result("resp_old", "Old answer."));
    await wait();
    assert.equal(f.sent.length, 0);
    f.provider.completes[1](result("resp_new", "Three plus three is six."));
    await wait();
    assert.equal(f.sent.length, 1);
    assert.equal(f.sent[0].delegation_id, "del_new");
    assert.equal(f.manager.status().reservedDollars, 0.002);
    assert.equal(f.manager.status().uncertain, true);
  } finally {
    f.cleanup();
  }
});

test("backchannels retain work; substantive corrections block racing results", async () => {
  const f = fixture();
  try {
    f.user("Explain two plus two.");
    f.delegate();
    await wait();
    f.user("mm-hmm");
    await wait();
    assert.equal(f.provider.calls[0].signal.aborted, false);
    f.user("No, I meant three.");
    f.provider.completes[0](result());
    await wait();
    assert.equal(f.sent.length, 0);
    assert.equal(f.manager.status().working, false);
  } finally {
    f.cleanup();
  }
});

test("end/mute equivalent cancels work and erases session context", async () => {
  const f = fixture();
  try {
    f.user("A private fixture request.");
    f.delegate();
    await wait();
    f.manager.endSession("local_session");
    assert.equal(f.provider.calls[0].signal.aborted, true);
    f.provider.completes[0](result());
    await wait();
    assert.equal(f.sent.length, 0);
    f.begin();
    f.delegate();
    await wait();
    assert.equal(f.provider.calls.length, 1);
    assert.match(f.sent[0].content, /ask one short question/);
  } finally {
    f.cleanup();
  }
});

test("timeout aborts once, retains uncertain reservation, reports failure and never retries", async () => {
  const f = fixture({ workMs: 25 });
  try {
    f.user("A difficult question.");
    f.delegate();
    await wait(40);
    assert.equal(f.provider.calls[0].signal.aborted, true);
    assert.equal(f.provider.calls.length, 1);
    assert.equal(f.manager.status().working, false);
    assert.match(f.sent[0].content, /in time/);
    assert.equal(f.manager.status().reservedDollars, 0.002);
    f.provider.completes[0](result());
    await wait();
    assert.equal(f.sent.length, 1);
  } finally {
    f.cleanup();
  }
});

test("ACK loss does not resend an answer or imply it was spoken", async () => {
  const f = fixture({ ackMs: 10 });
  try {
    f.user("Calculate four.");
    f.delegate();
    await wait();
    f.provider.completes[0](result());
    await wait(30);
    assert.equal(f.sent.length, 1);
    assert.equal(f.manager.status().state, "failed");
    assert.match(f.manager.status().message!, /did not confirm delivery/);
  } finally {
    f.cleanup();
  }
});

test("held answer and repeated backchannels cannot duplicate commentary; late errors stay correlated", async () => {
  const f = fixture();
  try {
    f.user("Calculate two plus two.");
    f.delegate("del_old");
    await wait();
    f.user("mm-hmm");
    f.provider.completes[0](result());
    await wait();
    assert.equal(f.sent.length, 1);
    const oldId = f.sent[0].event_id;
    f.user("okay");
    await wait();
    assert.equal(f.sent.length, 1);
    f.user("Calculate three plus three.");
    f.delegate("del_new");
    await wait();
    assert.equal(f.manager.status().working, true);
    assert.equal(
      f.manager.event({
        type: "error",
        error: { client_event_id: oldId, code: "invalid_request" },
      }),
      true,
    );
    assert.equal(f.manager.status().working, true);
  } finally {
    f.cleanup();
  }
});

test("expired session or reduced allowance cannot start or retain work", async () => {
  const f = fixture();
  try {
    f.advance(301000);
    f.user("A late question.");
    f.delegate();
    await wait();
    assert.equal(f.provider.calls.length, 0);
    f.begin();
    f.user("A new question.");
    f.delegate();
    await wait();
    assert.equal(f.provider.calls.length, 1);
    f.configure(
      "ROBOT_REASONING_ENABLED=true\nROBOT_REASONING_DAILY_DOLLARS=0\n",
    );
    f.manager.checkLimits();
    assert.equal(f.provider.calls[0].signal.aborted, true);
    assert.equal(f.manager.status().remainingDollars, 0);
  } finally {
    f.cleanup();
  }
});

test("rejected request releases money but not attempt; incomplete answer charges without false success", async () => {
  const f = fixture();
  try {
    f.user("Question one.");
    f.delegate();
    await wait();
    f.provider.rejects[0](new ReasoningRejected());
    await wait();
    assert.equal(f.manager.status().reservedDollars, 0);
    assert.equal(f.manager.status().attempts, 1);
    f.manager.event({
      type: "session.commentary.appended",
      client_event_id: f.sent[0].event_id,
    });
    f.user("Question two.");
    f.delegate();
    await wait();
    f.provider.completes[1]({ ...result("resp_two"), status: "incomplete" });
    await wait();
    assert.match(f.sent[1].content, /couldn't complete/);
    assert.ok(f.manager.status().usedDollars > 0);
  } finally {
    f.cleanup();
  }
});

test("unknown bills survive restart and midnight; daily attempts and reloaded cap gate requests", async () => {
  const f = fixture({
    settings:
      "ROBOT_REASONING_ENABLED=true\nROBOT_REASONING_DAILY_DOLLARS=0.002\n",
  });
  let recovered: ReasoningManager | undefined;
  try {
    f.user("A question.");
    f.delegate();
    await wait();
    f.provider.rejects[0](new Error("Network lost"));
    await wait();
    f.manager.endSession();
    recovered = f.make();
    assert.equal(recovered.status().uncertain, true);
    assert.equal(recovered.status().available, false);
    f.advance(86400000);
    assert.equal(recovered.status().remainingDollars, 0);
    assert.equal(recovered.status().available, false);
    f.configure(
      "ROBOT_REASONING_ENABLED=true\nROBOT_REASONING_DAILY_DOLLARS=0.25\nROBOT_REASONING_DAILY_ATTEMPTS=0\n",
    );
    assert.equal(recovered.status().available, false);
    f.configure(
      "ROBOT_REASONING_ENABLED=true\nROBOT_REASONING_DAILY_DOLLARS=NaN\n",
    );
    assert.equal(recovered.status().enabled, false);
  } finally {
    recovered?.endSession();
    f.cleanup();
  }
});

test("malformed/oversized usage fails closed durably without refund", async () => {
  const f = fixture();
  let recovered: ReasoningManager | undefined;
  try {
    f.user("A question.");
    f.delegate();
    await wait();
    f.provider.completes[0]({
      ...result(),
      usage: { input_tokens: 6001, output_tokens: 10 },
    });
    await wait();
    assert.equal(f.manager.status().available, false);
    assert.equal(f.manager.status().reservedDollars, 0.002);
    f.manager.endSession();
    recovered = f.make();
    assert.equal(recovered.status().available, false);
    assert.match(recovered.status().message!, /accounting needs review/);
  } finally {
    recovered?.endSession();
    f.cleanup();
  }
});

test("midnight cancels ongoing work without resetting the reservation", async () => {
  const f = fixture();
  try {
    f.setTime(Date.UTC(2026, 11, 4, 23, 59, 59));
    f.begin();
    f.user("Question at midnight.");
    f.delegate();
    await wait();
    f.advance(2000);
    f.manager.checkLimits();
    assert.equal(f.provider.calls[0].signal.aborted, true);
    assert.equal(f.manager.status().reservedDollars, 0.002);
  } finally {
    f.cleanup();
  }
});

test("UTF-8 bounds include framing; duplicate fragments and oversized current request cannot sneak through", () => {
  const context = new ReasoningContext();
  const event = {
    type: "session.input_transcript.delta",
    event_id: "a",
    delta: "你好 👋",
    start_ms: 10,
    end_ms: 20,
  };
  context.add(event);
  context.add(event);
  const request = context.request()!;
  assert.equal(context.revision, 1);
  assert.equal(
    request.tokenBound,
    Buffer.byteLength(BACKEND_INSTRUCTIONS) +
      Buffer.byteLength(request.context) +
      FRAMING_TOKEN_RESERVE,
  );
  assert.ok(request.tokenBound <= 6000);
  context.add({ ...event, event_id: "b", delta: "界".repeat(3000) });
  assert.equal(context.request(), undefined);
  assert.equal(speakable("界".repeat(161)), undefined);
  assert.ok(speakable("界".repeat(160)));
});

test("corrupt persisted accounting fails closed", () => {
  const f = fixture();
  try {
    writeFileSync(join(f.directory, "reasoning-usage.json"), "{broken");
    const manager = f.make();
    assert.equal(manager.status().available, false);
    assert.equal(manager.status().uncertain, true);
  } finally {
    f.cleanup();
  }
});

test("lost input stays unusable until a fresh session, despite assistant backchannels", () => {
  const c = new ReasoningContext();
  c.add({
    type: "session.input_transcript.delta",
    event_id: "old",
    delta: "Old question.",
    start_ms: 0,
    end_ms: 10,
  });
  c.add({
    type: "session.input_transcript.delta",
    event_id: "bad",
    delta: "x".repeat(16001),
    start_ms: 20,
    end_ms: 30,
  });
  assert.equal(c.request(), undefined);
  c.add({
    type: "session.output_transcript.delta",
    event_id: "clarification",
    delta: "Please repeat.",
    start_ms: 40,
    end_ms: 50,
  });
  assert.equal(c.request(), undefined);
  c.add({
    type: "session.input_transcript.delta",
    event_id: "new",
    delta: "New question.",
    start_ms: 60,
    end_ms: 70,
  });
  assert.equal(c.request(), undefined);
  const fresh = new ReasoningContext();
  fresh.add({
    type: "session.input_transcript.delta",
    event_id: "fresh",
    delta: "New question.",
    start_ms: 0,
    end_ms: 10,
  });
  assert.match(fresh.request()!.context, /New question/);
  assert.doesNotMatch(fresh.request()!.context, /Old question/);
});

test("malformed or oversized new input immediately invalidates a racing old answer", async () => {
  for (const invalid of [
    {
      event_id: "oversized",
      delta: "x".repeat(16001),
      start_ms: 100,
      end_ms: 110,
    },
    {
      event_id: "bad_time",
      delta: "Actually, another request.",
      start_ms: NaN,
      end_ms: 110,
    },
    { delta: "Actually, another request.", start_ms: 100, end_ms: 110 },
  ]) {
    const f = fixture();
    try {
      f.user("Old question.");
      f.delegate();
      await wait();
      assert.equal(f.manager.status().working, true);
      f.manager.event({ type: "session.input_transcript.delta", ...invalid });
      assert.equal(f.provider.calls[0].signal.aborted, true);
      f.provider.completes[0](
        result("resp_old", "The old answer must never be spoken."),
      );
      await wait();
      assert.equal(f.sent.length, 1);
      assert.match(f.sent[0].content, /missed part/);
      assert.doesNotMatch(f.sent[0].content, /old answer/);
      assert.equal(f.manager.status().working, false);
    } finally {
      f.cleanup();
    }
  }
});

test("assistant backchannel cannot make an oversized request lose its earlier constraints", async () => {
  const f = fixture();
  try {
    f.user(
      "Critical constraint: I am allergic to shellfish. " +
        "Context. ".repeat(550),
    );
    f.manager.event({
      type: "session.output_transcript.delta",
      event_id: "backchannel",
      delta: "Mm-hmm.",
      start_ms: 500,
      end_ms: 600,
    });
    f.user("Now suggest a dinner.");
    f.delegate();
    await wait();
    assert.equal(f.provider.calls.length, 0);
    assert.match(f.sent[0].content, /context limit/);
    assert.equal(f.manager.status().usedDollars, 0);
  } finally {
    f.cleanup();
  }
});

test("Responses adapter sends bounded no-tool request and parses split SSE without exposing partial reasoning", async () => {
  const original = globalThis.fetch;
  let body: Record<string, unknown> | undefined;
  let known: string | undefined;
  globalThis.fetch = (async (_url, init) => {
    body = JSON.parse(String(init?.body));
    const events = [
      { type: "response.created", response: { id: "resp_test" } },
      { type: "response.output_text.delta", delta: "ignore partial" },
      { type: "response.completed", response: result() },
    ];
    const data = events
      .map((event) => `data: ${JSON.stringify(event)}\r\n\r\n`)
      .join("");
    const encoded = new TextEncoder().encode(data);
    return new Response(
      new ReadableStream({
        start(controller) {
          for (let i = 0; i < encoded.length; i += 7)
            controller.enqueue(encoded.slice(i, i + 7));
          controller.close();
        },
      }),
      { headers: { "content-type": "text/event-stream" } },
    );
  }) as typeof fetch;
  try {
    const answer = await new OpenAIReasoningProvider().run({
      apiKey: "not-real",
      instructions: "test",
      context: "question",
      signal: new AbortController().signal,
      onResponseId: (id) => {
        known = id;
      },
    });
    assert.equal(known, "resp_test");
    assert.equal(answer.status, "completed");
    assert.equal(body!.model, "gpt-6-luna");
    assert.equal(body!.store, false);
    assert.equal(body!.background, false);
    assert.equal(body!.max_output_tokens, 2048);
    assert.deepEqual(body!.tools, []);
    assert.equal(body!.tool_choice, "none");
    assert.equal(body!.service_tier, "default");
  } finally {
    globalThis.fetch = original;
  }
});
