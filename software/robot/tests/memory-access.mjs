import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { randomBytes } from "node:crypto";
import { existsSync } from "node:fs";
import { mkdtemp, rm, writeFile } from "node:fs/promises";
import { request as httpRequest } from "node:http";
import { createConnection, createServer } from "node:net";
import { tmpdir } from "node:os";
import { basename, dirname, join, resolve } from "node:path";

// Run after the production build: node tests/memory-access.mjs.
// --core-only checks the no-token storage boundary without a Next build.
// All HTTP targets are loopback. Tailscale identity headers are simulated at
// its trusted local upstream, not sent to a real tailnet or identity provider.
const directory = await mkdtemp(join(tmpdir(), "robot-memory-access-test-"));
const accessFile = join(directory, "access.env");
const databaseFile = join(directory, "memory.sqlite3");
const closedDatabase = join(directory, "must-stay-closed.sqlite3");
const token = randomBytes(32).toString("base64url");
const remoteOrigin = "https://robot.fixture.ts.net";
const remoteHost = "robot.fixture.ts.net";
const owner = "owner@example.invalid";
const readPaths = [
  "/api/memory",
  "/api/memory/revision",
  "/api/memory/records/00000000-0000-4000-8000-000000000000",
];
const delay = (milliseconds) =>
  new Promise((done) => setTimeout(done, milliseconds));
// New private options cannot leak in from an operator's managed-hub shell.
const environment = Object.fromEntries(
  Object.entries(process.env).filter(
    ([name]) => !/^(ROBOT_|OPENAI_|CORE_|HOST$|PORT$)/.test(name),
  ),
);
let service;
let output = "";
let webPort;
let corePort;

async function freePort() {
  const server = createServer();
  await new Promise((done, reject) => {
    server.once("error", reject);
    server.listen(0, "127.0.0.1", done);
  });
  const port = server.address().port;
  await new Promise((done) => server.close(done));
  return port;
}

function request(port, path, { method = "GET", headers = {}, body } = {}) {
  // Use node:http so Host is preserved exactly; never resolve the fake hostname.
  return new Promise((done, reject) => {
    const payload = body === undefined ? undefined : JSON.stringify(body);
    const outgoing = httpRequest(
      {
        hostname: "127.0.0.1",
        port,
        path,
        method,
        headers: {
          ...(payload === undefined
            ? {}
            : {
                "Content-Type": "application/json",
                "Content-Length": Buffer.byteLength(payload),
              }),
          ...Object.fromEntries(
            Object.entries(headers).filter(([, value]) => value !== null),
          ),
        },
      },
      (response) => {
        const parts = [];
        response.on("data", (part) => parts.push(part));
        response.once("error", reject);
        response.once("end", () =>
          done({
            status: response.statusCode,
            headers: response.headers,
            text: Buffer.concat(parts).toString("utf8"),
            json() {
              return JSON.parse(this.text);
            },
          }),
        );
      },
    );
    outgoing.once("error", reject);
    outgoing.setTimeout(15000, () =>
      outgoing.destroy(new Error("Memory access request timed out.")),
    );
    outgoing.end(payload);
  });
}

function call(
  path,
  { remote = false, cookie, method = "GET", headers = {}, body } = {},
) {
  return request(webPort, path, {
    method,
    body,
    headers: {
      ...(remote ? { Host: remoteHost, "Tailscale-User-Login": owner } : {}),
      ...(method === "GET"
        ? {}
        : { Origin: remote ? remoteOrigin : `http://127.0.0.1:${webPort}` }),
      ...(cookie ? { Cookie: cookie } : {}),
      ...headers,
    },
  });
}

async function expectStatus(path, expected, options) {
  const response = await call(path, options);
  assert.equal(response.status, expected, `${path}: unexpected access status`);
  return response;
}

function sessionCookie(response, secure) {
  const header = response.headers["set-cookie"]?.[0];
  assert.equal(
    typeof header,
    "string",
    "Sign-in must issue its session cookie.",
  );
  assert.match(header, /^robot_local_session=/);
  assert.match(header, /; HttpOnly/i);
  assert.match(header, /; SameSite=strict/i);
  assert.equal(/; Secure(?:;|$)/i.test(header), secure);
  assert.doesNotMatch(header, /; Domain=/i);
  return header.split(";", 1)[0];
}

async function pair(remote = false) {
  return sessionCookie(
    await expectStatus("/api/local-access", 200, {
      remote,
      method: "POST",
      body: remote ? { signIn: true } : { token },
    }),
    remote,
  );
}

async function start(managed) {
  corePort = await freePort();
  do {
    webPort = await freePort();
  } while (webPort === corePort);
  output = "";
  const args = managed
    ? ["scripts/run.mjs", "--production"]
    : [
        "--import",
        "./scripts/managed-child.mjs",
        "--import",
        "tsx",
        "core/server.ts",
      ];
  service = spawn(process.execPath, args, {
    env: {
      ...environment,
      HOST: "0.0.0.0", // Deliberately hostile; the actual managed bind must be narrowed.
      PORT: String(webPort),
      CORE_PORT: String(corePort),
      ROBOT_LOCAL_TOKEN: managed ? token : "",
      ROBOT_REMOTE_ACCESS_FILE: managed ? accessFile : "",
      ROBOT_MEMORY_DB: managed ? databaseFile : closedDatabase,
      ROBOT_LOOPBACK_BOUND: "caller-must-not-control-this",
      ROBOT_DATA_DIR: join(
        directory,
        managed ? "paired-data" : "simulator-data",
      ),
      ROBOT_VOICE_ENV_FILE: "",
      OPENAI_API_KEY: "",
    },
    windowsHide: true,
    stdio: ["ignore", "pipe", "pipe", "ipc"],
  });
  const capture = (part) => {
    output = (output + part).slice(-12000);
  };
  service.stdout.on("data", capture);
  service.stderr.on("data", capture);
  service.on("error", (error) => {
    output += error.message;
  });
  for (let attempt = 0; attempt < 120; attempt++) {
    if (service.exitCode !== null)
      throw new Error(
        `Memory test app exited: ${output.replaceAll(token, "[fixture token]")}`,
      );
    try {
      if (
        (await request(managed ? webPort : corePort, "/api/health")).status ===
        200
      )
        return;
    } catch {}
    await delay(200);
  }
  throw new Error(
    `Memory test app startup timed out: ${output.replaceAll(token, "[fixture token]")}`,
  );
}

async function stop() {
  if (!service || service.exitCode !== null) {
    service = undefined;
    return;
  }
  const child = service;
  const stopped = new Promise((done) => child.once("close", done));
  if (child.connected) child.send({ type: "shutdown" }, () => {});
  else child.kill();
  let timer;
  try {
    await Promise.race([
      stopped,
      new Promise((_, reject) => {
        timer = setTimeout(
          () => reject(new Error("Memory test app shutdown timed out.")),
          15000,
        );
      }),
    ]);
    service = undefined;
  } finally {
    clearTimeout(timer);
  }
}

async function assertLoopbackOnly(port) {
  const outcome = await new Promise((done) => {
    const socket = createConnection({ host: "127.0.0.2", port });
    socket.once("connect", () => {
      socket.destroy();
      done("connected");
    });
    socket.once("error", (error) => done(error.code));
    socket.setTimeout(3000, () => {
      socket.destroy();
      done("timeout");
    });
  });
  assert.equal(
    outcome,
    "ECONNREFUSED",
    "A private listener must reject a different loopback address; HOST=0.0.0.0 would accept it.",
  );
}

function confirmation(proposal) {
  return {
    proposalId: proposal.id,
    fingerprint: proposal.fingerprint,
    confirmed: true,
  };
}

try {
  await writeFile(
    accessFile,
    `ROBOT_REMOTE_ORIGIN=${remoteOrigin}\nROBOT_REMOTE_OWNER_LOGIN=${owner}\n`,
  );
  await start(false);
  const status = await request(corePort, "/api/memory/status");
  assert.equal(status.status, 200);
  assert.equal(status.json().available, false);
  const forged = {
    "x-robot-session-id": "A".repeat(32),
    "x-robot-local-token": "forged",
  };
  for (const path of readPaths)
    assert.equal(
      (await request(corePort, path, { headers: forged })).status,
      503,
    );
  for (const path of ["/api/memory/proposals", "/api/memory/confirm"])
    assert.equal(
      (
        await request(corePort, path, {
          method: "POST",
          headers: forged,
          body: {},
        })
      ).status,
      503,
    );
  assert.equal(
    existsSync(closedDatabase),
    false,
    "No-token simulator must not open its configured private memory database.",
  );
  await stop();
  console.log(
    "PASS: no-token simulator refuses memory reads/writes and never opens the configured database.",
  );

  if (!process.argv.includes("--core-only")) {
    await start(true);
    await assertLoopbackOnly(webPort);
    await assertLoopbackOnly(corePort);
    for (const path of ["/api/memory/status", ...readPaths])
      await expectStatus(path, 401);
    for (const path of ["/api/memory/proposals", "/api/memory/confirm"])
      await expectStatus(path, 401, {
        method: "POST",
        body: {},
        headers: forged,
      });
    assert.equal(
      (await request(corePort, "/api/memory", { headers: forged })).status,
      401,
    );
    assert.equal(
      (
        await request(corePort, "/api/memory", {
          headers: { "x-robot-local-token": token },
        })
      ).status,
      401,
      "The core bridge secret alone cannot supply an owner session.",
    );
    await expectStatus("/api/local-access", 403, {
      method: "POST",
      body: { token: "incorrect-fixture" },
    });
    const local = await pair();
    const remoteGate = (
      await expectStatus("/api/local-access", 200, { remote: true })
    ).json();
    assert.equal(remoteGate.mode, "tailscale");
    assert.equal(remoteGate.authenticated, false);
    for (const headers of [
      { "Tailscale-User-Login": null },
      { "Tailscale-User-Login": "" },
      { "Tailscale-User-Login": "someone-else@example.invalid" },
      { Host: "other.fixture.ts.net" },
      { Host: "attacker.example.invalid", "X-Forwarded-Host": remoteHost },
      { Origin: "https://attacker.example.invalid" },
      { "Sec-Fetch-Site": "cross-site" },
    ]) {
      await expectStatus("/api/local-access", 403, { remote: true, headers });
      await expectStatus("/api/local-access", 403, {
        remote: true,
        method: "POST",
        body: { signIn: true },
        headers,
      });
    }
    await expectStatus("/api/local-access", 403, {
      remote: true,
      method: "POST",
      body: { signIn: true },
      headers: { Origin: null },
    });
    await expectStatus("/api/local-access", 403, {
      remote: true,
      method: "POST",
      body: { signIn: false },
    });
    const remote = await pair(true);
    await expectStatus("/api/memory", 401, { cookie: remote });
    await expectStatus("/api/memory", 401, { remote: true, cookie: local });
    await expectStatus("/api/memory", 200, { cookie: local });
    await expectStatus("/api/memory", 200, { remote: true, cookie: remote });
    console.log(
      "PASS: managed HOST is forced to loopback; local/remote sign-in requires exact identity/origin and cookies cannot cross audiences.",
    );

    const content =
      "Test fixture: spare parts are in the workshop drawer.\nKeep this second line exactly.";
    const add = { operation: "add", content };
    for (const headers of [
      { Origin: "" },
      { Origin: "https://attacker.example.invalid" },
      { "Sec-Fetch-Site": "cross-site" },
    ])
      await expectStatus("/api/memory/proposals", 403, {
        method: "POST",
        cookie: local,
        body: add,
        headers,
      });
    // Browser-supplied owner headers must be overwritten with the verified
    // remote cookie nonce, otherwise the local session could steal this preview.
    const localNonce = local.slice(local.indexOf("=") + 1).split(".")[0];
    const proposal = (
      await expectStatus("/api/memory/proposals", 200, {
        method: "POST",
        remote: true,
        cookie: remote,
        body: add,
        headers: {
          "x-robot-session-id": localNonce,
          "x-robot-local-token": "forged",
        },
      })
    ).json();
    assert.equal(proposal.afterContent, content);
    assert.equal(
      (await expectStatus("/api/memory", 200, { cookie: local })).json().total,
      0,
      "Preview must not save.",
    );
    const commit = confirmation(proposal);
    await expectStatus("/api/memory/confirm", 401, {
      method: "POST",
      body: commit,
    });
    await expectStatus("/api/memory/confirm", 403, {
      method: "POST",
      cookie: local,
      body: commit,
    });
    const remoteOtherSession = await pair(true);
    await expectStatus("/api/memory/confirm", 403, {
      method: "POST",
      remote: true,
      cookie: remoteOtherSession,
      body: commit,
    });
    await expectStatus("/api/memory/confirm", 400, {
      method: "POST",
      remote: true,
      cookie: remote,
      body: { ...commit, confirmed: false },
    });
    await expectStatus("/api/memory/confirm", 409, {
      method: "POST",
      remote: true,
      cookie: remote,
      body: { ...commit, fingerprint: "0".repeat(64) },
    });
    const saved = (
      await expectStatus("/api/memory/confirm", 200, {
        method: "POST",
        remote: true,
        cookie: remote,
        body: commit,
      })
    ).json();
    assert.equal(saved.memory.content, content);
    assert.equal(saved.memory.source.kind, "owner_app");
    await expectStatus("/api/memory/confirm", 410, {
      method: "POST",
      remote: true,
      cookie: remote,
      body: commit,
    });
    console.log(
      "PASS: exact preview is unsaved until confirmation; forged identity, another owner session, altered preview and replay cannot commit it.",
    );

    const pending = (
      await expectStatus("/api/memory/proposals", 200, {
        method: "POST",
        remote: true,
        cookie: remote,
        body: {
          operation: "add",
          content: "This revoked preview must never be saved.",
        },
      })
    ).json();
    const renewedRemote = sessionCookie(
      await expectStatus("/api/local-access", 200, {
        remote: true,
        cookie: remote,
      }),
      true,
    );
    await expectStatus("/api/local-access", 200, {
      method: "DELETE",
      remote: true,
      cookie: remote,
    });
    for (const cookie of [remote, renewedRemote]) {
      await expectStatus("/api/memory", 401, { remote: true, cookie });
      await expectStatus("/api/memory/confirm", 401, {
        method: "POST",
        remote: true,
        cookie,
        body: confirmation(pending),
      });
    }
    const signedInAgain = await pair(true);
    await expectStatus("/api/memory/confirm", 403, {
      method: "POST",
      remote: true,
      cookie: signedInAgain,
      body: confirmation(pending),
    });
    assert.equal(
      (await expectStatus("/api/memory", 200, { cookie: local })).json().total,
      1,
    );
    const renewedLocal = sessionCookie(
      await expectStatus("/api/local-access", 200, { cookie: local }),
      false,
    );
    await expectStatus("/api/local-access", 200, {
      method: "DELETE",
      cookie: local,
    });
    for (const cookie of [local, renewedLocal])
      await expectStatus("/api/memory", 401, { cookie });
    console.log(
      "PASS: local and remote logout revoke renewed cookies; signing in again cannot reuse the old confirmation.",
    );

    const beforeRestart = await pair();
    await stop();
    await start(true);
    await expectStatus("/api/memory", 401, { cookie: beforeRestart });
    await expectStatus("/api/memory", 401, {
      remote: true,
      cookie: signedInAgain,
    });
    const fresh = await pair();
    const records = (
      await expectStatus("/api/memory", 200, { cookie: fresh })
    ).json();
    assert.equal(records.total, 1);
    assert.equal(records.memories[0].content, content);
    await expectStatus("/api/memory/confirm", 410, {
      method: "POST",
      cookie: fresh,
      body: confirmation(pending),
    });
    console.log(
      "PASS: restart invalidates sessions and pending previews while retaining only the confirmed fixture fact.",
    );
  }
  console.log(
    "Memory access integration passed; temporary fixture data only, no provider calls or real private files.",
  );
} finally {
  await stop();
  // Restrict recursive cleanup to the exact temporary directory created above.
  assert.equal(dirname(resolve(directory)), resolve(tmpdir()));
  assert.ok(basename(directory).startsWith("robot-memory-access-test-"));
  await rm(directory, { recursive: true, force: true });
}
