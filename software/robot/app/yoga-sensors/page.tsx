"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { useLocalAccess } from "../../components/useLocalAccess";
import "./yoga-sensors.css";

type Observation = {
  running: boolean;
  expiresAt?: number;
  capabilities?: {
    presence: {
      available: boolean;
      access?: string;
      distanceSupported?: boolean;
      detail?: string;
    };
    accelerometer: {
      available: boolean;
      minimumReportIntervalMs?: number;
      currentReportIntervalMs?: number;
      shakenSubscribed?: boolean;
      detail?: string;
    };
    lighting: { available: boolean; deviceCount: number; detail?: string };
  };
  reading?: {
    presence: string;
    distanceMm: number | null;
    presenceAgeMs?: number | null;
    presenceStale?: boolean;
    acceleration: { x: number; y: number; z: number } | null;
    shakeCount: number | null;
  };
  error?: string;
};

async function stopOnServer() {
  const response = await fetch("/api/yoga-sensors", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ action: "stop" }),
    cache: "no-store",
    keepalive: true,
    signal: AbortSignal.timeout(5000),
  });
  if (!response.ok) throw new Error("Could not confirm the stop.");
}

function number(value: number | null | undefined, suffix: string, places = 0) {
  return typeof value === "number" && Number.isFinite(value)
    ? `${value.toFixed(places)}${suffix}`
    : "Not reported";
}

function presenceName(value?: string) {
  switch (value?.toLowerCase()) {
    case "present":
      return "Present";
    case "notpresent":
    case "not present":
      return "Not present";
    default:
      return "Unknown";
  }
}

function reportAge(value?: number | null) {
  if (typeof value !== "number" || !Number.isFinite(value))
    return "Age unknown";
  if (value < 1000) return "Just reported";
  if (value < 60000) return `Reported ${Math.floor(value / 1000)}s ago`;
  if (value < 3600000) return `Reported ${Math.floor(value / 60000)}m ago`;
  return `Reported ${Math.floor(value / 3600000)}h ago`;
}

export default function YogaSensorsPage() {
  const access = useLocalAccess();
  const [local, setLocal] = useState(false);
  const [phase, setPhase] = useState<
    "stopped" | "starting" | "running" | "stopping"
  >("stopped");
  const [observation, setObservation] = useState<Observation | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const mounted = useRef(false);
  const active = useRef(false);
  const generation = useRef(0);
  const starting = useRef(false);
  const stopping = useRef(false);
  const deadline = useRef(0);
  const allowed =
    local && access.ready && access.required && access.authenticated;

  const stop = useCallback(async (message?: string, update = true) => {
    generation.current++;
    const shouldStop = active.current;
    active.current = false;
    if (!shouldStop) return;
    if (update && mounted.current) {
      setObservation((previous) =>
        previous
          ? {
              running: false,
              capabilities: previous.capabilities,
            }
          : null,
      );
      if (message) setNotice(message);
      if (shouldStop) setPhase("stopping");
    }
    stopping.current = true;
    try {
      await stopOnServer();
    } catch {
      if (update && mounted.current)
        setNotice(
          message ||
            "Readings cleared. The server stop could not be confirmed; its short observation lease will expire.",
        );
    } finally {
      stopping.current = false;
      if (update && mounted.current && !starting.current) setPhase("stopped");
    }
  }, []);

  useEffect(() => {
    mounted.current = true;
    setLocal(
      location.protocol === "http:" &&
        ["127.0.0.1", "localhost", "[::1]"].includes(location.hostname),
    );
    const hide = () => {
      if (document.visibilityState !== "visible")
        void stop(
          "Observation stopped when this page was hidden. Tap Start to begin again.",
        );
    };
    const leave = () =>
      void stop("Observation stopped when you left this page.");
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
    if (!allowed && active.current)
      void stop("Local pairing is required. Observation stopped.");
  }, [allowed, stop]);

  useEffect(() => {
    if (phase !== "running" || !allowed) return;
    const version = generation.current;
    let disposed = false;
    let timer: ReturnType<typeof setTimeout>;
    let controller: AbortController | undefined;
    async function poll() {
      if (disposed || !active.current || version !== generation.current) return;
      if (
        document.visibilityState !== "visible" ||
        Date.now() >= deadline.current
      ) {
        void stop(
          "Observation finished. Tap Start for another five-minute test.",
        );
        return;
      }
      controller = new AbortController();
      const timeout = setTimeout(() => controller?.abort(), 4000);
      try {
        const response = await fetch("/api/yoga-sensors", {
          cache: "no-store",
          signal: controller.signal,
        });
        const data: Observation = await response.json();
        if (disposed || version !== generation.current || !active.current)
          return;
        if (!response.ok || data.error || typeof data.running !== "boolean")
          throw new Error(
            data.error || "The local sensor test is unavailable.",
          );
        if (!data.running) {
          void stop("Observation finished. Tap Start to begin again.");
          return;
        }
        setObservation(data);
        timer = setTimeout(poll, 1000);
      } catch (error) {
        if (!disposed && version === generation.current)
          void stop(
            error instanceof Error && error.name !== "AbortError"
              ? error.message
              : "The local sensor test stopped responding.",
          );
      } finally {
        clearTimeout(timeout);
      }
    }
    timer = setTimeout(poll, 1000);
    return () => {
      disposed = true;
      clearTimeout(timer);
      controller?.abort();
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
    deadline.current = Date.now() + 5 * 60 * 1000;
    setPhase("starting");
    setObservation(null);
    setNotice(null);
    try {
      const response = await fetch("/api/yoga-sensors", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action: "start" }),
        cache: "no-store",
        signal: AbortSignal.timeout(10000),
      });
      const data: Observation = await response.json();
      if (
        version !== generation.current ||
        !mounted.current ||
        !active.current ||
        document.visibilityState !== "visible"
      ) {
        await stopOnServer();
        return;
      }
      if (!response.ok || data.error || typeof data.running !== "boolean")
        throw new Error(data.error || "The local sensor test is unavailable.");
      if (!data.running) {
        setObservation({ running: false, capabilities: data.capabilities });
        await stop(
          "No observation is running. The local sensor worker must be enabled before testing.",
        );
        return;
      }
      if (data.expiresAt && Number.isFinite(data.expiresAt))
        deadline.current = Math.min(deadline.current, data.expiresAt);
      setObservation(data);
      setPhase("running");
    } catch (error) {
      if (version === generation.current)
        await stop(
          error instanceof Error && error.name !== "TimeoutError"
            ? error.message
            : "The local sensor test did not start in time.",
        );
      else await stopOnServer().catch(() => {});
    } finally {
      starting.current = false;
      if (mounted.current && !active.current && !stopping.current)
        setPhase("stopped");
    }
  }

  const capabilities = observation?.capabilities;
  const reading = phase === "running" ? observation?.reading : undefined;
  const remaining = Math.max(
    0,
    Math.ceil((deadline.current - Date.now()) / 1000),
  );
  const counter = capabilities?.accelerometer.shakenSubscribed;
  const gate = !access.ready
    ? "Checking local pairing…"
    : !local
      ? "Open this page on the Yoga at its local address. Phone access is not available for these sensors."
      : !access.required
        ? "Use the paired local sensor launcher. Diagnostics stay locked when pairing is disabled."
        : !access.authenticated
          ? "Reopen the Yoga demo using its local launcher to pair this browser."
          : null;

  return (
    <main className="yoga-lab">
      <header className="yoga-header">
        <div>
          <p className="yoga-kicker">WOODEN ROBOT / HARDWARE LAB</p>
          <h1>Meet the Yoga’s senses.</h1>
        </div>
        <span className="yoga-local-badge">THIS PC ONLY</span>
      </header>
      <p className="yoga-intro">
        A short look at what Windows makes available. Readings stay here. No
        microphone or voice session.
      </p>

      <section className="yoga-session" aria-label="Observation controls">
        <div className="yoga-session-state" role="status" aria-live="polite">
          <span
            className={`yoga-status-dot ${phase === "running" ? "is-running" : ""}`}
          />
          <div>
            <strong>
              {phase === "running"
                ? "Observing"
                : phase === "starting"
                  ? "Starting…"
                  : phase === "stopping"
                    ? "Stopping…"
                    : "Stopped"}
            </strong>
            <p>
              {phase === "running"
                ? `Up to ${Math.floor(remaining / 60)}:${String(remaining % 60).padStart(2, "0")} remaining`
                : "Only starts when you ask. Stops after five minutes."}
            </p>
          </div>
        </div>
        <div className="yoga-session-buttons">
          <button
            type="button"
            className="yoga-start"
            disabled={!allowed || phase !== "stopped"}
            onClick={() => void start()}
          >
            Start 5-minute observation
          </button>
          <button
            type="button"
            className="yoga-stop"
            disabled={phase !== "running" && phase !== "starting"}
            onClick={() => void stop("Observation stopped. Readings cleared.")}
          >
            Stop
          </button>
        </div>
      </section>
      {(gate || notice) && (
        <p className="yoga-notice" role="status">
          {gate || notice}
        </p>
      )}

      <div className="yoga-grid">
        <section className="yoga-card" aria-labelledby="yoga-presence-title">
          <div className="yoga-card-heading">
            <span className="yoga-index">01</span>
            <h2 id="yoga-presence-title">Presence</h2>
          </div>
          <p className="yoga-reading">
            {phase !== "running"
              ? "Not observing"
              : capabilities?.presence.available === false
                ? "Unavailable"
                : presenceName(reading?.presence)}
          </p>
          <p
            className={`yoga-detail ${reading?.presenceStale ? "yoga-old-report" : ""}`}
          >
            {reading
              ? `${reading.presenceStale ? "Older Windows report · " : ""}${reportAge(reading.presenceAgeMs)}`
              : "Windows human presence sensor"}
          </p>
          <dl className="yoga-facts">
            <div>
              <dt>Distance</dt>
              <dd>{number(reading?.distanceMm, " mm")}</dd>
            </div>
            <div>
              <dt>Access</dt>
              <dd>{capabilities?.presence.access || "Not checked"}</dd>
            </div>
          </dl>
          <p className="yoga-card-note">
            {capabilities?.presence.detail ||
              "Unknown means Windows has not supplied a usable presence report. It does not mean the room is empty."}
          </p>
        </section>

        <section className="yoga-card" aria-labelledby="yoga-motion-title">
          <div className="yoga-card-heading">
            <span className="yoga-index">02</span>
            <h2 id="yoga-motion-title">Motion & taps</h2>
          </div>
          <dl className="yoga-facts yoga-tap-facts">
            <div>
              <dt>Yoga case taps</dt>
              <dd>Unavailable</dd>
            </div>
            <div>
              <dt>Windows shake events</dt>
              <dd className="yoga-counter">
                {phase !== "running"
                  ? "Not observing"
                  : !capabilities
                    ? "Starting…"
                    : counter && reading
                      ? number(reading.shakeCount, "")
                      : "Unavailable"}
              </dd>
            </div>
          </dl>
          <p className="yoga-detail">
            Windows Shaken is a shake event, not Lenovo’s case-tap gesture.
          </p>
          <div className="yoga-axes" aria-label="Acceleration in g">
            {(["x", "y", "z"] as const).map((axis) => (
              <div key={axis}>
                <span>{axis.toUpperCase()}</span>
                <strong>
                  {number(reading?.acceleration?.[axis], " g", 3)}
                </strong>
              </div>
            ))}
          </div>
          <p className="yoga-card-note">
            {capabilities?.accelerometer.detail ||
              "Raw motion and shake events appear only if Windows exposes them."}
            {capabilities?.accelerometer.currentReportIntervalMs
              ? ` Report interval: ${capabilities.accelerometer.currentReportIntervalMs} ms.`
              : ""}
          </p>
        </section>

        <section className="yoga-card" aria-labelledby="yoga-light-title">
          <div className="yoga-card-heading">
            <span className="yoga-index">03</span>
            <h2 id="yoga-light-title">Bottom light</h2>
          </div>
          <p className="yoga-reading">
            {capabilities?.lighting.available
              ? "Control unavailable"
              : "Not exposed"}
          </p>
          <p className="yoga-detail">
            {capabilities
              ? `${capabilities.lighting.deviceCount} Windows lighting devices found`
              : "No Windows lighting device found in the initial check"}
          </p>
          <div className="yoga-colours" aria-describedby="yoga-light-note">
            {["Blue", "Amber", "Green", "Off"].map((colour) => (
              <button type="button" key={colour} disabled>
                <span
                  className={`yoga-swatch yoga-swatch-${colour.toLowerCase()}`}
                />
                {colour}
              </button>
            ))}
          </div>
          <p className="yoga-card-note" id="yoga-light-note">
            {capabilities?.lighting.detail ||
              "Colour controls are disabled. No ring is exposed through Windows Dynamic Lighting in the current configuration."}
          </p>
        </section>
      </div>

      <section
        className="yoga-physical-test"
        aria-labelledby="yoga-touch-title"
      >
        <div>
          <p className="yoga-kicker">A QUICK PHYSICAL CHECK</p>
          <h2 id="yoga-touch-title">Does a screen tap affect the ring?</h2>
        </div>
        <p>
          Keep the Yoga case still. Tap a blank area of the 7-inch screen and
          watch the bottom light. Compare with one gentle tap on the Yoga case.
          Screen touches do not count as hardware taps here. Record what you
          see; leave Lenovo’s settings unchanged.
        </p>
      </section>
      <footer className="yoga-footer">
        Hiding or leaving this page stops observation and clears its readings.
        It never resumes by itself.
      </footer>
    </main>
  );
}
