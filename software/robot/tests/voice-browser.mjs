import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { chromium } from "playwright";

// All media, WebRTC, and API traffic is fake. The managed server renders the
// production page only; no core is started and no provider key file is loaded.
const base = process.env.TEST_BASE_URL || "http://127.0.0.1:3110";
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
      "3110",
    ],
    {
      env: { ...process.env, ROBOT_LOCAL_TOKEN: "", ROBOT_ACCESS_SECRET: "" },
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
    playbackDenied: false,
    playCalls: 0,
    pauseCalls: 0,
    statsRejected: false,
    statsCalls: 0,
    mediaCalls: 0,
    stoppedInputTracks: 0,
    contextsCreated: 0,
    contextsClosed: 0,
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
        return new Stream([new Track("input")]);
      },
    },
  });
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
      if (event.type === "session.close") {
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
    viewport: { width: 1024, height: 600 },
  });
  const record = {
    creates: [],
    stops: [],
    heartbeats: [],
    errors: [],
    external: [],
  };
  let releaseCreate;
  const gate = options.delayCreate
    ? new Promise((resolve) => (releaseCreate = resolve))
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
  };
  await context.addInitScript(installMediaFakes);
  await context.route("**/*", async (route) => {
    const request = route.request();
    const url = new URL(request.url());
    if (url.origin !== new URL(base).origin) {
      record.external.push(request.url());
      await route.abort();
      return;
    }
    if (!url.pathname.startsWith("/api/")) return route.continue();
    let value;
    let code = 200;
    switch (url.pathname) {
      case "/api/local-access":
        value = { required: false, authenticated: true };
        break;
      case "/api/voice/status":
        value = status;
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
  await page.goto(`${base}/face`);
  const start = page.getByRole("button", {
    name: "Start voice conversation",
    exact: true,
  });
  const end = page.getByRole("button", {
    name: "End voice conversation",
    exact: true,
  });
  await start.waitFor();
  return {
    page,
    record,
    start,
    end,
    releaseCreate,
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
      await context.close();
      assert.deepEqual(record.external, [], "No external network requests");
      assert.deepEqual(record.errors, [], "No browser or unmocked API errors");
    },
  };
}

try {
  await startService();
  browser = await chromium.launch({
    headless: true,
    ...(process.env.CHROMIUM_PATH
      ? { executablePath: process.env.CHROMIUM_PATH }
      : {}),
  });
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
      await f.phase("thinking");
      await f.page.evaluate(() => {
        window.voiceMock.outputLevel = 0.2;
      });
      await f.phase("speaking");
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
      await f.end.click();
      await f.cleaned();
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
        "PASS idle capture prevention, measured listening/thinking/speaking, heartbeat, tap cleanup, black full-bleed face",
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
      await f.end.click();
      await f.page.waitForFunction(
        () => window.voiceMock.stoppedInputTracks === 1,
      );
      f.releaseCreate();
      await f.cleaned();
      for (let i = 0; i < 100 && !f.record.stops.length; i++)
        await f.page.waitForTimeout(20);
      assert.ok(
        f.record.stops.some((stop) => stop.id === "mock-session-1"),
        "Cancelled setup closes the late server session",
      );
      assert.equal(f.record.creates.length, 1);
      console.log(
        "PASS cancellation during creation closes late session without reconnecting",
      );
    } finally {
      await f.close();
    }
  }
} finally {
  await browser?.close();
  await stopService();
}
