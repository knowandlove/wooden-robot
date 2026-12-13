import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { chromium } from "playwright";
import { mkdir, mkdtemp, writeFile } from "node:fs/promises";
import { join } from "node:path";
import { tmpdir } from "node:os";

// All media, WebRTC, and API traffic is fake. The managed server renders the
// production page only; no core is started and no provider key file is loaded.
const phoneMode = process.argv.includes("--phone");
const testPort = process.env.VOICE_TEST_PORT || (phoneMode ? "3112" : "3110");
const base = process.env.TEST_BASE_URL || `http://127.0.0.1:${testPort}`;
let service;
let browser;
async function startService() {
  if (process.env.TEST_BASE_URL) return;
  service = spawn(
    process.execPath,
    [
      "--import",
      "./scripts/managed-child.mjs",
      "node_modules/next/dist/bin/next",
      "start",
      "--hostname",
      "127.0.0.1",
      "--port",
      testPort,
    ],
    {
      env: {
        ...process.env,
        ROBOT_LOCAL_TOKEN: "",
        ROBOT_ACCESS_SECRET: "",
        ROBOT_MEMORY_DB: "",
        ROBOT_REMOTE_ACCESS_FILE: "",
        ROBOT_VOICE_ENV_FILE: "",
      },
      windowsHide: true,
      stdio: ["ignore", "pipe", "pipe", "ipc"],
    },
  );
  let output = "";
  service.stdout.on("data", (chunk) => (output += chunk));
  service.stderr.on("data", (chunk) => (output += chunk));
  for (let attempt = 0; attempt < 100; attempt++) {
    if (service.exitCode !== null) throw new Error(output);
    try {
      if ((await fetch(`${base}/face`)).ok) return;
    } catch {}
    await new Promise((resolve) => setTimeout(resolve, 200));
  }
  throw new Error(`Voice test app startup timed out: ${output}`);
}
async function stopService() {
  if (!service || service.exitCode !== null) return;
  const stopped = new Promise((resolve) => service.once("exit", resolve));
  service.send({ type: "shutdown" });
  await stopped;
}

function installMediaFakes() {
  const mock = (window.voiceMock = {
    inputLevel: 0,
    outputLevel: 0,
    micDenied: false,
    deferMicrophone: false,
    resolveMicrophone: null,
    rejectMicrophone: null,
    captureOrder: [],
    playbackDenied: false,
    playCalls: 0,
    pauseCalls: 0,
    statsRejected: false,
    statsCalls: 0,
    mediaCalls: 0,
    stoppedInputTracks: 0,
    contextsCreated: 0,
    contextsClosed: 0,
    contexts: [],
    deferSessionClose: false,
    wakeRequests: 0,
    wakeReleases: 0,
    wakeLocks: [],
    peersCreated: 0,
    peersClosed: 0,
    channelNames: [],
    sentEvents: [],
    peers: [],
    streams: [],
    players: [],
  });
  function emit(target, type, properties = {}) {
    const event = new Event(type);
    Object.assign(event, properties);
    target.dispatchEvent(event);
    target[`on${type}`]?.(event);
  }
  Object.defineProperty(navigator, "wakeLock", {
    configurable: true,
    value: {
      async request(type) {
        if (type !== "screen")
          throw new Error("Only a screen wake lock is expected.");
        mock.wakeRequests++;
        const lock = new EventTarget();
        lock.released = false;
        lock.release = async () => {
          if (lock.released) return;
          lock.released = true;
          mock.wakeReleases++;
          emit(lock, "release");
        };
        mock.wakeLocks.push(lock);
        return lock;
      },
    },
  });
  class Track extends EventTarget {
    constructor(side) {
      super();
      this.kind = "audio";
      this.side = side;
      this.enabled = true;
      this.readyState = "live";
    }
    stop() {
      if (this.readyState === "ended") return;
      this.readyState = "ended";
      if (this.side === "input") mock.stoppedInputTracks++;
      if (this.side === "input") mock.captureOrder.push("track-stopped");
    }
  }
  class Stream {
    constructor(tracks = []) {
      this.tracks = tracks;
      mock.streams.push(this);
    }
    getTracks() {
      return this.tracks;
    }
    getAudioTracks() {
      return this.tracks;
    }
  }
  window.MediaStream = Stream;
  window.Audio = class extends EventTarget {
    constructor() {
      super();
      this.muted = false;
      this.autoplay = false;
      this.srcObject = null;
      this.paused = true;
      mock.players.push(this);
    }
    async play() {
      mock.playCalls++;
      if (mock.playbackDenied)
        throw new DOMException("Mock audio playback denied", "NotAllowedError");
      this.paused = false;
    }
    pause() {
      mock.pauseCalls++;
      this.paused = true;
    }
  };
  Object.defineProperty(navigator, "mediaDevices", {
    configurable: true,
    value: {
      async getUserMedia() {
        mock.mediaCalls++;
        if (mock.micDenied)
          throw new DOMException("Permission denied", "NotAllowedError");
        if (mock.deferMicrophone)
          await new Promise((resolve, reject) => {
            mock.resolveMicrophone = resolve;
            mock.rejectMicrophone = () =>
              reject(new DOMException("Permission denied", "NotAllowedError"));
          });
        return new Stream([new Track("input")]);
      },
    },
  });
  const originalFetch = window.fetch.bind(window);
  window.fetch = (resource, options) => {
    if (
      resource === "/api/voice/capture" &&
      typeof options?.body === "string"
    ) {
      if (JSON.parse(options.body).state === "off")
        mock.captureOrder.push("capture-off");
    }
    return originalFetch(resource, options);
  };
  class AudioNode {
    constructor(side, stream) {
      this.side = side;
      this.stream = stream;
      this.connections = [];
    }
    connect(destination) {
      this.connections.push(destination);
      if (this.side) destination.setSide(this.side, this.stream);
      return destination;
    }
    setSide(side, stream) {
      this.side = side;
      this.stream = stream;
      for (const node of this.connections) node.setSide(side, stream);
    }
    disconnect() {
      this.connections = [];
    }
  }
  class Analyser extends AudioNode {
    constructor() {
      super();
      this.fftSize = 256;
    }
    get frequencyBinCount() {
      return this.fftSize / 2;
    }
    get level() {
      if (this.side === "input") return mock.inputLevel;
      // Edge does not advance this remote RTC graph until a media element plays
      // the same stream. Keeping that element muted avoids doubled audio output.
      return mock.players.some(
        (player) =>
          player.muted && !player.paused && player.srcObject === this.stream,
      )
        ? mock.outputLevel
        : 0;
    }
    getFloatTimeDomainData(array) {
      const level = this.level;
      for (let i = 0; i < array.length; i++) array[i] = i % 2 ? level : -level;
    }
    getByteTimeDomainData(array) {
      const level = this.level;
      for (let i = 0; i < array.length; i++)
        array[i] = 128 + (i % 2 ? 1 : -1) * level * 127;
    }
  }
  class Context extends EventTarget {
    constructor() {
      super();
      mock.contextsCreated++;
      mock.contexts.push(this);
      this.state = "suspended";
      this.destination = new AudioNode();
    }
    get currentTime() {
      return performance.now() / 1000;
    }
    async resume() {
      this.state = "running";
      emit(this, "statechange");
    }
    async close() {
      if (this.state === "closed") return;
      this.state = "closed";
      mock.contextsClosed++;
      emit(this, "statechange");
    }
    createMediaStreamSource(stream) {
      return new AudioNode(stream.getAudioTracks()[0]?.side, stream);
    }
    createAnalyser() {
      return new Analyser();
    }
    createGain() {
      const gain = new AudioNode();
      gain.gain = {
        value: 1,
        setValueAtTime(value) {
          this.value = value;
        },
      };
      return gain;
    }
  }
  window.AudioContext = Context;
  window.webkitAudioContext = Context;
  class Channel extends EventTarget {
    constructor() {
      super();
      this.readyState = "connecting";
    }
    send(value) {
      const event = JSON.parse(value);
      mock.sentEvents.push(event);
      if (event.type === "session.close" && !mock.deferSessionClose) {
        setTimeout(
          () =>
            emit(this, "message", {
              data: JSON.stringify({ type: "session.closed" }),
            }),
          0,
        );
      }
    }
    close() {
      this.readyState = "closed";
      emit(this, "close");
    }
  }
  class Peer extends EventTarget {
    constructor() {
      super();
      mock.peersCreated++;
      mock.peers.push(this);
      this.connectionState = "new";
      this.iceConnectionState = "new";
      this.iceGatheringState = "new";
      this.localDescription = null;
      this.tracks = [];
    }
    createDataChannel(name) {
      mock.channelNames.push(name);
      this.channel = new Channel();
      return this.channel;
    }
    addTrack(track) {
      this.tracks.push(track);
      return {};
    }
    async createOffer() {
      if (!this.channel || !this.tracks.length)
        throw new Error("Create data channel and add mic before the offer");
      return { type: "offer", sdp: "mock-browser-offer" };
    }
    async setLocalDescription(description) {
      this.localDescription = description;
      this.iceGatheringState = "complete";
      emit(this, "icegatheringstatechange");
    }
    async setRemoteDescription(description) {
      if (
        description.type !== "answer" ||
        description.sdp !== "mock-provider-answer"
      )
        throw new Error("Unexpected answer");
      this.connectionState = "connected";
      this.iceConnectionState = "connected";
      this.channel.readyState = "open";
      emit(this, "connectionstatechange");
      emit(this.channel, "open");
      const track = new Track("output");
      emit(this, "track", { track, streams: [new Stream([track])] });
      setTimeout(
        () =>
          emit(this.channel, "message", {
            data: JSON.stringify({
              type: "session.started",
              session: { id: "mock-provider-session" },
            }),
          }),
        0,
      );
    }
    async getStats() {
      mock.statsCalls++;
      if (mock.statsRejected)
        throw new Error("Mock WebRTC statistics unavailable");
      return new Map([
        [
          "inbound-audio",
          {
            type: "inbound-rtp",
            kind: "audio",
            bytesReceived: 4242,
            totalAudioEnergy: 0.75,
            deviceId: "DO_NOT_SEND_DEVICE",
            transcript: "DO_NOT_SEND_TRANSCRIPT",
          },
        ],
        [
          "outbound-audio",
          {
            type: "outbound-rtp",
            kind: "audio",
            bytesReceived: 100000,
            totalAudioEnergy: 100,
          },
        ],
        [
          "inbound-video",
          {
            type: "inbound-rtp",
            kind: "video",
            bytesReceived: 200000,
            totalAudioEnergy: 200,
          },
        ],
        [
          "negative-audio",
          {
            type: "inbound-rtp",
            kind: "audio",
            bytesReceived: -100,
            totalAudioEnergy: -1,
          },
        ],
        [
          "nonfinite-audio",
          {
            type: "inbound-rtp",
            kind: "audio",
            bytesReceived: Number.NaN,
            totalAudioEnergy: Number.POSITIVE_INFINITY,
          },
        ],
      ]);
    }
    close() {
      if (this.connectionState === "closed") return;
      mock.peersClosed++;
      this.connectionState = "closed";
      this.iceConnectionState = "closed";
      emit(this, "connectionstatechange");
    }
  }
  window.RTCPeerConnection = Peer;
  const snapshot = {
    revision: 1,
    cartridgeContext: "activation-one",
    state: "idle",
    simulator: true,
    provider: "mock",
    settings: {
      name: "Robot",
      volume: 0.5,
      ledBrightness: 0.2,
      screenRotation: 0,
    },
    cartridges: [],
    activeCartridge: null,
    focusEndsAt: null,
    musicPlaying: false,
    transcript: "",
    reply: "",
    error: null,
    events: [],
    devices: {
      servos: { pan: 0, tilt: 0, connected: true },
      leds: { brightness: 0.2, color: "#ffffff" },
      mic: { muted: false, capturing: false, direction: 0, connected: true },
      speaker: { playing: false, text: "", volume: 0.5 },
      camera: { enabled: false, identity: null },
      screen: {
        state: "idle",
        mood: "companion",
        rotation: 0,
        connected: true,
      },
      nfc: { tag: null },
      hub: { connected: true },
    },
  };
  window.EventSource = class extends EventTarget {
    constructor() {
      super();
      this.readyState = 1;
      mock.publishContext = (context) => {
        snapshot.revision++;
        snapshot.cartridgeContext = context;
        emit(this, "message", { data: JSON.stringify(snapshot) });
      };
      setTimeout(() => {
        if (this.readyState !== 1) return;
        emit(this, "open");
        emit(this, "message", { data: JSON.stringify(snapshot) });
      }, 0);
    }
    close() {
      this.readyState = 2;
    }
  };
}

async function fixture(options = {}) {
  const context = await browser.newContext({
    viewport: options.viewport ?? { width: 1024, height: 600 },
  });
  const record = {
    authenticated: options.signedIn ?? true,
    signIns: [],
    deniedPaths: [],
    creates: [],
    stops: [],
    heartbeats: [],
    captures: [],
    rejectCapture: false,
    sharedUnknown: false,
    resets: [],
    rejectReset: false,
    capture: {
      enabled: true,
      capture: "off",
      ready: false,
      inputLevel: 0,
      outputLevel: 0,
      updatedAt: Date.now(),
    },
    errors: [],
    external: [],
  };
  let releaseCreate;
  const gate = options.delayCreate
    ? new Promise((resolve) => (releaseCreate = resolve))
    : Promise.resolve();
  let releaseStop;
  const stopGate = options.delayStop
    ? new Promise((resolve) => (releaseStop = resolve))
    : Promise.resolve();
  const status = {
    configured: true,
    available: true,
    active: false,
    uncertain: false,
    dailyMinutes: 20,
    usedSeconds: 0,
    remainingSeconds: 1200,
    idleSeconds: options.idleSeconds ?? 30,
    sessionMinutes: 5,
    timezone: "America/Los_Angeles",
    reasoning: {
      working: Boolean(options.reasoningWorking),
      state: options.reasoningWorking ? "working" : "idle",
    },
  };
  await context.addInitScript(installMediaFakes);
  if (options.measure) {
    await context.addInitScript(() => {
      window.voiceTiming = [];
      const original = window.requestAnimationFrame.bind(window);
      window.requestAnimationFrame = (callback) =>
        original((at) => {
          const start = performance.now();
          callback(at);
          window.voiceTiming.push({ at, duration: performance.now() - start });
        });
    });
  }
  await context.route("**/*", async (route) => {
    const request = route.request();
    const url = new URL(request.url());
    if (url.origin !== new URL(base).origin) {
      record.external.push(request.url());
      await route.abort();
      return;
    }
    if (!url.pathname.startsWith("/api/")) return route.continue();
    if (url.pathname !== "/api/local-access" && !record.authenticated) {
      record.deniedPaths.push(url.pathname);
      await route.fulfill({
        status: 401,
        contentType: "application/json",
        body: JSON.stringify({ error: "Owner sign-in required." }),
      });
      return;
    }
    let value;
    let code = 200;
    switch (url.pathname) {
      case "/api/local-access":
        if (request.method() === "POST") {
          record.signIns.push(request.postDataJSON());
          assert.deepEqual(request.postDataJSON(), { signIn: true });
          record.authenticated = true;
        } else if (request.method() === "DELETE") record.authenticated = false;
        value = {
          required: Boolean(options.requireAuth || options.remoteOwner),
          authenticated: record.authenticated,
          mode: options.remoteOwner ? "tailscale" : "local",
        };
        break;
      case "/api/voice/status":
        value = status;
        break;
      case "/api/voice/capture":
        if (request.method() === "POST") {
          const report = request.postDataJSON();
          record.captures.push(report);
          if (!record.rejectCapture)
            record.capture = {
              enabled: true,
              capture: report.state,
              ready: report.ready,
              inputLevel: report.inputLevel,
              outputLevel: report.outputLevel,
              updatedAt: Date.now(),
            };
        }
        code = record.rejectCapture ? 503 : 200;
        value = record.rejectCapture
          ? { error: "Capture lease unavailable." }
          : record.sharedUnknown && record.capture.capture !== "live"
            ? { ...record.capture, capture: "unknown" }
            : record.capture;
        break;
      case "/api/voice/capture/reset":
        record.resets.push(request.postDataJSON());
        if (record.rejectReset) {
          record.capture = {
            ...record.capture,
            capture: "live",
            ready: true,
            updatedAt: Date.now(),
          };
          code = 409;
          value = {
            error:
              "A robot voice page is still reporting microphone activity or permission setup. Close it first.",
          };
        } else {
          record.capture = {
            enabled: true,
            capture: "off",
            ready: false,
            inputLevel: 0,
            outputLevel: 0,
            updatedAt: Date.now(),
          };
          value = {
            ...record.capture,
            message:
              "Stale reports cleared using your confirmation. This does not stop microphones.",
          };
        }
        break;
      case "/api/voice/session": {
        record.creates.push(request.postDataJSON());
        await gate;
        if (options.capRejected) {
          code = 403;
          value = { error: "Daily voice limit reached." };
        } else {
          value = {
            id: `mock-session-${record.creates.length}`,
            sdp: "mock-provider-answer",
            deadline: Date.now() + 300000,
            idleSeconds: status.idleSeconds,
            remainingSeconds: 1200,
          };
        }
        break;
      }
      case "/api/voice/heartbeat":
        record.heartbeats.push(request.postDataJSON());
        code = options.heartbeatRejected ? 503 : 200;
        value = options.heartbeatRejected
          ? { error: "Mock hub unavailable" }
          : { ...status, active: true };
        break;
      case "/api/voice/stop":
        record.stops.push(request.postDataJSON());
        await stopGate;
        value = status;
        break;
      default:
        record.errors.push(`Unexpected API route: ${url.pathname}`);
        code = 500;
        value = { error: "Unmocked route" };
    }
    await route.fulfill({
      status: code,
      contentType: "application/json",
      body: JSON.stringify(value),
    });
  });
  const page = await context.newPage();
  page.on("pageerror", (error) => record.errors.push(error.message));
  await page.goto(`${base}${options.path || "/face"}`);
  const start = page.getByRole("button", {
    name: "Start voice conversation",
    exact: true,
  });
  const end = page.getByRole("button", {
    name: "End voice conversation",
    exact: true,
  });
  if (options.path === "/talk") {
    await page.locator("main[data-voice-phase]").waitFor();
    if (record.authenticated) await start.waitFor();
    else await page.getByRole("region", { name: "Owner sign-in" }).waitFor();
  } else if (!options.path || options.path === "/face") await start.waitFor();
  else await page.locator("canvas").waitFor();
  return {
    page,
    status,
    record,
    start,
    end,
    releaseCreate,
    releaseStop,
    async captured(state) {
      const area =
        options.path === "/talk"
          ? page.getByRole("region", { name: "This device microphone" })
          : page;
      await area.locator(`[data-capture="${state}"]`).waitFor();
    },
    async reported(state) {
      for (let i = 0; i < 100; i++) {
        if (record.captures.some((report) => report.state === state)) return;
        await page.waitForTimeout(20);
      }
      assert.fail(`No ${state} capture report received`);
    },
    async connected() {
      await page.waitForFunction(
        () => document.querySelector("main")?.dataset.voicePhase === "active",
      );
    },
    async phase(expected) {
      await page.waitForFunction(
        (value) => document.querySelector("canvas")?.dataset.state === value,
        expected,
      );
    },
    async cleaned() {
      await page.waitForFunction(() => {
        const m = window.voiceMock;
        return (
          m.contextsCreated === m.contextsClosed &&
          m.peersCreated === m.peersClosed &&
          m.players.every(
            (player) => player.paused && player.srcObject === null,
          ) &&
          m.streams.every((stream) =>
            stream
              .getAudioTracks()
              .every(
                (track) =>
                  track.side !== "input" || track.readyState === "ended",
              ),
          )
        );
      });
    },
    async close() {
      releaseCreate?.();
      releaseStop?.();
      await context.close();
      assert.deepEqual(record.external, [], "No external network requests");
      assert.deepEqual(record.errors, [], "No browser or unmocked API errors");
    },
  };
}

async function measureFace(directory) {
  await mkdir(directory, { recursive: true });
  const f = await fixture({ measure: true });
  const results = {
    browser: browser.version(),
    viewport: { width: 1024, height: 600 },
    samples: [],
  };
  const quantile = (values, proportion) => {
    const sorted = [...values].sort((a, b) => a - b);
    return (
      sorted[
        Math.min(sorted.length - 1, Math.floor(sorted.length * proportion))
      ] ?? 0
    );
  };
  async function sample(name, inputLevel = 0, outputLevel = 0) {
    await f.page.evaluate(
      ({ inputLevel, outputLevel }) => {
        Object.assign(window.voiceMock, { inputLevel, outputLevel });
      },
      { inputLevel, outputLevel },
    );
    await f.page.waitForTimeout(250);
    await f.page.evaluate(() => {
      window.voiceTiming = [];
    });
    await f.page.waitForTimeout(2500);
    const frames = await f.page.evaluate(() => window.voiceTiming);
    const intervals = frames
      .slice(1)
      .map((frame, i) => frame.at - frames[i].at)
      .filter((value) => value > 0);
    const durations = frames.map((frame) => frame.duration);
    const screenshot = join(directory, `${name}.png`);
    await f.page.screenshot({ path: screenshot });
    results.samples.push({
      name,
      state: await f.page.locator("canvas").getAttribute("data-state"),
      phase: await f.page.locator("main").getAttribute("data-voice-phase"),
      frames: frames.length,
      fps:
        (intervals.length * 1000) /
        intervals.reduce((sum, value) => sum + value, 0),
      intervalP50Ms: quantile(intervals, 0.5),
      intervalP95Ms: quantile(intervals, 0.95),
      intervalMaxMs: Math.max(0, ...intervals),
      callbackP50Ms: quantile(durations, 0.5),
      callbackP95Ms: quantile(durations, 0.95),
      screenshot,
    });
  }
  try {
    await sample("idle");
    await f.start.click();
    await f.connected();
    await sample("capture-ready");
    await sample("input", 0.2);
    await sample("output", 0, 0.2);
    await sample("overlap", 0.2, 0.2);
    await sample("quiet");
    await f.end.click();
    await f.cleaned();
    await writeFile(
      join(directory, "timings.json"),
      JSON.stringify(results, null, 2),
    );
    console.log(JSON.stringify(results));
  } finally {
    await f.close();
  }
}

async function testCartridgeStops(options = {}) {
  for (const step of ["permission", "setup", "active"]) {
    const f = await fixture({ ...options, delayCreate: step === "setup" });
    try {
      if (step === "permission")
        await f.page.evaluate(() => {
          window.voiceMock.deferMicrophone = true;
        });
      await f.start.click();
      if (step === "permission") {
        await f.page.waitForFunction(
          () => !!window.voiceMock.resolveMicrophone,
        );
      } else if (step === "setup") {
        for (let i = 0; i < 100 && !f.record.creates.length; i++)
          await f.page.waitForTimeout(20);
      } else await f.connected();
      if (step !== "permission")
        assert.equal(f.record.creates[0].cartridgeContext, "activation-one");

      // An active profile edit rotates the activation even with the same card ID.
      await f.page.evaluate(() =>
        window.voiceMock.publishContext("activation-two"),
      );
      if (step === "permission") {
        await f.page.locator('main[data-voice-phase="closing"]').waitFor();
        await f.captured("requesting");
        await f.page.evaluate(() => window.voiceMock.resolveMicrophone());
      }
      await f.page.waitForFunction(
        () => window.voiceMock.stoppedInputTracks === 1,
      );
      f.releaseCreate?.();
      await f.cleaned();
      await f.reported("off");
      if (step !== "permission") {
        await waitForStops(f);
        assert.equal(f.record.stops[0].id, "mock-session-1");
      }
      await f.page.locator('main[data-voice-phase="idle"]').waitFor();
      assert.equal(f.record.creates.length, step === "permission" ? 0 : 1);
      assert.equal(await f.page.evaluate(() => window.voiceMock.mediaCalls), 1);
      console.log(
        `PASS cartridge change cancels ${step} without reopening audio`,
      );
    } finally {
      await f.close();
    }
  }
}

async function testVoice() {
  await testCartridgeStops();
  {
    const f = await fixture();
    try {
      await f.page
        .getByText(
          "Tap to talk to AI. Your microphone audio goes to OpenAI. Tap again to end.",
          { exact: true },
        )
        .waitFor();
      await f.page.waitForTimeout(1200);
      await f.captured("off");
      assert.equal(
        await f.page.evaluate(() => window.voiceMock.mediaCalls),
        0,
        "Idle face never requests microphone",
      );
      assert.equal(
        f.record.creates.length,
        0,
        "Idle face never creates a provider session",
      );
      await f.start.click();
      await f.connected();
      await f.phase("listening");
      await f.captured("live");
      assert.match(
        await f.page.locator('[data-capture="live"]').innerText(),
        /MIC LIVE/,
      );
      assert.equal(f.record.creates.length, 1);
      assert.equal(f.record.creates[0].sdp, "mock-browser-offer");
      assert.ok(f.record.creates[0].clientId);
      assert.deepEqual(
        await f.page.evaluate(() => window.voiceMock.channelNames),
        ["oai-events"],
      );
      await f.page.evaluate(() => {
        window.voiceMock.inputLevel = 0.2;
      });
      await f.page.waitForTimeout(250);
      await f.page.evaluate(() => {
        window.voiceMock.inputLevel = 0;
      });
      await f.page.waitForTimeout(250);
      await f.phase("listening");
      f.status.reasoning = { working: true, state: "working" };
      await f.phase("thinking");
      await f.captured("live");
      await f.page.evaluate(() => {
        window.voiceMock.outputLevel = 0.2;
      });
      await f.phase("speaking");
      await f.captured("live");
      f.status.reasoning = { working: false, state: "idle" };
      assert.equal(
        await f.page.evaluate(() => window.voiceMock.playCalls),
        1,
        "Remote WebRTC playback is explicitly started",
      );
      await f.page.waitForTimeout(2100);
      assert.ok(
        f.record.heartbeats.some((beat) => beat.inputActive === true),
        "Heartbeat reports a short microphone burst between heartbeat samples",
      );
      assert.ok(
        f.record.heartbeats.some((beat) => beat.outputActive === true),
        "Heartbeat reports audible playback",
      );
      assert.deepEqual(
        f.record.heartbeats.at(-1).diagnostics,
        {
          audioState: "running",
          connectionState: "connected",
          receivedBytes: 4242,
          receivedEnergy: 0.75,
          outputTrack: true,
        },
        "Diagnostics include only valid inbound-audio counters and playback state",
      );
      assert.ok(
        !JSON.stringify(f.record.heartbeats).includes("DO_NOT_SEND"),
        "Diagnostics exclude device identifiers and transcripts",
      );
      await f.page.evaluate(() => {
        window.voiceMock.inputLevel = 0.2;
      });
      await f.page.waitForTimeout(1100);
      await f.captured("live");
      await f.phase("speaking");
      assert.ok(
        f.record.captures.some(
          (report) =>
            report.state === "live" &&
            report.ready &&
            report.inputLevel > 0 &&
            report.outputLevel > 0,
        ),
        "Capture reports simultaneous input and output activity",
      );
      await f.page.evaluate(() => {
        window.voiceMock.inputLevel = 0;
        window.voiceMock.outputLevel = 0;
      });
      await f.page.waitForTimeout(300);
      await f.phase("listening");
      await f.captured("live");
      await f.end.click();
      await f.cleaned();
      await f.captured("off");
      await f.reported("off");
      assert.ok(
        f.record.captures.every(
          (report, index, all) =>
            typeof report.clientId === "string" &&
            report.clientId === all[0].clientId &&
            Number.isSafeInteger(report.sequence) &&
            (index === 0 || report.sequence > all[index - 1].sequence),
        ),
        "Capture reports use a stable client identity and increasing sequence",
      );
      await f.start.waitFor();
      assert.equal(
        await f.page.evaluate(() => window.voiceMock.stoppedInputTracks),
        1,
      );
      assert.ok(f.record.stops.some((stop) => stop.id === "mock-session-1"));
      assert.deepEqual(
        await f.page.evaluate(() =>
          window.voiceMock.sentEvents.map((event) => event.type),
        ),
        ["session.close"],
      );
      assert.deepEqual(await f.page.locator("canvas").boundingBox(), {
        x: 0,
        y: 0,
        width: 1024,
        height: 600,
      });
      assert.deepEqual(
        await f.page
          .locator("canvas")
          .evaluate((canvas) =>
            Array.from(canvas.getContext("2d").getImageData(0, 0, 1, 1).data),
          ),
        [0, 0, 0, 255],
      );
      await f.page.waitForTimeout(1000);
      assert.equal(
        f.record.creates.length,
        1,
        "Stop never reconnects automatically",
      );
      console.log(
        "PASS truthful mic badge through listening, actual thinking, speaking, overlap and silence; capture and heartbeat cleanup",
      );
    } finally {
      await f.close();
    }
  }
  {
    const f = await fixture();
    try {
      await f.page.evaluate(() => {
        window.voiceMock.statsRejected = true;
      });
      await f.start.click();
      await f.connected();
      await f.page.waitForTimeout(2200);
      assert.ok(await f.page.evaluate(() => window.voiceMock.statsCalls > 0));
      assert.ok(
        f.record.heartbeats.length > 0,
        "Heartbeat still runs when WebRTC statistics are unavailable",
      );
      assert.equal(
        f.record.stops.length,
        0,
        "Unavailable diagnostics never terminate voice",
      );
      await f.end.click();
      await f.cleaned();
      console.log("PASS unavailable WebRTC diagnostics leave voice connected");
    } finally {
      await f.close();
    }
  }
  {
    const f = await fixture();
    try {
      await f.page.evaluate(() => {
        window.voiceMock.playbackDenied = true;
      });
      await f.start.click();
      await f.page.waitForFunction(() => window.voiceMock.playCalls === 1);
      await f.cleaned();
      await f.start.waitFor();
      assert.equal(
        await f.page.evaluate(() => window.voiceMock.stoppedInputTracks),
        1,
      );
      assert.ok(
        f.record.stops.some((stop) => stop.id === "mock-session-1"),
        "Denied output playback closes the paid session",
      );
      await f.page.waitForTimeout(1200);
      assert.equal(
        f.record.creates.length,
        1,
        "Denied output playback never retries automatically",
      );
      console.log(
        "PASS denied audio playback closes microphone, session, and retained media stream",
      );
    } finally {
      await f.close();
    }
  }
  {
    const f = await fixture({ capRejected: true });
    try {
      await f.start.click();
      await f.page
        .getByText("Daily voice limit reached.", { exact: false })
        .waitFor();
      await f.cleaned();
      assert.equal(f.record.creates.length, 1);
      assert.equal(
        f.record.stops.length,
        0,
        "A rejected creation has no provider session to stop",
      );
      console.log("PASS daily-cap rejection releases microphone and transport");
    } finally {
      await f.close();
    }
  }
  {
    const f = await fixture();
    try {
      await f.page.evaluate(() => {
        window.voiceMock.micDenied = true;
      });
      await f.start.click();
      await f.cleaned();
      await f.start.waitFor();
      assert.equal(await f.page.evaluate(() => window.voiceMock.mediaCalls), 1);
      assert.equal(
        f.record.creates.length,
        0,
        "Denied microphone never creates a paid session",
      );
      console.log("PASS denied microphone creates no session");
    } finally {
      await f.close();
    }
  }
  {
    const f = await fixture({ idleSeconds: 1 });
    try {
      await f.start.click();
      await f.connected();
      await f.phase("listening");
      await f.page.evaluate(() => {
        window.voiceMock.outputLevel = 0.2;
      });
      await f.phase("speaking");
      await f.page.waitForTimeout(1500);
      assert.equal(
        f.record.stops.length,
        0,
        "Audible playback resets the quiet period even without transcripts",
      );
      await f.page.evaluate(() => {
        window.voiceMock.outputLevel = 0;
      });
      await f.cleaned();
      await f.start.waitFor();
      assert.equal(f.record.creates.length, 1);
      assert.ok(f.record.stops.some((stop) => stop.id === "mock-session-1"));
      await f.page.waitForTimeout(1200);
      assert.equal(f.record.creates.length, 1);
      console.log("PASS quiet timeout closes session and stays idle");
    } finally {
      await f.close();
    }
  }
  {
    const f = await fixture({ idleSeconds: 1, reasoningWorking: true });
    try {
      await f.start.click();
      await f.connected();
      await f.phase("thinking");
      await f.page.waitForTimeout(1600);
      assert.equal(
        f.record.stops.length,
        0,
        "Actual backend work defers local quiet closure",
      );
      f.status.reasoning = { working: false, state: "idle" };
      await f.cleaned();
      assert.equal(f.record.creates.length, 1);
      console.log(
        "PASS actual reasoning drives thinking and quiet policy resumes afterwards",
      );
    } finally {
      await f.close();
    }
  }
  {
    const f = await fixture({ heartbeatRejected: true });
    try {
      await f.start.click();
      await f.page
        .getByText("Connection to the hub was lost. Conversation ended.", {
          exact: true,
        })
        .waitFor();
      await f.cleaned();
      await f.start.waitFor();
      assert.ok(f.record.heartbeats.length > 0);
      assert.ok(f.record.stops.some((stop) => stop.id === "mock-session-1"));
      await f.page.waitForTimeout(1200);
      assert.equal(
        f.record.creates.length,
        1,
        "Lost hub connection never reconnects automatically",
      );
      console.log(
        "PASS failed heartbeat closes microphone and provider transport",
      );
    } finally {
      await f.close();
    }
  }
  {
    const f = await fixture({ delayCreate: true });
    try {
      await f.start.click();
      await f.end.waitFor();
      for (let i = 0; i < 100 && !f.record.creates.length; i++)
        await f.page.waitForTimeout(20);
      assert.equal(f.record.creates.length, 1, "Creation is in flight");
      await f.captured("live");
      assert.equal(
        await f.page.locator("main").getAttribute("data-voice-phase"),
        "connecting",
      );
      await f.page.waitForTimeout(1100);
      assert.ok(
        f.record.captures.some(
          (report) => report.state === "live" && !report.ready,
        ),
        "Live microphone is reported before the provider is ready",
      );
      await f.end.click();
      await f.page.waitForFunction(
        () => window.voiceMock.stoppedInputTracks === 1,
      );
      f.releaseCreate();
      await f.cleaned();
      await f.captured("off");
      await f.reported("off");
      for (let i = 0; i < 100 && !f.record.stops.length; i++)
        await f.page.waitForTimeout(20);
      assert.ok(
        f.record.stops.some((stop) => stop.id === "mock-session-1"),
        "Cancelled setup closes the late server session",
      );
      assert.equal(f.record.creates.length, 1);
      console.log(
        "PASS setup gap shows live mic; cancellation closes late session without reconnecting",
      );
    } finally {
      await f.close();
    }
  }
  {
    const f = await fixture();
    try {
      await f.page.evaluate(() => {
        window.voiceMock.deferMicrophone = true;
      });
      await f.start.click();
      await f.page.waitForFunction(
        () => window.voiceMock.resolveMicrophone !== null,
      );
      await f.captured("requesting");
      await f.reported("requesting");
      await f.page.waitForTimeout(1200);
      assert.equal(f.record.creates.length, 0);
      assert.equal(
        await f.page.locator('[data-capture="live"]').count(),
        0,
        "Pending permission never claims a live microphone",
      );
      await f.end.click();
      await f.page.waitForFunction(
        () => document.querySelector("main")?.dataset.voicePhase === "closing",
      );
      await f.page
        .locator('[data-capture="requesting"], [data-capture="unknown"]')
        .waitFor();
      await f.page.waitForTimeout(250);
      assert.equal(
        await f.page.locator('[data-capture="off"]').count(),
        0,
        "Cancellation cannot claim OFF while native permission is pending",
      );
      assert.equal(
        f.record.captures.some((report) => report.state === "off"),
        false,
        "Pending native capture cannot publish OFF",
      );
      assert.equal(
        await f.start.count(),
        0,
        "A second capture cannot start while cancellation awaits native permission",
      );
      await f.page.evaluate(() => window.voiceMock.resolveMicrophone());
      await f.page.waitForFunction(
        () => window.voiceMock.stoppedInputTracks === 1,
      );
      await f.cleaned();
      await f.captured("off");
      await f.reported("off");
      const order = await f.page.evaluate(() => window.voiceMock.captureOrder);
      assert.ok(
        order.indexOf("track-stopped") >= 0 &&
          order.indexOf("capture-off") > order.indexOf("track-stopped"),
        "Late microphone grant is stopped before OFF is published",
      );
      assert.equal(
        f.record.creates.length,
        0,
        "Late microphone permission cannot resurrect a cancelled session",
      );
      console.log(
        "PASS pending cancellation remains visible until late microphone acquisition is stopped",
      );
    } finally {
      await f.close();
    }
  }
  {
    const f = await fixture();
    try {
      f.record.sharedUnknown = true;
      await f.page.evaluate(() => {
        window.voiceMock.deferMicrophone = true;
      });
      await f.start.click();
      await f.page.waitForFunction(
        () => window.voiceMock.rejectMicrophone !== null,
      );
      await f.captured("unknown");
      assert.equal(
        await f.page.locator('[data-capture="requesting"]').count(),
        0,
        "Shared uncertainty outranks a local pending request",
      );
      await f.end.click();
      await f.page.waitForFunction(
        () => document.querySelector("main")?.dataset.voicePhase === "closing",
      );
      await f.captured("unknown");
      assert.equal(
        f.record.captures.some((report) => report.state === "off"),
        false,
      );
      await f.page.evaluate(() => window.voiceMock.rejectMicrophone());
      await f.cleaned();
      await f.reported("off");
      await f.start.waitFor();
      await f.captured("unknown");
      assert.equal(f.record.creates.length, 0);
      assert.equal(
        await f.page.evaluate(() => window.voiceMock.stoppedInputTracks),
        0,
        "A denied permission never produced a track",
      );
      console.log(
        "PASS late permission refusal completes cancellation without hiding another unknown capture",
      );
    } finally {
      await f.close();
    }
  }
  {
    const f = await fixture();
    try {
      await f.start.click();
      await f.connected();
      await f.captured("live");
      f.record.rejectCapture = true;
      await f.cleaned();
      await f.start.waitFor();
      assert.ok(f.record.stops.some((stop) => stop.id === "mock-session-1"));
      assert.equal(
        await f.page.locator('[data-capture="live"]').count(),
        0,
        "Failed capture lease cannot leave a live-mic claim",
      );
      await f.page.waitForTimeout(1200);
      assert.equal(f.record.creates.length, 1);
      console.log(
        "PASS capture lease failure stops local microphone and provider session",
      );
    } finally {
      await f.close();
    }
  }
  {
    const f = await fixture({ path: "/" });
    try {
      const monitor = f.page.locator("[data-voice-monitor]");
      await monitor.waitFor();
      f.record.capture = {
        enabled: true,
        capture: "live",
        ready: false,
        inputLevel: 0,
        outputLevel: 0,
        updatedAt: Date.now(),
      };
      await monitor.locator('[data-capture="live"]').waitFor();
      await f.page.getByText("voice: connecting", { exact: true }).waitFor();
      assert.equal(
        await f.page.evaluate(() => window.voiceMock.mediaCalls),
        0,
        "Dashboard observes capture without opening its own microphone",
      );
      f.record.capture = {
        ...f.record.capture,
        ready: true,
        outputLevel: 0.5,
      };
      await f.page.getByText("voice: speaking", { exact: true }).waitFor();
      assert.equal(
        await f.page.locator("canvas").first().getAttribute("data-state"),
        "speaking",
      );
      f.record.capture = {
        ...f.record.capture,
        capture: "unknown",
        updatedAt: Date.now() - 10000,
      };
      await monitor.locator('[data-capture="unknown"]').waitFor();
      assert.equal(
        await monitor.locator('[data-capture="off"]').count(),
        0,
        "Stale capture evidence never displays microphone off",
      );
      f.record.capture = {
        ...f.record.capture,
        capture: "live",
        updatedAt: Date.now(),
      };
      await monitor.locator('[data-capture="live"]').waitFor();
      f.record.rejectCapture = true;
      await monitor.locator('[data-capture="unknown"]').waitFor();
      assert.equal(f.record.creates.length, 0);
      console.log(
        "PASS dashboard reports actual capture, stale unknown and failed-monitor unknown without capture",
      );
    } finally {
      await f.close();
    }
  }
  {
    const f = await fixture({ path: "/" });
    try {
      const monitor = f.page.locator("[data-voice-monitor]");
      f.record.capture = {
        ...f.record.capture,
        capture: "unknown",
        updatedAt: Date.now() - 10000,
      };
      await monitor.locator('[data-capture="unknown"]').waitFor();
      const confirm = f.page.getByRole("checkbox", {
        name: "All robot voice pages are closed",
        exact: true,
      });
      const reset = f.page.getByRole("button", {
        name: "Reset stale reports",
        exact: true,
      });
      assert.equal(
        await reset.isDisabled(),
        true,
        "Reset requires an explicit closed-pages confirmation",
      );
      await confirm.check();
      await reset.click();
      await monitor.locator('[data-capture="off"]').waitFor();
      assert.deepEqual(f.record.resets, [{ confirmed: true }]);
      await monitor
        .getByText(
          "Stale reports cleared using your confirmation. This does not stop microphones.",
          { exact: true },
        )
        .waitFor();
      f.record.capture = {
        ...f.record.capture,
        capture: "unknown",
        updatedAt: Date.now() - 10000,
      };
      await monitor.locator('[data-capture="unknown"]').waitFor();
      await confirm.check();
      // A fresh capture can appear after this dashboard snapshot but before reset.
      f.record.rejectReset = true;
      await reset.click();
      await f.page
        .getByRole("alert")
        .filter({
          hasText:
            "A robot voice page is still reporting microphone activity or permission setup. Close it first.",
        })
        .waitFor();
      await monitor.locator('[data-capture="live"]').waitFor();
      assert.equal(f.record.capture.capture, "live");
      assert.deepEqual(f.record.resets, [
        { confirmed: true },
        { confirmed: true },
      ]);
      assert.equal(await f.page.evaluate(() => window.voiceMock.mediaCalls), 0);
      console.log(
        "PASS stale-reset confirmation, success notice, and fresh-capture refusal",
      );
    } finally {
      await f.close();
    }
  }
}

async function waitForStops(f) {
  for (let i = 0; i < 100; i++) {
    if (f.record.stops.length) return;
    await f.page.waitForTimeout(20);
  }
  assert.fail("The phone must ask the hub to close its session.");
}

async function assertPhoneIdle(f) {
  await f.page.waitForTimeout(300);
  assert.deepEqual(
    await f.page.evaluate(() => ({
      microphone: window.voiceMock.mediaCalls,
      audioContexts: window.voiceMock.contextsCreated,
      wakeLocks: window.voiceMock.wakeRequests,
    })),
    { microphone: 0, audioContexts: 0, wakeLocks: 0 },
  );
  assert.equal(
    f.record.creates.length,
    0,
    "An idle phone creates no paid voice session.",
  );
}

async function testPhoneVoice() {
  const phone = { path: "/talk", viewport: { width: 390, height: 844 } };
  await testCartridgeStops({ ...phone, remoteOwner: true });
  const screenshots = await mkdtemp(
    join(tmpdir(), "robot-phone-voice-images-"),
  );
  {
    const f = await fixture({ ...phone, requireAuth: true, signedIn: false });
    try {
      await assertPhoneIdle(f);
      assert.equal(
        await f.start.count(),
        0,
        "An unpaired phone has no voice start control.",
      );
      assert.equal(await f.end.count(), 0);
      assert.equal(f.record.captures.length, 0);
      console.log(
        "PASS phone: unpaired access exposes no start control, microphone request, wake lock, or paid session",
      );
    } finally {
      await f.close();
    }
  }
  {
    const f = await fixture({ ...phone, remoteOwner: true, signedIn: false });
    try {
      await assertPhoneIdle(f);
      const signIn = f.page.getByRole("button", {
        name: "Sign in to robot",
        exact: true,
      });
      const contrast = await signIn.evaluate((button) => {
        const style = getComputedStyle(button);
        const luminance = (color) => {
          const channels = color
            .match(/[\d.]+/g)
            .slice(0, 3)
            .map(Number)
            .map((value) => {
              const normalized = value / 255;
              return normalized <= 0.04045
                ? normalized / 12.92
                : ((normalized + 0.055) / 1.055) ** 2.4;
            });
          return (
            channels[0] * 0.2126 + channels[1] * 0.7152 + channels[2] * 0.0722
          );
        };
        const foreground = luminance(style.color),
          background = luminance(style.backgroundColor);
        return (
          (Math.max(foreground, background) + 0.05) /
          (Math.min(foreground, background) + 0.05)
        );
      });
      assert.ok(
        contrast >= 4.5,
        "The owner sign-in button needs readable text contrast on its actual background.",
      );
      await f.page
        .getByRole("button", { name: "Sign in to robot", exact: true })
        .click();
      await f.start.waitFor();
      assert.deepEqual(f.record.signIns, [{ signIn: true }]);
      await assertPhoneIdle(f);
      const local = f.page.getByRole("region", {
        name: "This device microphone",
      });
      const shared = f.page.getByRole("region", {
        name: "Robot microphone status",
      });
      await f.captured("off");
      f.record.capture = {
        ...f.record.capture,
        capture: "live",
        ready: true,
        updatedAt: Date.now(),
      };
      await shared.locator('[data-capture="live"]').waitFor();
      assert.equal(
        await local.locator('[data-capture="live"]').count(),
        0,
        "Another device's live microphone never appears as this phone's microphone.",
      );
      await f.captured("off");
      await f.page.screenshot({
        path: join(screenshots, "phone-voice-idle.png"),
        fullPage: true,
      });
      f.record.capture = {
        ...f.record.capture,
        capture: "off",
        ready: false,
        updatedAt: Date.now(),
      };
      await f.start.click();
      await f.connected();
      await f.captured("live");
      await f.page.waitForFunction(() =>
        window.voiceMock.wakeLocks.some((lock) => !lock.released),
      );
      assert.equal(f.record.creates.length, 1);
      assert.equal(await f.page.evaluate(() => window.voiceMock.mediaCalls), 1);
      assert.ok(f.record.creates[0].clientId);
      await f.page.evaluate(() => {
        window.voiceMock.inputLevel = 0.12;
        window.voiceMock.outputLevel = 0.08;
      });
      await f.phase("speaking");
      await f.page.screenshot({
        path: join(screenshots, "phone-voice-active.png"),
        fullPage: true,
      });
      assert.equal(
        await f.page.evaluate(
          () => document.documentElement.scrollWidth <= innerWidth,
        ),
        true,
        "The 390px phone layout has no horizontal overflow.",
      );
      await f.end.click();
      await f.cleaned();
      await f.captured("off");
      await f.page.waitForFunction(() =>
        window.voiceMock.wakeLocks.every((lock) => lock.released),
      );
      await f.start.waitFor();
      const wakeRequests = await f.page.evaluate(
        () => window.voiceMock.wakeRequests,
      );
      await f.page.waitForTimeout(600);
      assert.equal(
        await f.page.evaluate(() => window.voiceMock.wakeRequests),
        wakeRequests,
      );
      assert.equal(f.record.creates.length, 1);
      assert.equal(await f.page.evaluate(() => window.voiceMock.mediaCalls), 1);
      console.log(
        "PASS phone: Tailscale sign-in stays idle until Start; local/shared indicators, active wake lock and explicit End cleanup",
      );
    } finally {
      await f.close();
    }
  }

  for (const event of [
    "hidden",
    "pagehide",
    "freeze",
    "interrupted",
    "suspended",
    "input-mute",
  ]) {
    const f = await fixture({ ...phone, remoteOwner: true, delayStop: true });
    try {
      await f.start.click();
      await f.connected();
      await f.captured("live");
      await f.page.waitForFunction(() =>
        window.voiceMock.wakeLocks.some((lock) => !lock.released),
      );
      const immediately = await f.page.evaluate((kind) => {
        const mock = window.voiceMock;
        mock.deferSessionClose = true;
        if (kind === "hidden") {
          Object.defineProperty(document, "visibilityState", {
            configurable: true,
            value: "hidden",
          });
          document.dispatchEvent(new Event("visibilitychange"));
        } else if (kind === "pagehide")
          window.dispatchEvent(new Event("pagehide"));
        else if (kind === "freeze") document.dispatchEvent(new Event("freeze"));
        else if (kind === "input-mute") {
          const track = mock.streams
            .flatMap((stream) => stream.getAudioTracks())
            .find(
              (track) => track.side === "input" && track.readyState === "live",
            );
          track.muted = true;
          track.dispatchEvent(new Event("mute"));
        } else {
          const audio = mock.contexts.find(
            (context) => context.state === "running",
          );
          audio.state = kind;
          audio.dispatchEvent(new Event("statechange"));
        }
        return {
          liveInputs: mock.streams
            .flatMap((stream) => stream.getAudioTracks())
            .filter(
              (track) => track.side === "input" && track.readyState === "live",
            ).length,
          retainedPlayback: mock.players.filter(
            (player) => !player.paused || player.srcObject !== null,
          ).length,
          openPeers: mock.peersCreated - mock.peersClosed,
          openAudio: mock.contextsCreated - mock.contextsClosed,
        };
      }, event);
      assert.deepEqual(
        immediately,
        { liveInputs: 0, retainedPlayback: 0, openPeers: 0, openAudio: 0 },
        `${event} must release local microphone, playback and transport synchronously, without a server close response.`,
      );
      await f.cleaned();
      await f.page.waitForFunction(() =>
        window.voiceMock.wakeLocks.every((lock) => lock.released),
      );
      await waitForStops(f);
      await f.page.evaluate(() => {
        Object.defineProperty(document, "visibilityState", {
          configurable: true,
          value: "visible",
        });
        document.dispatchEvent(new Event("visibilitychange"));
        document.dispatchEvent(new Event("resume"));
        window.dispatchEvent(new Event("focus"));
      });
      await f.page.waitForTimeout(600);
      assert.equal(
        await f.page.evaluate(() => window.voiceMock.mediaCalls),
        1,
        "Restoring the phone page never reacquires its microphone automatically.",
      );
      assert.equal(f.record.creates.length, 1);
      assert.equal(
        await f.page.evaluate(() =>
          window.voiceMock.wakeLocks.some((lock) => !lock.released),
        ),
        false,
      );
      f.releaseStop();
      await f.start.waitFor();
      console.log(
        `PASS phone: ${event} immediately releases local audio before delayed server closure; no automatic resume`,
      );
    } finally {
      await f.close();
    }
  }
  {
    const f = await fixture({ ...phone, remoteOwner: true });
    try {
      await f.page.evaluate(() => {
        window.voiceMock.deferMicrophone = true;
      });
      await f.start.click();
      await f.page.waitForFunction(
        () => window.voiceMock.resolveMicrophone !== null,
      );
      await f.captured("requesting");
      await f.reported("requesting");
      await f.page.evaluate(() => {
        Object.defineProperty(document, "visibilityState", {
          configurable: true,
          value: "hidden",
        });
        document.dispatchEvent(new Event("visibilitychange"));
      });
      await f.page.waitForFunction(
        () => document.querySelector("main")?.dataset.voicePhase === "closing",
      );
      await f.captured("requesting");
      assert.equal(
        await f.page
          .getByRole("region", { name: "This device microphone" })
          .locator('[data-capture="off"]')
          .count(),
        0,
        "A hidden page cannot claim OFF while native permission is pending.",
      );
      assert.equal(
        f.record.captures.some((report) => report.state === "off"),
        false,
      );
      await f.page.waitForFunction(() =>
        window.voiceMock.wakeLocks.every((lock) => lock.released),
      );
      await f.page.evaluate(() => {
        Object.defineProperty(document, "visibilityState", {
          configurable: true,
          value: "visible",
        });
        document.dispatchEvent(new Event("visibilitychange"));
        window.voiceMock.resolveMicrophone();
      });
      await f.cleaned();
      await f.captured("off");
      await f.reported("off");
      await f.start.waitFor();
      const order = await f.page.evaluate(() => window.voiceMock.captureOrder);
      assert.ok(
        order.indexOf("track-stopped") >= 0 &&
          order.indexOf("track-stopped") < order.indexOf("capture-off"),
        "A late permission grant is stopped before microphone OFF is reported.",
      );
      assert.equal(
        await f.page.evaluate(() => window.voiceMock.stoppedInputTracks),
        1,
      );
      assert.equal(await f.page.evaluate(() => window.voiceMock.mediaCalls), 1);
      assert.equal(f.record.creates.length, 0);
      console.log(
        "PASS phone: pending permission stays honest after hiding; late grant is stopped before OFF and cannot start a session",
      );
    } finally {
      await f.close();
    }
  }
  {
    const f = await fixture({ ...phone, remoteOwner: true });
    try {
      await f.page.evaluate(() => {
        window.voiceMock.deferMicrophone = true;
      });
      await f.start.click();
      await f.page.waitForFunction(
        () => window.voiceMock.resolveMicrophone !== null,
      );
      await f.captured("requesting");
      await f.reported("requesting");
      await f.page
        .getByRole("button", { name: "Sign out", exact: true })
        .click();
      await f.page.getByRole("region", { name: "Owner sign-in" }).waitFor();
      await f.page.waitForFunction(
        () => document.querySelector("main")?.dataset.voicePhase === "closing",
      );
      await f.captured("requesting");
      await f.page
        .getByRole("status")
        .filter({
          hasText:
            "Microphone permission is still pending. Dismiss the browser permission prompt to finish stopping.",
        })
        .waitFor();
      assert.equal(
        f.record.authenticated,
        false,
        "The fixture server has revoked owner access.",
      );
      assert.equal(await f.start.count(), 0);
      assert.equal(
        await f.page
          .getByRole("region", { name: "This device microphone" })
          .locator('[data-capture="off"]')
          .count(),
        0,
        "Signing out cannot hide an unresolved permission request behind MIC OFF.",
      );
      assert.equal(
        f.record.captures.some((report) => report.state === "off"),
        false,
      );
      await f.page.screenshot({
        path: join(screenshots, "phone-voice-signed-out-permission.png"),
        fullPage: true,
      });
      await f.page.evaluate(() => window.voiceMock.resolveMicrophone());
      await f.page.waitForFunction(
        () => window.voiceMock.stoppedInputTracks === 1,
      );
      await f.cleaned();
      await f.captured("off");
      const order = await f.page.evaluate(() => window.voiceMock.captureOrder);
      assert.ok(
        order.indexOf("track-stopped") >= 0 &&
          order.indexOf("capture-off") > order.indexOf("track-stopped"),
        "Signed-out late permission grants stop their tracks before reporting OFF.",
      );
      assert.equal(f.record.creates.length, 0);
      assert.equal(
        f.record.deniedPaths.includes("/api/voice/session"),
        false,
        "A late permission grant never attempts to open a session after sign-out.",
      );
      assert.equal(
        await f.start.count(),
        0,
        "A fresh sign-in is required after the pending request settles.",
      );
      await f.page.evaluate(() => {
        window.voiceMock.deferMicrophone = false;
      });
      await f.page
        .getByRole("button", { name: "Sign in to robot", exact: true })
        .click();
      await f.start.waitFor();
      await f.page.waitForTimeout(300);
      assert.equal(
        await f.page.evaluate(() => window.voiceMock.mediaCalls),
        1,
        "Signing back in does not reacquire the microphone.",
      );
      assert.equal(f.record.creates.length, 0);
      await f.start.click();
      await f.connected();
      await f.captured("live");
      assert.equal(await f.page.evaluate(() => window.voiceMock.mediaCalls), 2);
      assert.equal(
        f.record.creates.length,
        1,
        "Only a new explicit Start opens the next session.",
      );
      await f.end.click();
      await f.cleaned();
      await f.captured("off");
      console.log(
        "PASS phone: sign-out preserves pending permission; late grant stops before OFF and requires fresh sign-in plus Start",
      );
    } finally {
      await f.close();
    }
  }
  console.log(`Phone screenshots: ${screenshots}`);
}

try {
  await startService();
  browser = await chromium.launch({
    headless: true,
    ...(process.env.CHROMIUM_PATH
      ? { executablePath: process.env.CHROMIUM_PATH }
      : {}),
  });
  if (process.env.VOICE_MEASURE_DIR)
    await measureFace(process.env.VOICE_MEASURE_DIR);
  else if (phoneMode) await testPhoneVoice();
  else await testVoice();
} finally {
  await browser?.close();
  await stopService();
}
