import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { randomBytes } from "node:crypto";
import { mkdtemp, rm, writeFile } from "node:fs/promises";
import { request as httpRequest } from "node:http";
import { createServer } from "node:net";
import { tmpdir } from "node:os";
import { join } from "node:path";

// Real production Next/core integration, isolated from the managed hub and key.
// The temporary environment file deliberately contains NO OpenAI API key.
const directory = await mkdtemp(join(tmpdir(), "robot-local-access-test-"));
const configPath = join(directory, "voice.env");
await writeFile(configPath, "ROBOT_VOICE_DAILY_MINUTES=0\n");
const token = randomBytes(32).toString("base64url");
const delay = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
async function freePort() {
  const server = createServer();
  await new Promise((resolve, reject) => {
    server.once("error", reject);
    server.listen(0, "127.0.0.1", resolve);
  });
  const port = server.address().port;
  await new Promise((resolve) => server.close(resolve));
  return port;
}
const port = await freePort();
let corePort = await freePort();
while (corePort === port) corePort = await freePort();
const base = `http://127.0.0.1:${port}`;
const core = `http://127.0.0.1:${corePort}`;
let service;
let output = "";
let streamController;
let slow;

async function startService() {
  output = "";
  service = spawn(process.execPath, ["scripts/run.mjs", "--production"], {
    env: {
      ...process.env,
      HOST: "127.0.0.1",
      PORT: String(port),
      CORE_PORT: String(corePort),
      ROBOT_LOCAL_TOKEN: token,
      ROBOT_VOICE_ENV_FILE: configPath,
      ROBOT_DATA_DIR: join(directory, "data"),
      ROBOT_MEMORY_DB: "",
      ROBOT_REMOTE_ACCESS_FILE: "",
      OPENAI_API_KEY: "",
    },
    windowsHide: true,
    stdio: ["ignore", "pipe", "pipe", "ipc"],
  });
  const capture = (chunk) => {
    output = (output + chunk).slice(-12000);
  };
  service.stdout.on("data", capture);
  service.stderr.on("data", capture);
  for (let attempt = 0; attempt < 120; attempt++) {
    if (service.exitCode !== null)
      throw new Error(`Auth test app exited: ${output}`);
    try {
      const response = await fetch(`${base}/api/health`, {
        signal: AbortSignal.timeout(1000),
      });
      if (response.ok && (await response.json()).ok === true) return;
    } catch {}
    await delay(200);
  }
  throw new Error(`Auth test startup timed out: ${output}`);
}
async function stopService() {
  if (!service || service.exitCode !== null) return;
  const child = service;
  const stopped = new Promise((resolve) => child.once("close", resolve));
  if (child.connected) child.send({ type: "shutdown" }, () => {});
  else child.kill();
  let timer;
  try {
    await Promise.race([
      stopped,
      new Promise((_, reject) => {
        timer = setTimeout(
          () => reject(new Error("Auth test shutdown timed out.")),
          15000,
        );
      }),
    ]);
  } finally {
    clearTimeout(timer);
  }
  service = undefined;
}
function call(path, { cookie, method = "GET", body, headers = {} } = {}) {
  return fetch(`${base}${path}`, {
    method,
    headers: {
      ...(cookie ? { Cookie: cookie } : {}),
      ...(method !== "GET"
        ? { Origin: base, "Content-Type": "application/json" }
        : {}),
      ...headers,
    },
    body: body === undefined ? undefined : JSON.stringify(body),
    signal: AbortSignal.timeout(15000),
  });
}
async function pair(value = token) {
  const response = await call("/api/local-access", {
    method: "POST",
    body: { token: value },
  });
  if (value !== token) return response;
  assert.equal(response.status, 200);
  const header = response.headers.get("set-cookie");
  assert.match(header, /HttpOnly/i);
  assert.match(header, /SameSite=strict/i);
  return header.split(";", 1)[0];
}
async function expectStatus(path, expected, options) {
  const response = await call(path, options);
  assert.equal(response.status, expected, `${path}: unexpected access status`);
  await response.arrayBuffer();
}
function rawStatus(path, headers) {
  return new Promise((resolve, reject) => {
    const request = httpRequest(`${base}${path}`, { headers }, (response) => {
      response.resume();
      response.once("end", () => resolve(response.statusCode));
    });
    request.once("error", reject);
    request.setTimeout(5000, () =>
      request.destroy(new Error("Raw access check timed out.")),
    );
    request.end();
  });
}

try {
  await startService();
  await expectStatus("/api/state", 401);
  await expectStatus("/api/events", 401);
  await expectStatus("/api/voice/status", 401);
  await expectStatus("/api/voice/capture", 401);
  await expectStatus("/api/voice/capture", 401, { method: "POST", body: {} });
  await expectStatus("/api/voice/capture/reset", 401, {
    method: "POST",
    body: { confirmed: true },
  });
  await expectStatus("/api/voice/session", 401, {
    method: "POST",
    body: { sdp: "fixture-offer", clientId: "test" },
  });
  assert.equal((await fetch(`${core}/api/state`)).status, 401);
  assert.equal((await fetch(`${core}/api/voice/status`)).status, 401);
  assert.equal((await pair("wrong-fixture-token")).status, 403);
  const cookie = await pair();
  await expectStatus("/api/state", 200, { cookie });
  // Node fetch normalizes Host; use HTTP directly to exercise spoofed headers.
  assert.equal(
    await rawStatus("/api/state", {
      Cookie: cookie,
      Host: `attacker.example:${port}`,
    }),
    403,
  );
  await expectStatus("/api/state", 403, {
    cookie,
    headers: { Origin: "https://attacker.example" },
  });
  await expectStatus("/api/command", 403, {
    cookie,
    method: "POST",
    body: { type: "mute", muted: true },
    headers: { Origin: "" },
  });
  const status = await (await call("/api/voice/status", { cookie })).json();
  assert.equal(status.configured, false);
  assert.equal(status.available, false);
  assert.equal(JSON.stringify(status).includes(token), false);
  await expectStatus("/api/voice/capture/reset", 403, {
    cookie,
    method: "POST",
    body: { confirmed: true },
    headers: { Origin: "https://attacker.example" },
  });
  await expectStatus("/api/voice/capture/reset", 400, {
    cookie,
    method: "POST",
    body: { confirmed: false },
  });
  await expectStatus("/api/voice/session", 409, {
    cookie,
    method: "POST",
    body: { sdp: "fixture-offer", clientId: "test" },
  });
  // Fixture lifecycle reports only: no browser microphone or provider is used.
  for (const [sequence, state] of [
    [1, "requesting"],
    [2, "live"],
  ]) {
    await expectStatus("/api/voice/capture", 200, {
      cookie,
      method: "POST",
      body: {
        clientId: "test",
        sequence,
        state,
        ready: false,
        inputLevel: 0,
        outputLevel: 0,
      },
    });
  }
  await expectStatus("/api/voice/session", 503, {
    cookie,
    method: "POST",
    body: { sdp: "fixture-offer", clientId: "test" },
  });
  await expectStatus("/api/voice/capture/reset", 400, {
    cookie,
    method: "POST",
    body: { confirmed: true },
  });
  await expectStatus("/api/voice/capture", 200, {
    cookie,
    method: "POST",
    body: {
      clientId: "test",
      sequence: 3,
      state: "off",
      ready: false,
      inputLevel: 0,
      outputLevel: 0,
    },
  });
  console.log(
    "PASS: unauthenticated state/SSE/voice, external hosts/origins and invalid pairing are blocked.",
  );

  streamController = new AbortController();
  const stream = await fetch(`${base}/api/events`, {
    headers: { Cookie: cookie },
    signal: streamController.signal,
  });
  assert.equal(stream.status, 200);
  const reader = stream.body.getReader();
  await reader.read();
  const drained = (async () => {
    try {
      while (!(await reader.read()).done) {}
    } catch {
      /* Revocation aborts the stream. */
    }
    return true;
  })();
  // Hold a valid request open while revoking its cookie. It must be checked
  // again after the complete body arrives, before forwarding any command.
  const payload = JSON.stringify({ type: "mute", muted: true });
  const slowResponse = new Promise((resolve, reject) => {
    slow = httpRequest(
      `${base}/api/command`,
      {
        method: "POST",
        headers: {
          Cookie: cookie,
          Origin: base,
          "Content-Type": "application/json",
          "Content-Length": Buffer.byteLength(payload),
        },
      },
      (response) => {
        response.resume();
        response.once("end", () => resolve(response.statusCode));
      },
    );
    slow.once("error", reject);
    slow.setTimeout(10000, () =>
      slow.destroy(new Error("Slow-body test timed out.")),
    );
    slow.write(payload.slice(0, 5));
  });
  await delay(150);
  await expectStatus("/api/local-access", 200, { cookie, method: "DELETE" });
  slow.end(payload.slice(5));
  assert.equal(await slowResponse, 401);
  assert.equal(
    await Promise.race([drained, delay(5000).then(() => false)]),
    true,
    "Revoked SSE must close without waiting for its 15-second heartbeat.",
  );
  await expectStatus("/api/state", 401, { cookie });
  await expectStatus("/api/voice/status", 401, { cookie });
  const nextCookie = await pair();
  const state = await (await call("/api/state", { cookie: nextCookie })).json();
  assert.equal(
    state.devices.mic.muted,
    false,
    "Slow revoked command must not reach the core.",
  );
  console.log(
    "PASS: revocation closes open SSE, rejects a delayed command and blocks subsequent access.",
  );

  await stopService();
  await startService();
  await expectStatus("/api/state", 401, { cookie });
  await expectStatus("/api/state", 401, { cookie: nextCookie });
  const restartedCookie = await pair();
  await expectStatus("/api/state", 200, { cookie: restartedCookie });
  console.log(
    "PASS: process restart invalidates old cookies; local pairing still works.",
  );
  console.log(
    "Local access integration passed; no OpenAI API requests or real secret files used.",
  );
} finally {
  slow?.destroy();
  streamController?.abort();
  await stopService();
  await rm(directory, { recursive: true, force: true });
}
