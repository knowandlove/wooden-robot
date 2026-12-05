import assert from "node:assert/strict";
import { chromium } from "playwright";
import { spawn } from "node:child_process";
import { mkdtemp, rm } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
const managed = !process.env.TEST_BASE_URL;
const directory = managed
  ? await mkdtemp(join(tmpdir(), "robot-browser-"))
  : null;
let service;
async function startService() {
  service = spawn(process.execPath, ["scripts/run.mjs", "--production"], {
    env: {
      ...process.env,
      PORT: "3100",
      CORE_PORT: "4200",
      ROBOT_DATA_DIR: directory,
      ROBOT_LOCAL_TOKEN: "",
      ROBOT_VOICE_ENV_FILE: "",
      ROBOT_MEMORY_DB: "",
      ROBOT_REMOTE_ACCESS_FILE: "",
    },
    stdio: ["ignore", "pipe", "pipe", "ipc"],
  });
  let output = "";
  service.stdout.on("data", (c) => (output += c));
  service.stderr.on("data", (c) => (output += c));
  for (let i = 0; i < 100; i++) {
    if (service.exitCode !== null) throw new Error(output);
    try {
      if ((await fetch("http://localhost:3100/api/state")).ok) return;
    } catch {}
    await new Promise((r) => setTimeout(r, 200));
  }
  throw new Error("App startup timed out: " + output);
}
async function stopService() {
  if (!service || service.exitCode !== null) return;
  const stopped = new Promise((resolve) => service.once("exit", resolve));
  service.send({ type: "shutdown" });
  await stopped;
}
const base = process.env.TEST_BASE_URL || "http://localhost:3100";
const browser = await chromium.launch({
  headless: true,
  ...(process.env.CHROMIUM_PATH
    ? { executablePath: process.env.CHROMIUM_PATH }
    : {}),
  args: process.env.CI ? ["--no-sandbox"] : [],
});
const context = await browser.newContext({
  viewport: { width: 390, height: 844 },
});
const page = await context.newPage();
const face = await context.newPage();
await face.setViewportSize({ width: 1024, height: 600 });
await face.addInitScript(() => {
  window.robotWakeRequests = 0;
  Object.defineProperty(navigator, "wakeLock", {
    configurable: true,
    value: {
      request: async (type) => {
        if (type !== "screen") throw new Error("Expected screen wake lock");
        window.robotWakeRequests++;
        return { release: async () => {}, addEventListener: () => {} };
      },
    },
  });
});
const errors = [];
page.on("pageerror", (error) => errors.push(error.message));
face.on("pageerror", (error) => errors.push(error.message));
async function command(body) {
  const r = await context.request.post(`${base}/api/command`, { data: body });
  assert.equal(r.status(), 200, await r.text());
  return r.json();
}
async function state() {
  return (await context.request.get(`${base}/api/state`)).json();
}
async function waitState(expected) {
  await page.waitForFunction(
    (s) => document.querySelector("canvas")?.dataset.state === s,
    expected,
  );
}
let added;
try {
  if (managed) await startService();
  await command({ type: "mute", muted: false });
  await command({ type: "hub", connected: true });
  await command({ type: "eject" });
  await page.goto(base);
  await page.getByText("Core connected", { exact: true }).waitFor();
  await face.goto(`${base}/face`);
  await face.locator("canvas").waitFor();
  await face.waitForFunction(() => window.robotWakeRequests > 0);
  const panel = face.locator("canvas");
  assert.equal(await panel.getAttribute("data-presentation"), "physical");
  assert.equal(await panel.getAttribute("data-rotation"), "0");
  if (managed) assert.equal((await state()).settings.screenRotation, 0);
  await face.locator('[data-capture="off"]').waitFor();
  assert.equal(
    await face.locator("main").innerText(),
    "MIC OFF",
    "Physical face shows the microphone privacy indicator",
  );
  assert.equal(
    await face.locator("a, button, input, select, textarea").count(),
    0,
    "Physical face contains no simulator controls or links",
  );
  assert.deepEqual(
    await panel.evaluate((c) => {
      const elements = [document.querySelector("main"), c.parentElement, c];
      return elements.map((element) => {
        const s = getComputedStyle(element);
        return {
          padding: s.padding,
          margin: s.margin,
          border: s.borderWidth,
          radius: s.borderRadius,
          shadow: s.boxShadow,
          cursor: s.cursor,
        };
      });
    }),
    Array.from({ length: 3 }, () => ({
      padding: "0px",
      margin: "0px",
      border: "0px",
      radius: "0px",
      shadow: "none",
      cursor: "none",
    })),
    "Physical face has no bezel, spacing, shadow, or cursor at any wrapper level",
  );
  assert.deepEqual(
    await panel.evaluate((c) => [c.width, c.height]),
    [1024, 600],
  );
  assert.ok(
    await face.evaluate(
      () =>
        document.documentElement.scrollWidth === innerWidth &&
        document.documentElement.scrollHeight === innerHeight,
    ),
    "Physical face has no page overflow",
  );
  const preview = page.locator("canvas");
  assert.equal(await preview.getAttribute("data-presentation"), "preview");
  assert.equal(
    await preview.evaluate((c) => getComputedStyle(c).borderRadius),
    "12%",
  );
  assert.notEqual(
    await preview.evaluate((c) => getComputedStyle(c).boxShadow),
    "none",
  );
  assert.ok(
    await preview.evaluate(
      (c) => parseFloat(getComputedStyle(c.parentElement).paddingTop) > 0,
    ),
    "Control-app preview keeps its padded frame",
  );
  assert.deepEqual(await panel.boundingBox(), {
    x: 0,
    y: 0,
    width: 1024,
    height: 600,
  });
  assert.deepEqual(
    await panel.evaluate((c) => {
      const s = getComputedStyle(c);
      return [s.borderRadius, s.boxShadow, s.transform];
    }),
    ["0px", "none", "none"],
  );
  assert.equal(await face.locator("a,button").count(), 0);
  await command({ type: "move", pan: 60, tilt: 15 });
  assert.deepEqual(await panel.boundingBox(), {
    x: 0,
    y: 0,
    width: 1024,
    height: 600,
  });
  assert.equal(
    await panel.evaluate((c) => getComputedStyle(c).transform),
    "none",
  );
  await page.getByRole("button", { name: /Settings/ }).click();
  await page.getByLabel("Screen rotation", { exact: true }).selectOption("180");
  await face.waitForFunction(
    () => document.querySelector("canvas")?.dataset.rotation === "180",
  );
  assert.deepEqual(await panel.boundingBox(), {
    x: 0,
    y: 0,
    width: 1024,
    height: 600,
  });
  assert.equal((await state()).settings.screenRotation, 180);
  await page.getByLabel("Screen rotation", { exact: true }).selectOption("0");
  await face.waitForFunction(
    () => document.querySelector("canvas")?.dataset.rotation === "0",
  );
  await panel.screenshot({ path: join(tmpdir(), "robot-pi-face.png") });
  await page.getByRole("button", { name: /Overview/ }).click();
  await command({ type: "move", pan: 0, tilt: 0 });
  console.log(
    "PASS full-bleed 1024x600 face with privacy indicator, upright default, no head transforms, and retained phone preview",
  );

  assert.ok(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
    "No mobile horizontal overflow",
  );
  await page
    .getByRole("button", { name: "Insert Companion cartridge", exact: true })
    .click();
  await page
    .getByLabel("Simulated voice message")
    .fill("Hello from the browser test");
  await page
    .getByRole("button", { name: "Send simulated voice", exact: true })
    .click();
  await waitState("listening");
  await waitState("thinking");
  await face.waitForFunction(
    () => document.querySelector("canvas")?.dataset.state === "thinking",
  );
  await page.getByRole("button", { name: /Mute microphone/ }).click();
  await waitState("muted");
  await page.waitForTimeout(2500);
  assert.equal((await state()).state, "muted");
  await face.waitForFunction(
    () => document.querySelector("canvas")?.dataset.state === "muted",
  );
  await page.getByRole("button", { name: /Unmute microphone/ }).click();
  await command({ type: "utterance", text: "Complete this interaction" });
  await waitState("speaking");
  await waitState("idle");
  console.log("PASS live multi-client states and mute cancellation");
  await page
    .getByRole("button", { name: "Insert Focus cartridge", exact: true })
    .click();
  await page.getByRole("button", { name: "Start focus", exact: true }).click();
  await page
    .getByRole("button", { name: "End session", exact: true })
    .waitFor();
  assert.ok((await state()).focusEndsAt);
  await page.getByRole("button", { name: "End session", exact: true }).click();
  await page
    .getByRole("button", { name: "Insert Music demo cartridge", exact: true })
    .click();
  await page.getByRole("button", { name: "Play demo", exact: true }).click();
  await waitState("speaking");
  assert.equal((await state()).devices.speaker.playing, true);
  await page.getByRole("button", { name: "Pause demo", exact: true }).click();
  await waitState("idle");
  console.log("PASS focus timer and simulated music speaker/face");

  await page.getByRole("button", { name: /Cartridges/ }).click();
  await page.getByRole("button", { name: /New cartridge/ }).click();
  await page.getByLabel("Name", { exact: true }).fill("Browser test");
  await page
    .getByLabel("NFC tag ID", { exact: true })
    .fill(`test-${Date.now()}`);
  await page
    .getByRole("button", { name: "Save cartridge", exact: true })
    .click();
  await page.getByText("Cartridge saved. Ready to insert.").waitFor();
  added = (await state()).cartridges.find((c) => c.name === "Browser test").id;
  await Promise.all([
    page.waitForResponse(
      (response) =>
        response.url().endsWith("/api/command") &&
        response.request().method() === "POST",
    ),
    page
      .getByRole("button", {
        name: "Insert Browser test cartridge",
        exact: true,
      })
      .click(),
  ]);
  assert.equal((await state()).activeCartridge, added);
  console.log("PASS create and insert cartridge via phone UI");

  await page.getByRole("button", { name: /Head & camera/ }).click();
  await page
    .getByRole("button", { name: "Turn camera on", exact: true })
    .click();
  await page.getByLabel("Simulate a familiar person").selectOption("Jason");
  assert.equal((await state()).devices.camera.identity, "Jason");
  const svg = await context.request.get(`${base}/api/camera.svg`);
  assert.ok((await svg.text()).includes("Jason"));
  await page
    .getByRole("button", { name: "Turn camera off", exact: true })
    .click();
  assert.equal((await state()).devices.camera.identity, null);
  await page.getByLabel("Head pan").fill("35");
  await page.getByRole("button", { name: "Move head", exact: true }).click();
  assert.equal((await state()).devices.servos.pan, 35);
  const invalid = await context.request.post(`${base}/api/command`, {
    data: { type: "move", pan: 91, tilt: 0 },
  });
  assert.equal(invalid.status(), 400);
  const cross = await context.request.post(`${base}/api/command`, {
    headers: { Origin: "https://foreign.example" },
    data: { type: "mute", muted: true },
  });
  assert.equal(cross.status(), 403);
  console.log("PASS synthetic camera, servo bounds, cross-origin protection");
  await page.getByRole("button", { name: /Overview/ }).click();
  await page.screenshot({
    path: process.env.TEST_SCREENSHOT || join(tmpdir(), "robot-phone.png"),
    fullPage: true,
  });
  await page.setViewportSize({ width: 1440, height: 1000 });
  await page.screenshot({
    path: join(tmpdir(), "robot-desktop.png"),
    fullPage: true,
  });
  const pixel = await page
    .locator("canvas")
    .evaluate((c) => c.getContext("2d").getImageData(322, 300, 1, 1).data[0]);
  assert.ok(pixel > 0);
  assert.deepEqual(errors, []);
  console.log("PASS phone/desktop rendering and no JavaScript errors");
  if (managed) {
    await command({ type: "mute", muted: true });
    await waitState("muted");
    await stopService();
    await page.getByText("Reconnecting…", { exact: true }).waitFor();
    await startService();
    await page.getByText("Core connected", { exact: true }).waitFor();
    await waitState("idle");
    assert.ok((await state()).cartridges.some((c) => c.id === added));
    console.log("PASS persisted cartridge and fresh state after core restart");
  }
} finally {
  await Promise.allSettled([
    added
      ? context.request.delete(`${base}/api/cartridges/${added}`)
      : Promise.resolve(),
    command({ type: "move", pan: 0, tilt: 0 }),
    command({ type: "eject" }),
  ]);
  await browser.close();
  if (managed) {
    await stopService();
    await rm(directory, { recursive: true, force: true });
  }
}
