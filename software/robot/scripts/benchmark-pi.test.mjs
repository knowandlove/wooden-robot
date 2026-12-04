import test from "node:test";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { existsSync } from "node:fs";
import { stats, instrumentFace } from "./benchmark-pi.mjs";
import { chromium } from "playwright";

test("phase FPS includes wall-clock stalls even when callbacks never arrive", () => {
  const result = stats([16, 16], 2);
  assert.equal(result.sustained_paint_fps, 1);
  assert.equal(result.interval_fps, 62.5);
  assert.equal(stats([], 2).sustained_paint_fps, 0);
  assert.equal(stats([10, 10, 100], 1).p95_interval_ms, 100);
  assert.equal(stats([10, 10, 100], 1).intervals_over_50ms, 1);
});
test("help runs without systemd or a display", () => {
  const result = spawnSync(
    process.execPath,
    ["scripts/benchmark-pi.mjs", "--help"],
    { encoding: "utf8" },
  );
  assert.equal(result.status, 0);
  assert.match(result.stdout, /cgroup v2/);
});
test("instrumentation measures only actual physical face paints", async () => {
  const browser = await chromium.launch({
    executablePath:
      process.env.CHROMIUM_PATH ||
      (existsSync("/usr/bin/chromium") ? "/usr/bin/chromium" : undefined),
    headless: true,
    args: ["true", "1"].includes(process.env.CI) ? ["--no-sandbox"] : [],
  });
  try {
    const page = await browser.newPage();
    await page.addInitScript(instrumentFace);
    await page.route("http://benchmark.test/", (r) =>
      r.fulfill({
        contentType: "text/html",
        body: `<canvas width="1024" height="600" data-state="idle" data-presentation="physical" aria-label="Robot face: idle, companion mode"></canvas><script>let c=document.querySelector('canvas').getContext('2d');function paint(){c.clearRect(0,0,1024,600);requestAnimationFrame(paint)}requestAnimationFrame(paint)</script>`,
      }),
    );
    await page.goto("http://benchmark.test/");
    await page.waitForTimeout(250);
    const first = await page.evaluate(() => window.__robotBench.flush());
    assert.ok(first.samples.length > 5);
    assert.equal(first.samples[0].state, "idle");
    assert.equal(first.samples[0].mood, "companion");
    await page.evaluate(() => {
      document.querySelector("canvas").dataset.state = "speaking";
      window.__robotBench.phase = "music";
      window.__robotBench.flush();
    });
    await page.waitForTimeout(150);
    const second = await page.evaluate(() => window.__robotBench.flush());
    assert.ok(
      second.samples.every(
        (s) => s.state === "speaking" && s.phase === "music",
      ),
    );
    await page.evaluate(() => {
      document.querySelector("canvas").dataset.presentation = "preview";
      window.__robotBench.flush();
    });
    await page.waitForTimeout(100);
    assert.equal(
      (await page.evaluate(() => window.__robotBench.flush())).samples.length,
      0,
    );
  } finally {
    await browser.close();
  }
});

test("cleanup continues through journal, parse and restore errors to release lock", async () => {
  const { runCleanup } = await import("./benchmark-pi.mjs");
  const visited = [];
  const result = await runCleanup([
    [
      "journal",
      async () => {
        throw new Error("disk full");
      },
    ],
    ["parse exit", async () => JSON.parse("broken")],
    [
      "restore",
      async () => {
        throw new Error("core unavailable");
      },
    ],
    [
      "release lock",
      async () => {
        visited.push("released");
      },
    ],
  ]);
  assert.equal(result.length, 3);
  assert.deepEqual(visited, ["released"]);
});
test("two-budget wrapper stops on interruption but continues a completed failure", async () => {
  const { runBudgets } = await import("./benchmark-zero.mjs");
  let count = 0;
  assert.equal(
    runBudgets([], () => {
      count++;
      return { status: 130 };
    }),
    130,
  );
  assert.equal(count, 1);
  count = 0;
  assert.equal(
    runBudgets([], () => {
      count++;
      return { status: 1 };
    }),
    1,
  );
  assert.equal(count, 2);
});
