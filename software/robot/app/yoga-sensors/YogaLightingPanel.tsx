"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import type { YogaColour, YogaLightingStatus } from "../../lib/yoga-lighting";

const colours = ["blue", "amber", "green", "off"] as const;
async function request(
  action?: "start" | "stop" | "colour",
  colour?: YogaColour,
) {
  const response = await fetch("/api/yoga-lighting", {
    ...(action
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ action, ...(colour ? { colour } : {}) }),
          keepalive: action === "stop",
        }
      : {}),
    cache: "no-store",
    signal: AbortSignal.timeout(action === "start" ? 10000 : 4000),
  });
  const data = await response.json();
  if (!response.ok || data.error)
    throw new Error(data.error || "Light test unavailable.");
  return data as YogaLightingStatus;
}

export default function YogaLightingPanel({
  allowed,
  detectedDeviceCount,
}: {
  allowed: boolean;
  detectedDeviceCount?: number;
}) {
  const [status, setStatus] = useState<YogaLightingStatus | null>(null);
  const [phase, setPhase] = useState<
    "stopped" | "starting" | "running" | "stopping"
  >("stopped");
  const [notice, setNotice] = useState<string | null>(null);
  const [sending, setSending] = useState(false);
  const mounted = useRef(false);
  const active = useRef(false);
  const generation = useRef(0);
  const starting = useRef(false);
  const stopping = useRef(false);
  const commandPending = useRef(false);
  const deadline = useRef(0);
  const stop = useCallback(async (message?: string, update = true) => {
    generation.current++;
    const wasActive = active.current;
    active.current = false;
    if (!wasActive) return;
    if (update && mounted.current) {
      setPhase("stopping");
      setSending(false);
      if (message) setNotice(message);
    }
    stopping.current = true;
    try {
      const result = await request("stop");
      if (update && mounted.current) setStatus(result);
    } catch {
      if (update && mounted.current)
        setNotice(
          "Could not confirm release. The short lighting lease will expire.",
        );
    } finally {
      stopping.current = false;
      if (update && mounted.current && !starting.current) setPhase("stopped");
    }
  }, []);

  useEffect(() => {
    mounted.current = true;
    const hide = () => {
      if (document.visibilityState !== "visible")
        void stop("Light test stopped when this page was hidden.");
    };
    const leave = () => {
      void stop("Light test stopped when you left this page.");
    };
    document.addEventListener("visibilitychange", hide);
    window.addEventListener("pagehide", leave);
    return () => {
      mounted.current = false;
      document.removeEventListener("visibilitychange", hide);
      window.removeEventListener("pagehide", leave);
      void stop(undefined, false);
    };
  }, [stop]);
  useEffect(() => {
    if (!allowed) {
      if (active.current)
        void stop("Local pairing is required. Light test stopped.");
      return;
    }
    let cancelled = false;
    // Configuration only; this never starts a helper or opens a device.
    void request()
      .then((result) => {
        if (!cancelled && !active.current) setStatus(result);
      })
      .catch(() => {
        if (!cancelled) setNotice("Could not check the local lighting helper.");
      });
    return () => {
      cancelled = true;
    };
  }, [allowed, stop]);
  useEffect(() => {
    if (phase !== "running" || !allowed) return;
    const version = generation.current;
    let cancelled = false;
    let timer: ReturnType<typeof setTimeout>;
    async function poll() {
      if (cancelled || !active.current || version !== generation.current)
        return;
      if (
        document.visibilityState !== "visible" ||
        Date.now() >= deadline.current
      ) {
        void stop("Five-minute light test finished. Windows resumes control.");
        return;
      }
      try {
        const result = await request();
        if (cancelled || !active.current || version !== generation.current)
          return;
        setStatus(result);
        if (!result.running) {
          active.current = false;
          setPhase("stopped");
          return;
        }
        timer = setTimeout(poll, 1000);
      } catch {
        if (!cancelled && version === generation.current)
          void stop("The lighting helper stopped responding.");
      }
    }
    timer = setTimeout(poll, 500);
    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, [allowed, phase, stop]);

  async function start() {
    if (
      !allowed ||
      active.current ||
      starting.current ||
      stopping.current ||
      document.visibilityState !== "visible"
    )
      return;
    active.current = true;
    starting.current = true;
    const version = ++generation.current;
    deadline.current = Date.now() + 300000;
    setPhase("starting");
    setNotice(null);
    try {
      const result = await request("start");
      if (
        version !== generation.current ||
        !mounted.current ||
        !active.current ||
        document.visibilityState !== "visible"
      ) {
        await request("stop");
        return;
      }
      setStatus(result);
      if (!result.running) {
        active.current = false;
        setPhase("stopped");
        return;
      }
      if (result.expiresAt)
        deadline.current = Math.min(deadline.current, result.expiresAt);
      setPhase("running");
    } catch (error) {
      if (version === generation.current)
        await stop(
          error instanceof Error ? error.message : "Light test did not start.",
        );
      else await request("stop").catch(() => {});
    } finally {
      starting.current = false;
      if (mounted.current && !active.current && !stopping.current)
        setPhase("stopped");
    }
  }
  async function sendColour(colour: YogaColour) {
    if (
      !allowed ||
      !active.current ||
      status?.state !== "ready" ||
      commandPending.current ||
      document.visibilityState !== "visible"
    )
      return;
    commandPending.current = true;
    setSending(true);
    setNotice(null);
    const version = generation.current;
    try {
      const result = await request("colour", colour);
      if (mounted.current && active.current && version === generation.current) {
        setStatus(result);
        setNotice(
          `${colour[0].toUpperCase()}${colour.slice(1)} command acknowledged. Check the physical ring to confirm.`,
        );
      }
    } catch (error) {
      if (mounted.current && active.current && version === generation.current)
        setNotice(
          error instanceof Error
            ? error.message
            : "Colour command could not be confirmed.",
        );
    } finally {
      commandPending.current = false;
      if (mounted.current) setSending(false);
    }
  }
  const deviceCount = status?.deviceCount ?? detectedDeviceCount;
  const ready = allowed && phase === "running" && status?.state === "ready";
  const label =
    phase === "starting"
      ? "Starting…"
      : phase === "stopping"
        ? "Releasing…"
        : ready
          ? "Ready"
          : status?.state === "waiting"
            ? "Awaiting control"
            : deviceCount
              ? "Detected"
              : deviceCount === 0
                ? "Not detected"
                : "Not checked";
  return (
    <section className="yoga-card" aria-labelledby="yoga-light-title">
      <div className="yoga-card-heading">
        <span className="yoga-index">03</span>
        <h2 id="yoga-light-title">Bottom light</h2>
      </div>
      <p className="yoga-reading">{label}</p>
      <p className="yoga-detail">
        {deviceCount !== undefined
          ? `${deviceCount} Windows lighting devices found`
          : "Start a local test to check this ring"}
        {status?.lampCount ? ` · ${status.lampCount} LEDs` : ""}
      </p>
      <div className="yoga-session-buttons yoga-light-session">
        <button
          type="button"
          className="yoga-start"
          disabled={
            !allowed || phase !== "stopped" || status?.state === "not-installed"
          }
          onClick={() => void start()}
        >
          Start light test
        </button>
        <button
          type="button"
          className="yoga-stop"
          disabled={phase !== "running" && phase !== "starting"}
          onClick={() =>
            void stop("Light test stopped. Windows resumes control.")
          }
        >
          Release light
        </button>
      </div>
      <div className="yoga-colours" aria-describedby="yoga-light-note">
        {colours.map((colour) => (
          <button
            type="button"
            key={colour}
            disabled={!ready || sending}
            onClick={() => void sendColour(colour)}
          >
            <span className={`yoga-swatch yoga-swatch-${colour}`} />
            {colour[0].toUpperCase() + colour.slice(1)}
          </button>
        ))}
      </div>
      <p className="yoga-card-note" id="yoga-light-note">
        {status?.detail ||
          "Local pairing and the registered Windows helper are required. No light commands are sent until you choose a colour."}
      </p>
      <p className="yoga-card-note">
        This test does not start sensor observation. Maximum five minutes;
        closing or hiding the page releases control.
      </p>
      {notice && (
        <p className="yoga-notice" role="status">
          {notice}
        </p>
      )}
    </section>
  );
}
