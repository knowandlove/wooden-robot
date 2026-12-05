import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { randomBytes } from "node:crypto";
import { mkdtemp, realpath, rm, writeFile } from "node:fs/promises";
import { createServer } from "node:net";
import { tmpdir } from "node:os";
import { basename, dirname, join } from "node:path";
import { chromium } from "playwright";

// Exercise the production app and its real core/SQLite/auth routes. Every path,
// credential, and fact belongs to this disposable fixture, never the hub.
const directory = await mkdtemp(join(tmpdir(), "robot-memory-browser-"));
const voicePath = join(directory, "empty-voice.env");
await writeFile(voicePath, "ROBOT_VOICE_DAILY_MINUTES=0\n");
const token = randomBytes(32).toString("base64url");
const pause = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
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
const artifacts = await mkdtemp(join(tmpdir(), "robot-memory-browser-images-"));
let service;
let browser;
let output = "";
const deferred = new Set();

async function until(check, message, timeout = 10000) {
  const deadline = Date.now() + timeout;
  let last;
  do {
    try {
      if (await check()) return;
    } catch (error) {
      last = error;
    }
    await pause(50);
  } while (Date.now() < deadline);
  throw new Error(message, last ? { cause: last } : undefined);
}
async function startService() {
  service = spawn(process.execPath, ["scripts/run.mjs", "--production"], {
    env: {
      ...process.env,
      HOST: "127.0.0.1",
      PORT: String(port),
      CORE_PORT: String(corePort),
      ROBOT_LOCAL_TOKEN: token,
      ROBOT_REMOTE_ACCESS_FILE: "",
      ROBOT_MEMORY_DB: join(directory, "memory.sqlite3"),
      ROBOT_VOICE_ENV_FILE: voicePath,
      ROBOT_DATA_DIR: join(directory, "data"),
      OPENAI_API_KEY: "",
    },
    windowsHide: true,
    stdio: ["ignore", "pipe", "pipe", "ipc"],
  });
  const capture = (chunk) => {
    output = (output + chunk)
      .replaceAll(token, "[fixture token]")
      .slice(-12000);
  };
  service.stdout.on("data", capture);
  service.stderr.on("data", capture);
  await until(
    async () => {
      if (service.exitCode !== null)
        throw new Error(`Fixture exited: ${output}`);
      const response = await fetch(`${base}/api/health`, {
        signal: AbortSignal.timeout(1000),
      });
      return response.ok && (await response.json()).ok === true;
    },
    `Memory fixture failed to start. ${output}`,
    30000,
  );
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
          () => reject(new Error("Memory fixture shutdown timed out.")),
          15000,
        );
      }),
    ]);
  } finally {
    clearTimeout(timer);
  }
}
async function createContext() {
  const context = await browser.newContext({
    viewport: { width: 390, height: 844 },
  });
  await context.route("**/*", (route) =>
    new URL(route.request().url()).origin === base
      ? route.continue()
      : route.abort(),
  );
  await context.addInitScript(() => {
    window.__memoryTestMicRequests = 0;
    if (navigator.mediaDevices)
      navigator.mediaDevices.getUserMedia = async () => {
        window.__memoryTestMicRequests++;
        throw new Error("Memory tests never request media.");
      };
  });
  return context;
}
const editor = (page) =>
  page.getByRole("textbox", { name: "Fact to remember" });
const saved = (page) => page.getByRole("region", { name: "Saved memories" });
const review = (page) =>
  page.getByRole("region", { name: "Review exact memory change" });
const article = (page, text) =>
  saved(page).locator("article").filter({ hasText: text });
async function pair(page) {
  await page.goto(`${base}/memory#pair=${token}`);
  await editor(page).waitFor();
  assert.equal(
    new URL(page.url()).hash,
    "",
    "Pairing token is removed from the address.",
  );
}
async function api(context, path, data) {
  const response =
    data === undefined
      ? await context.request.get(`${base}${path}`)
      : await context.request.post(`${base}${path}`, {
          headers: { Origin: base },
          data,
        });
  assert.equal(response.status(), 200, `Fixture API ${path} failed.`);
  return response.json();
}
async function commit(context, input) {
  const proposal = await api(context, "/api/memory/proposals", input);
  return api(context, "/api/memory/confirm", {
    proposalId: proposal.id,
    fingerprint: proposal.fingerprint,
    confirmed: true,
  });
}
async function approve(page, operation) {
  const confirm = page.getByRole("button", {
    name: `Confirm ${operation}`,
    exact: true,
  });
  assert.equal(
    await confirm.isDisabled(),
    true,
    "A preview alone cannot commit.",
  );
  await page
    .getByRole("checkbox", { name: "I have reviewed this exact change" })
    .check();
  await confirm.click();
  await review(page).waitFor({ state: "hidden" });
}
async function search(page, text, count) {
  await page.getByRole("searchbox", { name: "Search saved facts" }).fill(text);
  await until(
    async () => (await saved(page).locator("article").count()) === count,
    `Search should show ${count} matching facts.`,
  );
}
async function signedOut(page) {
  await page.getByRole("region", { name: "Owner sign-in" }).waitFor();
  assert.equal(
    await editor(page).count(),
    0,
    "Signed-out pages contain no memory editor.",
  );
  assert.equal(
    await saved(page).count(),
    0,
    "Signed-out pages contain no saved facts.",
  );
  assert.equal(
    await review(page).count(),
    0,
    "Signed-out pages contain no old preview.",
  );
}

// The real server completes the request while signed in. Only delivery to the
// page is held back, reproducing a response that arrives after local sign-out.
async function holdResponse(page, path, method = "POST") {
  const entered = Promise.withResolvers();
  const gate = Promise.withResolvers();
  const finished = Promise.withResolvers();
  let held = false;
  const matcher = (url) => url.pathname === path;
  const handler = async (route) => {
    if (held || route.request().method() !== method) return route.continue();
    held = true;
    try {
      const response = await route.fetch();
      assert.equal(
        response.status(),
        200,
        `Held ${path} must complete successfully.`,
      );
      if (path === "/api/local-access")
        assert.equal((await response.json()).authenticated, true);
      entered.resolve();
      await gate.promise;
      await route.fulfill({ response });
      finished.resolve();
    } catch (error) {
      entered.reject(error);
      finished.reject(error);
    }
  };
  await page.route(matcher, handler);
  const heldResponse = {
    async entered() {
      let timer;
      try {
        await Promise.race([
          entered.promise,
          new Promise((_, reject) => {
            timer = setTimeout(
              () => reject(new Error(`No response held for ${path}.`)),
              10000,
            );
          }),
        ]);
      } finally {
        clearTimeout(timer);
      }
    },
    async release() {
      gate.resolve();
      if (held) await finished.promise;
      await page.unroute(matcher, handler);
      deferred.delete(heldResponse);
    },
  };
  deferred.add(heldResponse);
  return heldResponse;
}

// Hold revocation before it reaches the server, so ordinary access checks still
// receive authenticated:true. A separate failure case keeps that server session
// valid and verifies the page's explicit signed-out intent stays authoritative.
async function holdLogoutRequest(page, fail = false) {
  const entered = Promise.withResolvers();
  const gate = Promise.withResolvers();
  const finished = Promise.withResolvers();
  let held = false;
  const matcher = (url) => url.pathname === "/api/local-access";
  const handler = async (route) => {
    if (route.request().method() !== "DELETE") return route.continue();
    held = true;
    entered.resolve();
    await gate.promise;
    try {
      if (fail)
        await route.fulfill({
          status: 503,
          contentType: "application/json",
          body: JSON.stringify({ error: "Fixture revocation failed." }),
        });
      else await route.continue();
      finished.resolve();
    } catch (error) {
      finished.reject(error);
    }
  };
  await page.route(matcher, handler);
  const request = {
    async entered() {
      await until(
        () => held,
        "The sign-out request must be held before revocation.",
      );
      await entered.promise;
    },
    async release() {
      gate.resolve();
      if (held) await finished.promise;
      await page.unroute(matcher, handler);
      deferred.delete(request);
    },
  };
  deferred.add(request);
  return request;
}

async function focusWithValidServerSession(page, context) {
  assert.equal(
    (await api(context, "/api/local-access")).authenticated,
    true,
    "The fixture server still accepts this session while revocation is pending/failed.",
  );
  await page.evaluate(() => window.dispatchEvent(new Event("focus")));
  // The implementation may suppress the fetch entirely after explicit sign-out.
  await pause(300);
  await signedOut(page);
}

try {
  await startService();
  browser = await chromium.launch({
    headless: true,
    executablePath: process.env.CHROMIUM_PATH,
  });
  const context = await createContext();
  const page = await context.newPage();
  await pair(page);
  assert.equal((await api(context, "/api/voice/status")).configured, false);
  assert.equal((await api(context, "/api/memory")).total, 0);

  const original = "Fixture: spare batteries live in the blue kitchen drawer.";
  const replacement =
    "Fixture: spare batteries now live in the green hall cupboard.";
  await editor(page).fill(original);
  assert.equal(
    (await api(context, "/api/memory")).total,
    0,
    "Typing does not save.",
  );
  await page
    .getByRole("button", { name: "Preview addition", exact: true })
    .click();
  await review(page).waitFor();
  assert.equal(
    await review(page).getByText(original, { exact: true }).count(),
    1,
  );
  assert.equal(
    (await api(context, "/api/memory")).total,
    0,
    "Preview does not save.",
  );
  await page
    .getByRole("button", { name: "Cancel review", exact: true })
    .click();
  assert.equal(
    (await api(context, "/api/memory")).total,
    0,
    "Cancelled review does not save.",
  );
  await page.reload();
  await editor(page).waitFor();
  assert.equal(
    await editor(page).inputValue(),
    "",
    "Draft text is not persisted on reload.",
  );
  await editor(page).fill(original);
  await page
    .getByRole("button", { name: "Preview addition", exact: true })
    .click();
  await approve(page, "addition");
  await article(page, original).waitFor();
  const first = (await api(context, "/api/memory")).memories[0];
  assert.deepEqual(first.source, { kind: "owner_app", label: "Owner app" });
  await page.reload();
  await article(page, original).waitFor();
  await page.screenshot({
    path: join(artifacts, "memory-phone.png"),
    fullPage: true,
  });
  await page.setViewportSize({ width: 1440, height: 1000 });
  await page.screenshot({
    path: join(artifacts, "memory-desktop.png"),
    fullPage: true,
  });
  await page.setViewportSize({ width: 390, height: 844 });

  await article(page, original)
    .getByRole("button", { name: "Edit", exact: true })
    .click();
  await editor(page).fill(replacement);
  await page.getByRole("button", { name: "Preview edit", exact: true }).click();
  await review(page).waitFor();
  assert.equal(
    await review(page).getByText(original, { exact: true }).count(),
    1,
  );
  assert.equal(
    await review(page).getByText(replacement, { exact: true }).count(),
    1,
  );
  assert.equal(
    (await api(context, "/api/memory")).memories[0].content,
    original,
  );
  await approve(page, "edit");
  await article(page, replacement).waitFor();
  assert.equal((await api(context, "/api/memory")).memories[0].revision, 2);
  await search(page, "green hall", 1);
  await search(page, "fixture missing phrase", 0);
  await search(page, "", 1);
  await article(page, replacement)
    .getByRole("button", { name: "Delete", exact: true })
    .click();
  await review(page).waitFor();
  assert.equal(
    (await api(context, "/api/memory")).total,
    1,
    "Delete preview preserves the fact.",
  );
  await approve(page, "delete");
  await until(
    async () => (await saved(page).locator("article").count()) === 0,
    "Confirmed deletion removes the fact.",
  );
  assert.equal((await api(context, "/api/memory")).total, 0);
  console.log(
    "PASS: exact add/edit/delete previews, explicit consent, search, cancellation, and reload without draft autosave.",
  );

  for (let index = 0; index < 55; index++)
    await commit(context, {
      operation: "add",
      content: `Fixture pagination ${String(index).padStart(3, "0")}: synthetic household fact.`,
    });
  await page.reload();
  await search(page, "Fixture pagination", 50);
  await page
    .getByRole("button", { name: "Load more facts", exact: true })
    .click();
  await until(
    async () => (await saved(page).locator("article").count()) === 55,
    "Every paginated fact must be reachable.",
  );
  const contents = await saved(page)
    .locator("article .memory-fact")
    .allTextContents();
  assert.equal(
    new Set(contents).size,
    55,
    "Pagination never duplicates facts.",
  );
  for (let index = 0; index < 55; index++)
    assert.ok(
      contents.some((text) =>
        text.includes(`Fixture pagination ${String(index).padStart(3, "0")}:`),
      ),
    );
  await search(page, "Fixture pagination 054", 1);
  console.log(
    "PASS: all 55 facts remain reachable through search and Load more.",
  );

  const otherContext = await createContext();
  const other = await otherContext.newPage();
  await pair(other);
  const sharedOriginal = "Fixture shared revision: original fact.";
  const sharedUpdated =
    "Fixture shared revision: changed in the second browser.";
  await commit(context, { operation: "add", content: sharedOriginal });
  await search(page, "Fixture shared revision", 1);
  await search(other, "Fixture shared revision", 1);
  await article(page, sharedOriginal)
    .getByRole("button", { name: "Edit", exact: true })
    .click();
  const draft = "Fixture unsaved draft must survive another owner's edit.";
  await editor(page).fill(draft);
  await page.getByRole("button", { name: "Preview edit", exact: true }).click();
  await review(page).waitFor();
  await article(other, sharedOriginal)
    .getByRole("button", { name: "Edit", exact: true })
    .click();
  await editor(other).fill(sharedUpdated);
  await other
    .getByRole("button", { name: "Preview edit", exact: true })
    .click();
  await approve(other, "edit");
  await page.evaluate(() => window.dispatchEvent(new Event("focus")));
  await article(page, sharedUpdated).waitFor();
  await review(page).waitFor({ state: "hidden" });
  assert.equal(
    await editor(page).inputValue(),
    draft,
    "External edit preserves unsaved text.",
  );
  assert.equal(
    await page
      .getByRole("button", { name: "Preview addition", exact: true })
      .isDisabled(),
    true,
    "A stale edit cannot silently become a new saved fact.",
  );
  await page
    .getByRole("button", { name: "Use draft as a new fact", exact: true })
    .waitFor();
  assert.equal(
    await page
      .getByRole("button", { name: "Confirm edit", exact: true })
      .count(),
    0,
  );
  await article(page, sharedUpdated)
    .getByRole("button", { name: "Edit", exact: true })
    .click();
  const deleteDraft =
    "Fixture unsaved draft must survive another owner's deletion.";
  await editor(page).fill(deleteDraft);
  await page.getByRole("button", { name: "Preview edit", exact: true }).click();
  await review(page).waitFor();
  await article(other, sharedUpdated)
    .getByRole("button", { name: "Delete", exact: true })
    .click();
  await approve(other, "delete");
  await page.evaluate(() => window.dispatchEvent(new Event("focus")));
  await until(
    async () => (await saved(page).locator("article").count()) === 0,
    "Another browser's deletion refreshes the list.",
  );
  await review(page).waitFor({ state: "hidden" });
  assert.equal(
    await editor(page).inputValue(),
    deleteDraft,
    "External deletion preserves unsaved text.",
  );
  assert.equal(
    await page
      .getByRole("button", { name: "Preview addition", exact: true })
      .isDisabled(),
    true,
  );
  assert.equal(
    await page
      .getByRole("button", { name: "Confirm edit", exact: true })
      .count(),
    0,
  );
  await otherContext.close();
  console.log(
    "PASS: other-browser edits/deletions invalidate old previews while retaining unsaved draft text.",
  );

  await page
    .getByRole("button", { name: "Discard draft", exact: true })
    .click();
  await search(page, "Fixture pagination 054", 1);
  const sibling = await context.newPage();
  await sibling.goto(`${base}/memory`);
  await editor(sibling).waitFor();
  await saved(sibling).locator("article").first().waitFor();
  const oldAccess = await holdResponse(page, "/api/local-access", "GET");
  await page.evaluate(() => window.dispatchEvent(new Event("focus")));
  await oldAccess.entered();
  await page.getByRole("button", { name: "Sign out", exact: true }).click();
  await signedOut(page);
  await signedOut(sibling);
  await oldAccess.release();
  await pause(250);
  await signedOut(page);
  await signedOut(sibling);
  assert.equal(
    (await context.request.get(`${base}/api/memory`)).status(),
    401,
    "Late cookie renewal cannot undo server revocation.",
  );
  await sibling.close();
  console.log(
    "PASS: immediate and cross-tab sign-out; a delayed authenticated access response cannot restore private facts.",
  );

  await pair(page);
  await saved(page).locator("article").first().waitFor();
  const pendingLogout = await holdLogoutRequest(page);
  await page.getByRole("button", { name: "Sign out", exact: true }).click();
  await pendingLogout.entered();
  await signedOut(page);
  await focusWithValidServerSession(page, context);
  await pendingLogout.release();
  await until(
    async () =>
      (await context.request.get(`${base}/api/memory`)).status() === 401,
    "The released sign-out revokes the server session.",
  );
  await signedOut(page);

  await pair(page);
  const failedLogout = await holdLogoutRequest(page, true);
  await page.getByRole("button", { name: "Sign out", exact: true }).click();
  await failedLogout.entered();
  await signedOut(page);
  await failedLogout.release();
  await page
    .getByText(
      "Sign-out could not be confirmed. Close this browser and retry from your paired controls.",
      { exact: true },
    )
    .waitFor();
  await focusWithValidServerSession(page, context);
  await page.reload();
  await signedOut(page);
  await focusWithValidServerSession(page, context);
  console.log(
    "PASS: ordinary auth checks cannot undo a pending or failed sign-out, including after reload.",
  );

  await pair(page);
  await editor(page).fill(
    "Fixture delayed preview must never return after sign-out.",
  );
  const oldPreview = await holdResponse(page, "/api/memory/proposals");
  await page
    .getByRole("button", { name: "Preview addition", exact: true })
    .click();
  await oldPreview.entered();
  await page.getByRole("button", { name: "Sign out", exact: true }).click();
  await signedOut(page);
  await oldPreview.release();
  await pause(250);
  await signedOut(page);
  await pair(page);
  assert.equal(await editor(page).inputValue(), "");
  assert.equal(await review(page).count(), 0);
  assert.equal(
    (await api(context, "/api/memory?query=Fixture%20delayed%20preview")).total,
    0,
  );

  const committedText =
    "Fixture delayed confirmation was explicitly approved before sign-out.";
  await editor(page).fill(committedText);
  await page
    .getByRole("button", { name: "Preview addition", exact: true })
    .click();
  await review(page).waitFor();
  const oldConfirmation = await holdResponse(page, "/api/memory/confirm");
  await page
    .getByRole("checkbox", { name: "I have reviewed this exact change" })
    .check();
  await page
    .getByRole("button", { name: "Confirm addition", exact: true })
    .click();
  await oldConfirmation.entered();
  assert.equal(
    (await api(context, "/api/memory?query=Fixture%20delayed%20confirmation"))
      .total,
    1,
  );
  await page.getByRole("button", { name: "Sign out", exact: true }).click();
  await signedOut(page);
  await oldConfirmation.release();
  await pause(250);
  await signedOut(page);
  assert.equal(
    await page.getByText("Memory saved.", { exact: true }).count(),
    0,
  );
  assert.equal(await page.evaluate(() => window.__memoryTestMicRequests), 0);
  console.log(
    "PASS: late preview and committed-confirmation responses never restore signed-out facts, drafts, or review forms.",
  );
  console.log(
    `Screenshots: ${join(artifacts, "memory-phone.png")} and ${join(artifacts, "memory-desktop.png")}`,
  );
} finally {
  for (const held of deferred) await held.release().catch(() => {});
  await browser?.close();
  await stopService();
  assert.equal(dirname(await realpath(directory)), await realpath(tmpdir()));
  assert.ok(basename(directory).startsWith("robot-memory-browser-"));
  await rm(directory, { recursive: true, force: true });
}
