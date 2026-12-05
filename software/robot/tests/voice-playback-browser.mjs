import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { chromium } from "playwright";

// Exercise the actual face hook and Edge WebRTC/Web Audio renderer using generated
// tones. No core, provider, key file, real microphone, or audible output is used.
const base = process.env.TEST_BASE_URL || "http://127.0.0.1:3111";
let server;
let browser;
async function start() {
  if (process.env.TEST_BASE_URL) return;
  server = spawn(
    process.execPath,
    [
      "--import",
      "./scripts/managed-child.mjs",
      "node_modules/next/dist/bin/next",
      "start",
      "--hostname",
      "127.0.0.1",
      "--port",
      "3111",
    ],
    {
      windowsHide: true,
      stdio: ["ignore", "pipe", "pipe", "ipc"],
      env: {
        ...process.env,
        ROBOT_LOCAL_TOKEN: "",
        ROBOT_ACCESS_SECRET: "",
        ROBOT_MEMORY_DB: "",
        ROBOT_REMOTE_ACCESS_FILE: "",
        ROBOT_VOICE_ENV_FILE: "",
      },
    },
  );
  let output = "";
  server.stdout.on("data", (chunk) => {
    output += chunk;
  });
  server.stderr.on("data", (chunk) => {
    output += chunk;
  });
  for (let i = 0; i < 100; i++) {
    if (server.exitCode !== null) throw new Error(output);
    try {
      if ((await fetch(`${base}/face`)).ok) return;
    } catch {}
    await new Promise((resolve) => setTimeout(resolve, 200));
  }
  throw new Error(`Playback test startup timed out: ${output}`);
}

function installSyntheticAudio() {
  const NativeAudioContext = window.AudioContext;
  const nativeAudio = window.Audio;
  const test = (window.syntheticVoice = {
    microphoneCalls: 0,
    inputTracks: [],
    voiceContexts: [],
    players: [],
    sourceContexts: [],
    sources: [],
    peers: [],
    closedEvents: 0,
  });
  window.AudioContext = class extends NativeAudioContext {
    constructor(...args) {
      super(...args);
      test.voiceContexts.push(this);
    }
  };
  window.Audio = function (...args) {
    const player = new nativeAudio(...args);
    test.players.push(player);
    return player;
  };
  async function tone(amplitude) {
    const context = new NativeAudioContext();
    test.sourceContexts.push(context);
    await context.resume();
    const source = context.createOscillator();
    const gain = context.createGain();
    const destination = context.createMediaStreamDestination();
    gain.gain.value = amplitude;
    source.connect(gain);
    gain.connect(destination);
    source.start();
    test.sources.push({ source, stream: destination.stream });
    return destination.stream;
  }
  Object.defineProperty(navigator, "mediaDevices", {
    configurable: true,
    value: {
      async getUserMedia() {
        test.microphoneCalls++;
        const stream = await tone(0);
        test.inputTracks.push(...stream.getTracks());
        return stream;
      },
    },
  });
  window.createSyntheticAnswer = async (sdp) => {
    const peer = new RTCPeerConnection();
    test.peers.push(peer);
    peer.addEventListener("datachannel", ({ channel }) => {
      channel.addEventListener("open", () =>
        channel.send(JSON.stringify({ type: "session.started" })),
      );
      channel.addEventListener("message", ({ data }) => {
        if (JSON.parse(data).type === "session.close") {
          test.closedEvents++;
          channel.send(JSON.stringify({ type: "session.closed" }));
        }
      });
    });
    await peer.setRemoteDescription({ type: "offer", sdp });
    const stream = await tone(0.1);
    stream.getAudioTracks().forEach((track) => peer.addTrack(track, stream));
    await peer.setLocalDescription(await peer.createAnswer());
    if (peer.iceGatheringState !== "complete")
      await new Promise((resolve, reject) => {
        const timer = setTimeout(
          () => reject(new Error("Synthetic ICE timeout")),
          10000,
        );
        peer.addEventListener("icegatheringstatechange", () => {
          if (peer.iceGatheringState === "complete") {
            clearTimeout(timer);
            resolve();
          }
        });
      });
    return peer.localDescription.sdp;
  };
  window.stopSyntheticAudio = async () => {
    test.sources.forEach(({ source, stream }) => {
      source.stop();
      stream.getTracks().forEach((track) => track.stop());
    });
    test.peers.forEach((peer) => peer.close());
    await Promise.all(test.sourceContexts.map((context) => context.close()));
  };
  window.EventSource = class {
    constructor() {
      setTimeout(() => {
        if (this.closed) return;
        this.onopen?.();
        this.onmessage?.({
          data: JSON.stringify({
            revision: 1,
            state: "idle",
            settings: { volume: 0.5 },
            devices: {
              mic: { muted: false },
              screen: { mood: "companion", rotation: 0 },
            },
          }),
        });
      }, 0);
    }
    close() {
      this.closed = true;
    }
  };
}

try {
  await start();
  browser = await chromium.launch({
    headless: true,
    args: ["--mute-audio"],
    ...(process.env.CHROMIUM_PATH
      ? { executablePath: process.env.CHROMIUM_PATH }
      : {}),
  });
  const context = await browser.newContext({
    viewport: { width: 1024, height: 600 },
  });
  await context.addInitScript(installSyntheticAudio);
  const page = await context.newPage();
  const failures = [],
    heartbeats = [],
    stops = [],
    captures = [];
  let capture = {
    enabled: true,
    capture: "off",
    ready: false,
    inputLevel: 0,
    outputLevel: 0,
    updatedAt: Date.now(),
  };
  let creates = 0;
  page.on("pageerror", (error) => failures.push(error.message));
  const status = {
    configured: true,
    available: true,
    active: false,
    uncertain: false,
    dailyMinutes: 20,
    usedSeconds: 0,
    remainingSeconds: 1200,
    idleSeconds: 30,
    sessionMinutes: 5,
    timezone: "America/Phoenix",
  };
  await context.route("**/*", async (route) => {
    const url = new URL(route.request().url());
    if (url.origin !== new URL(base).origin) {
      failures.push("Unexpected external network request");
      return route.abort();
    }
    if (!url.pathname.startsWith("/api/")) return route.continue();
    let result;
    switch (url.pathname) {
      case "/api/local-access":
        result = { required: false, authenticated: true };
        break;
      case "/api/voice/status":
        result = status;
        break;
      case "/api/voice/capture":
        if (route.request().method() === "POST") {
          const report = route.request().postDataJSON();
          captures.push(report);
          capture = {
            enabled: true,
            capture: report.state,
            ready: report.ready,
            inputLevel: report.inputLevel,
            outputLevel: report.outputLevel,
            updatedAt: Date.now(),
          };
        }
        result = capture;
        break;
      case "/api/voice/session": {
        creates++;
        const offer = route.request().postDataJSON().sdp;
        const sdp = await page.evaluate(
          (value) => window.createSyntheticAnswer(value),
          offer,
        );
        result = {
          id: "synthetic-session",
          sdp,
          deadline: Date.now() + 300000,
          idleSeconds: 30,
          remainingSeconds: 1200,
        };
        break;
      }
      case "/api/voice/heartbeat":
        heartbeats.push(route.request().postDataJSON());
        result = { ...status, active: true };
        break;
      case "/api/voice/stop":
        stops.push(route.request().postDataJSON());
        result = status;
        break;
      default:
        failures.push(`Unexpected API route ${url.pathname}`);
        result = { error: "Unexpected API" };
    }
    return route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify(result),
    });
  });
  await page.goto(`${base}/face`);
  const startButton = page.getByRole("button", {
    name: "Start voice conversation",
    exact: true,
  });
  await startButton.waitFor();
  assert.equal(
    await page.evaluate(() => window.syntheticVoice.microphoneCalls),
    0,
  );
  assert.equal(creates, 0);
  await startButton.click();
  await page.waitForFunction(
    () => document.querySelector("canvas")?.dataset.state === "speaking",
  );
  await page.locator('[data-capture="live"]').waitFor();
  assert.match(
    await page.locator('[data-capture="live"]').innerText(),
    /MIC LIVE/,
  );
  for (let i = 0; i < 40 && !heartbeats.some((beat) => beat.outputActive); i++)
    await page.waitForTimeout(100);
  assert.ok(
    heartbeats.some(
      (beat) => beat.outputActive && beat.diagnostics.receivedBytes > 0,
    ),
    "Actual remote tone reaches the face output analyser and heartbeat",
  );
  assert.deepEqual(
    await page.evaluate(() =>
      window.syntheticVoice.players.map((player) => ({
        muted: player.muted,
        paused: player.paused,
        hasStream: !!player.srcObject,
      })),
    ),
    [{ muted: true, paused: false, hasStream: true }],
  );
  await page
    .getByRole("button", { name: "End voice conversation", exact: true })
    .click();
  await startButton.waitFor();
  await page.locator('[data-capture="off"]').waitFor();
  await page.waitForFunction(() => {
    const test = window.syntheticVoice;
    return (
      test.inputTracks.every((track) => track.readyState === "ended") &&
      test.voiceContexts.every((audio) => audio.state === "closed") &&
      test.players.every((player) => player.paused && player.srcObject === null)
    );
  });
  assert.equal(creates, 1);
  assert.ok(stops.some((stop) => stop.id === "synthetic-session"));
  assert.ok(captures.some((report) => report.state === "live"));
  for (
    let i = 0;
    i < 40 && !captures.some((report) => report.state === "off");
    i++
  )
    await page.waitForTimeout(50);
  assert.ok(captures.some((report) => report.state === "off"));
  assert.deepEqual(failures, []);
  await page.evaluate(() => window.stopSyntheticAudio());
  console.log(
    "PASS actual browser WebRTC tone reaches face speaking state; muted playback driver and complete cleanup verified",
  );
  await context.close();
} finally {
  await browser?.close();
  if (server && server.exitCode === null) {
    const stopped = new Promise((resolve) => server.once("exit", resolve));
    server.send({ type: "shutdown" });
    await stopped;
  }
}
