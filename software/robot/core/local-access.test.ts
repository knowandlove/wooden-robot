import test from "node:test";
import assert from "node:assert/strict";
import {
  ACCESS_SECONDS,
  issueAccess,
  localAccessRequired,
  readAccess,
  revokeAccess,
  safeLocalRequest,
  sameSecret,
} from "../lib/local-access";

const originalToken = process.env.ROBOT_LOCAL_TOKEN;
const originalPort = process.env.PORT;
test.before(() => {
  process.env.ROBOT_LOCAL_TOKEN = "local-access-test-fixture-not-a-real-secret";
  process.env.PORT = "3198";
});
test.after(() => {
  if (originalToken === undefined) delete process.env.ROBOT_LOCAL_TOKEN;
  else process.env.ROBOT_LOCAL_TOKEN = originalToken;
  if (originalPort === undefined) delete process.env.PORT;
  else process.env.PORT = originalPort;
});

test("local requests require the configured loopback origin and mutation origin", () => {
  assert.equal(safeLocalRequest("127.0.0.1:3198", null, null), true);
  assert.equal(
    safeLocalRequest(
      "localhost:3198",
      "http://localhost:3198",
      "same-origin",
      true,
    ),
    true,
  );
  assert.equal(safeLocalRequest("192.168.1.10:3198", null, null), false);
  assert.equal(safeLocalRequest("attacker.example:3198", null, null), false);
  assert.equal(safeLocalRequest("127.0.0.1:3000", null, null), false);
  assert.equal(
    safeLocalRequest(
      "127.0.0.1:3198",
      "https://attacker.example",
      "cross-site",
      true,
    ),
    false,
  );
  assert.equal(
    safeLocalRequest(
      "127.0.0.1:3198",
      "http://127.0.0.1:3198",
      "cross-site",
      true,
    ),
    false,
  );
  assert.equal(
    safeLocalRequest("127.0.0.1:3198", null, "same-origin", true),
    false,
  );
});

test("signed local cookies expire, reject tampering and renew within the same nonce", () => {
  const now = 1_800_000_000_000;
  const cookie = issueAccess(undefined, now);
  const session = readAccess(cookie, now);
  assert.ok(session);
  assert.equal(readAccess(cookie + "x", now), null);
  assert.equal(readAccess(cookie + ".extra", now), null);
  assert.equal(readAccess(cookie, now + ACCESS_SECONDS * 1000), null);
  assert.equal(readAccess(cookie, now - 2000), null);
  const renewed = issueAccess(session.nonce, now + 60_000);
  assert.equal(readAccess(renewed, now + 60_000)?.nonce, session.nonce);
});

test("revoking a nonce rejects both its original and renewed cookie", () => {
  const cookie = issueAccess();
  const session = readAccess(cookie);
  assert.ok(session);
  const renewed = issueAccess(session.nonce);
  revokeAccess(cookie);
  assert.equal(readAccess(cookie), null);
  assert.equal(readAccess(renewed), null);
});

test("secrets require exact nonempty string matches and disabled auth accepts no cookie", () => {
  assert.equal(sameSecret(undefined, "fixture"), false);
  assert.equal(sameSecret(["fixture"], "fixture"), false);
  assert.equal(sameSecret("", ""), false);
  assert.equal(sameSecret("fixture", "fixture"), true);
  assert.equal(sameSecret("fixture-other", "fixture"), false);
  const cookie = issueAccess();
  const token = process.env.ROBOT_LOCAL_TOKEN;
  process.env.ROBOT_LOCAL_TOKEN = "";
  assert.equal(localAccessRequired(), false);
  assert.equal(readAccess(cookie), null);
  process.env.ROBOT_LOCAL_TOKEN = token;
});
