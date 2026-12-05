import assert from "node:assert/strict";
import { randomBytes } from "node:crypto";
import { after, before, describe, test } from "node:test";
import { issueAccess, revokeAccess } from "../lib/local-access";
import { authorizeYogaRequest } from "../lib/yoga-access";

const originalToken = process.env.ROBOT_LOCAL_TOKEN;
const originalPort = process.env.PORT;
const testToken = randomBytes(32).toString("hex");

function request(overrides: Record<string, string | null> = {}) {
  const headers = new Headers({
    host: "127.0.0.1:3100",
    "sec-fetch-site": "same-origin",
    "x-forwarded-for": "127.0.0.1",
    "x-forwarded-host": "127.0.0.1:3100",
    "x-forwarded-proto": "http",
    "x-forwarded-port": "3100",
  });
  for (const [name, value] of Object.entries(overrides)) {
    if (value === null) headers.delete(name);
    else headers.set(name, value);
  }
  return headers;
}

function denied(
  headers: Headers,
  cookie: string | undefined,
  status: 401 | 403 | 503,
  mutation = false,
) {
  const result = authorizeYogaRequest(headers, cookie, mutation);
  assert.equal(result.ok, false);
  if (!result.ok) assert.equal(result.status, status);
}

describe("Yoga local-only pairing guard", { concurrency: false }, () => {
  before(() => {
    process.env.ROBOT_LOCAL_TOKEN = testToken;
    process.env.PORT = "3100";
  });
  after(() => {
    if (originalToken === undefined) delete process.env.ROBOT_LOCAL_TOKEN;
    else process.env.ROBOT_LOCAL_TOKEN = originalToken;
    if (originalPort === undefined) delete process.env.PORT;
    else process.env.PORT = originalPort;
  });

  test("paired direct loopback reads tolerate Next's actual forwarded headers", () => {
    const cookie = issueAccess();
    for (const [host, address] of [
      ["127.0.0.1:3100", "127.0.0.1"],
      ["localhost:3100", "::ffff:127.0.0.1"],
      ["[::1]:3100", "::1"],
    ]) {
      const headers = request({
        host,
        "x-forwarded-host": host,
        "x-forwarded-for": address,
      });
      const result = authorizeYogaRequest(headers, cookie);
      assert.equal(result.ok, true);
      if (result.ok) assert.equal(result.session.nonce, cookie.split(".")[0]);
      headers.set("origin", `http://${host}`);
      assert.equal(authorizeYogaRequest(headers, cookie, true).ok, true);
    }
    assert.equal(
      authorizeYogaRequest(
        request({
          "x-forwarded-for": null,
          "x-forwarded-host": null,
          "x-forwarded-proto": null,
          "x-forwarded-port": null,
        }),
        cookie,
      ).ok,
      true,
    );
  });

  test("unpaired, tampered, expired and revoked cookies cannot read or mutate", () => {
    const cookie = issueAccess();
    const expired = issueAccess(undefined, Date.now() - 13 * 60 * 60 * 1000);
    const revoked = issueAccess();
    revokeAccess(revoked);
    for (const invalid of [
      undefined,
      "",
      "forged",
      `${cookie}x`,
      expired,
      revoked,
    ]) {
      denied(request(), invalid, 401);
      denied(request({ origin: "http://127.0.0.1:3100" }), invalid, 401, true);
    }
  });

  test("disabling pairing fails closed even with a previously valid cookie", () => {
    const cookie = issueAccess();
    delete process.env.ROBOT_LOCAL_TOKEN;
    try {
      denied(request(), cookie, 503);
      denied(request({ origin: "http://127.0.0.1:3100" }), cookie, 503, true);
    } finally {
      process.env.ROBOT_LOCAL_TOKEN = testToken;
    }
  });

  test("reads require same-origin browser metadata and reject bad optional Origin", () => {
    const cookie = issueAccess();
    for (const site of [null, "", "none", "same-site", "cross-site"])
      denied(request({ "sec-fetch-site": site }), cookie, 403);
    for (const origin of [
      "null",
      "",
      "http://localhost:3100",
      "http://127.0.0.1:3000",
      "https://127.0.0.1:3100",
      "http://127.0.0.1:3100/",
      "http://127.0.0.1:3100@attacker.invalid",
    ])
      denied(request({ origin }), cookie, 403);
    assert.equal(
      authorizeYogaRequest(request({ origin: "http://127.0.0.1:3100" }), cookie)
        .ok,
      true,
    );
    denied(request(), cookie, 403, true);
  });

  test("canonical loopback Host and configured port are mandatory", () => {
    const cookie = issueAccess();
    for (const host of [
      "attacker.invalid:3100",
      "fixture.ts.net",
      "0.0.0.0:3100",
      "127.0.0.2:3100",
      "127.1:3100",
      "2130706433:3100",
      "127.0.0.1:3000",
      "127.0.0.1:03100",
      "127.0.0.1:3100/",
      "user@127.0.0.1:3100",
      "127.0.0.1:3100, attacker.invalid",
      null,
    ])
      denied(request({ host }), cookie, 403);
    process.env.PORT = "65536";
    try {
      denied(request(), cookie, 403);
    } finally {
      process.env.PORT = "3100";
    }
  });

  test("Tailscale and proxy markers cannot be hidden behind a forged local Host", () => {
    const cookie = issueAccess();
    for (const [name, value] of [
      ["Tailscale-User-Login", "fixture@example.invalid"],
      ["Tailscale-User-Name", ""],
      ["Tailscale-App-Capabilities", "{}"],
      ["Tailscale-Funnel-Request", "?1"],
      ["Tailscale_User_Login", "fixture@example.invalid"],
      ["Forwarded", "for=127.0.0.1;host=127.0.0.1:3100"],
      ["X-Forwarded-For", "100.64.0.1"],
      ["X-Forwarded-For", "fd7a:115c:a1e0::1"],
      ["X-Forwarded-For", "127.0.0.1, 100.64.0.1"],
      ["X-Forwarded-For", "127.0.0.1, 127.0.0.1"],
      ["X-Forwarded-For", ""],
      ["X-Forwarded-Host", "fixture.ts.net"],
      ["X-Forwarded-Host", "localhost:3100"],
      ["X-Forwarded-Proto", "https"],
      ["X-Forwarded-Proto", "http, https"],
      ["X-Forwarded-Port", "443"],
      ["X-Forwarded-Server", "proxy.invalid"],
      ["X_Forwarded_For", "127.0.0.1"],
    ]) {
      const headers = request({
        [name]: value,
        origin: "http://127.0.0.1:3100",
      });
      denied(headers, cookie, 403);
      denied(headers, cookie, 403, true);
    }
  });
});
