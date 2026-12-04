"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import type { RobotState } from "../shared/types";

interface VoiceStatus {
  configured: boolean;
  available: boolean;
  active: boolean;
  uncertain: boolean;
  dailyMinutes: number;
  usedSeconds: number;
  remainingSeconds: number;
  idleSeconds: number;
  sessionMinutes: number;
  timezone: string;
  message?: string;
}
type Phase = "idle" | "connecting" | "active" | "closing";
interface RunningVoice {
  cancelled: boolean;
  cleaned: boolean;
  ready: boolean;
  id?: string;
  peer?: RTCPeerConnection;
  channel?: RTCDataChannel;
  microphone?: MediaStream;
  audio?: AudioContext;
  playback?: HTMLAudioElement;
  gain?: GainNode;
  inputMeter?: AnalyserNode;
  outputMeter?: AnalyserNode;
  nodes: AudioNode[];
  sample?: ReturnType<typeof setInterval>;
  setupTimeout?: ReturnType<typeof setTimeout>;
  deadlineTimeout?: ReturnType<typeof setTimeout>;
  lastActivity: number;
  lastInput: number;
  lastOutput: number;
  nextHeartbeat: number;
  heartbeatPending: boolean;
  inputSinceHeartbeat: boolean;
  outputSinceHeartbeat: boolean;
  receivedBytes: number;
  receivedEnergy: number;
  closed: Promise<void>;
  markClosed: () => void;
  closing?: Promise<void>;
  idleSeconds: number;
}

const wait = (ms: number) =>
  new Promise<void>((resolve) => setTimeout(resolve, ms));
const audioLevel = (meter?: AnalyserNode) => {
  if (!meter) return 0;
  const samples = new Float32Array(meter.fftSize);
  meter.getFloatTimeDomainData(samples);
  return Math.sqrt(
    samples.reduce((sum, value) => sum + value * value, 0) / samples.length,
  );
};
async function request(path: string, body?: unknown) {
  const response = await fetch(`/api/voice/${path}`, {
    method: body === undefined ? "GET" : "POST",
    headers:
      body === undefined ? undefined : { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
    cache: "no-store",
    signal: AbortSignal.timeout(path === "session" ? 25000 : 7000),
  });
  const value = await response.json();
  if (!response.ok)
    throw new Error(
      typeof value.error === "string"
        ? value.error
        : "Voice is unavailable. Tap to try again.",
    );
  return value;
}
async function closeServer(id: string) {
  await request("stop", { id });
}

async function audioDiagnostics(run: RunningVoice) {
  // Observe transport counters only: no recordings, transcripts, device IDs, or
  // SDP. A slow/unsupported stats call must not hold up the spend-guard heartbeat.
  let timeout: ReturnType<typeof setTimeout> | undefined;
  try {
    const report = await Promise.race([
      run.peer?.getStats(),
      new Promise<undefined>((resolve) => {
        timeout = setTimeout(() => resolve(undefined), 500);
      }),
    ]);
    if (report) {
      let bytes = 0;
      let energy = 0;
      report.forEach((stat) => {
        if (
          stat.type !== "inbound-rtp" ||
          (stat.kind !== "audio" && stat.mediaType !== "audio")
        )
          return;
        if (Number.isFinite(stat.bytesReceived) && stat.bytesReceived >= 0)
          bytes += stat.bytesReceived;
        if (
          Number.isFinite(stat.totalAudioEnergy) &&
          stat.totalAudioEnergy >= 0
        )
          energy += stat.totalAudioEnergy;
      });
      if (Number.isFinite(bytes)) run.receivedBytes = bytes;
      if (Number.isFinite(energy)) run.receivedEnergy = energy;
    }
  } catch {
    // Audio and its safety timers do not depend on diagnostic support.
  } finally {
    clearTimeout(timeout);
  }
  return {
    audioState: run.audio?.state ?? "closed",
    connectionState: run.peer?.connectionState ?? "closed",
    receivedBytes: run.receivedBytes,
    receivedEnergy: run.receivedEnergy,
    outputTrack: Boolean(run.outputMeter),
  };
}

/** A tap owns one short-lived voice connection. Nothing captures audio at rest. */
export function useLiveVoice({
  enabled,
  muted,
  volume,
}: {
  enabled: boolean;
  muted: boolean;
  volume: number;
}) {
  const [status, setStatus] = useState<VoiceStatus | null>(null);
  const [phase, setPhase] = useState<Phase>("idle");
  const [state, setState] = useState<RobotState>("idle");
  const [message, setMessage] = useState<string | null>(null);
  const running = useRef<RunningVoice | null>(null);
  const mounted = useRef(true);
  const options = useRef({ enabled, muted, volume, status });
  options.current = { enabled, muted, volume, status };

  const release = useCallback((run: RunningVoice) => {
    if (run.cleaned) return;
    run.cleaned = true;
    run.cancelled = true;
    clearInterval(run.sample);
    clearTimeout(run.setupTimeout);
    clearTimeout(run.deadlineTimeout);
    run.microphone?.getTracks().forEach((track) => track.stop());
    run.playback?.pause();
    if (run.playback) run.playback.srcObject = null;
    run.nodes.forEach((node) => {
      try {
        node.disconnect();
      } catch {}
    });
    run.channel?.close();
    run.peer?.close();
    void run.audio?.close().catch(() => {});
    if (running.current === run) {
      running.current = null;
      if (mounted.current) {
        setPhase("idle");
        setState("idle");
      }
    }
  }, []);

  const finish = useCallback(
    (run: RunningVoice, reason: string | null = null) => {
      if (run.closing) return run.closing;
      run.cancelled = true;
      run.microphone?.getTracks().forEach((track) => track.stop());
      run.playback?.pause();
      if (run.gain) run.gain.gain.value = 0;
      clearInterval(run.sample);
      clearTimeout(run.setupTimeout);
      clearTimeout(run.deadlineTimeout);
      if (mounted.current && running.current === run) {
        setPhase("closing");
        setMessage(reason);
      }
      if (run.channel?.readyState === "open") {
        try {
          run.channel.send(JSON.stringify({ type: "session.close" }));
        } catch {}
      }
      run.closing = (async () => {
        if (run.id) {
          // The server has its own authenticated close path and watchdog. Keep the
          // data channel alive briefly for final usage, without recording or playing.
          await Promise.race([
            run.closed,
            closeServer(run.id).catch(() => wait(5000)),
            wait(5000),
          ]);
        }
        release(run);
      })();
      return run.closing;
    },
    [release],
  );

  const stop = useCallback(() => {
    const run = running.current;
    if (run) void finish(run, "Conversation ended. Tap to talk again.");
  }, [finish]);

  useEffect(() => {
    if (!enabled) {
      setStatus(null);
      return;
    }
    let alive = true;
    let pending = false;
    const refresh = async () => {
      if (pending) return;
      pending = true;
      try {
        const next: VoiceStatus = await request("status");
        if (alive) setStatus(next);
      } catch {
        if (alive && !running.current) setStatus(null);
      } finally {
        pending = false;
      }
    };
    void refresh();
    const timer = setInterval(() => void refresh(), 5000);
    return () => {
      alive = false;
      clearInterval(timer);
    };
  }, [enabled]);

  useEffect(() => {
    if ((!enabled || muted) && running.current)
      void finish(
        running.current,
        muted
          ? "Microphone muted. Conversation ended."
          : "Connection to the hub was lost. Conversation ended.",
      );
    if (running.current?.gain && !running.current.cancelled)
      running.current.gain.gain.value = Math.max(0, Math.min(1, volume));
  }, [enabled, muted, volume, finish]);

  useEffect(() => {
    mounted.current = true;
    const leave = () => {
      const run = running.current;
      if (!run) return;
      if (run.id) {
        // pagehide cannot wait for a fetch; the server also closes on a lost heartbeat.
        navigator.sendBeacon?.(
          "/api/voice/stop",
          new Blob([JSON.stringify({ id: run.id })], {
            type: "application/json",
          }),
        );
      }
      if (run.channel?.readyState === "open") {
        try {
          run.channel.send(JSON.stringify({ type: "session.close" }));
        } catch {}
      }
      release(run);
    };
    const visibility = () => {
      if (document.visibilityState === "hidden" && running.current)
        void finish(
          running.current,
          "Conversation ended while the face was hidden.",
        );
    };
    window.addEventListener("pagehide", leave);
    document.addEventListener("visibilitychange", visibility);
    return () => {
      mounted.current = false;
      window.removeEventListener("pagehide", leave);
      document.removeEventListener("visibilitychange", visibility);
      leave();
    };
  }, [finish, release]);

  const toggle = useCallback(async () => {
    if (running.current) {
      stop();
      return;
    }
    const current = options.current;
    if (!current.enabled) return;
    if (current.muted) {
      setMessage("Microphone muted. Unmute it in robot controls to talk.");
      return;
    }
    if (!current.status?.configured || !current.status.available) {
      setMessage(
        current.status?.message ||
          "Voice is unavailable. Check the daily limit in voice.env.",
      );
      return;
    }
    if (!window.isSecureContext || !navigator.mediaDevices?.getUserMedia) {
      setMessage(
        "Open the face on this PC’s localhost address to use its microphone.",
      );
      return;
    }
    let markClosed!: () => void;
    const run: RunningVoice = {
      cancelled: false,
      cleaned: false,
      ready: false,
      nodes: [],
      lastActivity: Date.now(),
      lastInput: 0,
      lastOutput: 0,
      nextHeartbeat: 0,
      heartbeatPending: false,
      inputSinceHeartbeat: false,
      outputSinceHeartbeat: false,
      receivedBytes: 0,
      receivedEnergy: 0,
      idleSeconds: current.status.idleSeconds,
      closed: new Promise<void>((resolve) => {
        markClosed = resolve;
      }),
      markClosed: () => markClosed(),
    };
    running.current = run;
    setPhase("connecting");
    setState("listening");
    setMessage(
      "Connecting to AI voice. Microphone audio goes to OpenAI. Tap to cancel.",
    );
    run.setupTimeout = setTimeout(
      () => void finish(run, "Voice connection timed out. Tap to retry."),
      30000,
    );
    try {
      // Resume inside the tap gesture so later WebRTC audio can play without an
      // autoplay bypass. Local microphone data is only connected to an analyser.
      const audio = new AudioContext();
      run.audio = audio;
      await audio.resume();
      if (run.cancelled) return;
      if (audio.state !== "running")
        throw new Error("Speaker playback is unavailable. Tap to retry.");
      const microphone = await navigator.mediaDevices.getUserMedia({
        audio: {
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true,
        },
      });
      if (run.cancelled) {
        microphone.getTracks().forEach((track) => track.stop());
        return;
      }
      run.microphone = microphone;
      const inputSource = audio.createMediaStreamSource(microphone);
      const inputMeter = audio.createAnalyser();
      inputMeter.fftSize = 512;
      inputSource.connect(inputMeter);
      run.nodes.push(inputSource, inputMeter);
      run.inputMeter = inputMeter;
      const peer = new RTCPeerConnection();
      run.peer = peer;
      microphone
        .getAudioTracks()
        .forEach((track) => peer.addTrack(track, microphone));
      microphone.getAudioTracks().forEach((track) =>
        track.addEventListener("ended", () => {
          if (!run.cancelled)
            void finish(run, "Microphone disconnected. Tap to retry.");
        }),
      );
      peer.addEventListener("track", (event) => {
        if (run.cancelled) return;
        if (run.outputMeter) return;
        const remote = new MediaStream([event.track]);
        const source = audio.createMediaStreamSource(remote);
        const gain = audio.createGain();
        gain.gain.value = Math.max(0, Math.min(1, options.current.volume));
        const meter = audio.createAnalyser();
        meter.fftSize = 512;
        source.connect(gain);
        gain.connect(meter);
        meter.connect(audio.destination);
        run.nodes.push(source, gain, meter);
        run.outputMeter = meter;
        run.gain = gain;
        // Edge/Chromium needs a playing media element to drive its remote WebRTC
        // audio renderer. Keep it muted: the graph above owns volume and playback.
        const playback = new Audio();
        playback.muted = true;
        playback.autoplay = true;
        playback.srcObject = remote;
        run.playback = playback;
        void playback.play().catch(() => {
          if (!run.cancelled)
            void finish(run, "Speaker playback is unavailable. Tap to retry.");
        });
      });
      peer.addEventListener("connectionstatechange", () => {
        if (
          !run.cancelled &&
          ["disconnected", "failed", "closed"].includes(peer.connectionState)
        )
          void finish(run, "Voice connection lost. Tap to reconnect.");
      });
      const channel = peer.createDataChannel("oai-events");
      run.channel = channel;
      channel.addEventListener("message", ({ data }) => {
        if (typeof data !== "string" || data.length > 65536) return;
        let event: { type?: string };
        try {
          event = JSON.parse(data);
        } catch {
          return;
        }
        if (event.type === "session.closed") {
          run.markClosed();
          if (!run.cancelled)
            void finish(run, "Conversation ended. Tap to talk again.");
          return;
        }
        if (run.cancelled) return;
        if (event.type === "session.started") {
          run.ready = true;
          run.lastActivity = Date.now();
          clearTimeout(run.setupTimeout);
          if (mounted.current) {
            setPhase("active");
            setMessage(null);
          }
        } else if (event.type === "session.paused") {
          void finish(run, "Conversation ended after a quiet pause.");
        } else if (event.type === "error") {
          void finish(run, "Voice service reported an error. Tap to retry.");
        }
      });
      channel.addEventListener("close", () => {
        if (!run.cancelled)
          void finish(run, "Voice connection closed. Tap to reconnect.");
      });
      channel.addEventListener("error", () => {
        if (!run.cancelled)
          void finish(run, "Voice connection failed. Tap to retry.");
      });
      const offer = await peer.createOffer();
      if (run.cancelled) return;
      await peer.setLocalDescription(offer);
      if (peer.iceGatheringState !== "complete") {
        await new Promise<void>((resolve, reject) => {
          const timeout = setTimeout(() => {
            peer.removeEventListener("icegatheringstatechange", changed);
            reject(new Error("Network setup timed out. Tap to retry."));
          }, 10000);
          const changed = () => {
            if (peer.iceGatheringState === "complete" || run.cancelled) {
              clearTimeout(timeout);
              peer.removeEventListener("icegatheringstatechange", changed);
              resolve();
            }
          };
          peer.addEventListener("icegatheringstatechange", changed);
          changed();
        });
      }
      if (run.cancelled) return;
      const sdp = peer.localDescription?.sdp;
      if (!sdp) throw new Error("Microphone connection could not be prepared.");
      // Do not abort this promise on a second tap: observe a late success and
      // explicitly stop its server session before forgetting the returned ID.
      const result = await request("session", {
        sdp,
        clientId: crypto.randomUUID(),
      });
      if (typeof result.id !== "string")
        throw new Error("Invalid voice session response.");
      run.id = result.id;
      if (run.cancelled) {
        void closeServer(result.id).catch(() => {});
        return;
      }
      if (
        typeof result.sdp !== "string" ||
        !Number.isFinite(result.deadline) ||
        result.deadline <= Date.now()
      )
        throw new Error(
          "Voice session expired before it connected. Tap to retry.",
        );
      run.idleSeconds = Number.isFinite(result.idleSeconds)
        ? Math.max(1, Math.min(60, result.idleSeconds))
        : 30;
      run.deadlineTimeout = setTimeout(
        () =>
          void finish(
            run,
            "Conversation time limit reached. Tap to start another.",
          ),
        Math.min(result.deadline - Date.now(), 300000),
      );
      await peer.setRemoteDescription({ type: "answer", sdp: result.sdp });
      if (run.cancelled) return;
      run.sample = setInterval(() => {
        if (run.cancelled || !run.id) return;
        const now = Date.now();
        if (audio.state !== "running") {
          void finish(run, "Audio playback stopped. Tap to retry.");
          return;
        }
        const inputActive = audioLevel(run.inputMeter) > 0.015;
        const outputActive = audioLevel(run.outputMeter) > 0.008;
        run.inputSinceHeartbeat ||= inputActive;
        run.outputSinceHeartbeat ||= outputActive;
        if (inputActive) run.lastInput = now;
        if (outputActive) run.lastOutput = now;
        if (inputActive || outputActive) run.lastActivity = now;
        if (run.ready && mounted.current) {
          setState(
            outputActive
              ? "speaking"
              : inputActive
                ? "listening"
                : run.lastInput > run.lastOutput && now - run.lastInput < 10000
                  ? "thinking"
                  : "listening",
          );
        }
        if (run.ready && now - run.lastActivity >= run.idleSeconds * 1000) {
          void finish(run, "Conversation ended after a quiet pause.");
          return;
        }
        if (!run.heartbeatPending && now >= run.nextHeartbeat) {
          run.heartbeatPending = true;
          run.nextHeartbeat = now + 2000;
          const activity = {
            id: run.id,
            inputActive: run.inputSinceHeartbeat,
            outputActive: run.outputSinceHeartbeat,
          };
          run.inputSinceHeartbeat = false;
          run.outputSinceHeartbeat = false;
          void audioDiagnostics(run)
            .then((diagnostics) => {
              if (run.cancelled) return;
              return request("heartbeat", { ...activity, diagnostics });
            })
            .then((next: VoiceStatus | undefined) => {
              if (!next) return;
              if (!run.cancelled && next.active === false)
                void finish(
                  run,
                  next.message || "Conversation ended. Tap to talk again.",
                );
            })
            .catch(() => {
              if (!run.cancelled)
                void finish(
                  run,
                  "Connection to the hub was lost. Conversation ended.",
                );
            })
            .finally(() => {
              run.heartbeatPending = false;
            });
        }
      }, 100);
    } catch (error) {
      if (!run.cancelled) {
        const permission =
          error instanceof DOMException && error.name === "NotAllowedError";
        void finish(
          run,
          permission
            ? "Microphone permission was not granted. Allow it in the browser, then tap again."
            : error instanceof Error
              ? error.message
              : "Voice could not start. Tap to retry.",
        );
      }
    }
  }, [finish, stop]);

  return {
    status,
    configured: status?.configured === true,
    phase,
    state,
    active: phase !== "idle",
    message,
    toggle,
    stop,
  };
}
