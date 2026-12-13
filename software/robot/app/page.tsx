"use client";
import { useEffect, useRef, useState } from "react";
import Face from "../components/Face";
import OwnerAccess from "../components/OwnerAccess";
import { useRobot } from "../components/useRobot";
import { useCaptureStatus } from "../components/useCaptureStatus";
import MicrophoneStatus from "../components/MicrophoneStatus";
import type { Cartridge, Command, Mode } from "../shared/types";

const modeIcons: Record<Mode, string> = {
  companion: "✳",
  focus: "◷",
  music: "♫",
};
const stateCopy = {
  idle: "A little company, whenever you need it.",
  listening: "I’m listening. Take your time.",
  thinking: "Let me think about that.",
  speaking: "Something to share with you.",
  muted: "A quiet moment. Microphone is muted.",
};
const emptyCartridge = {
  name: "",
  tag: "",
  mode: "companion" as Mode,
  instructions: "",
  focusMinutes: 25,
};
const starters = [
  {
    name: "Table Talk",
    mode: "companion",
    instructions:
      "If asked, offer one playful dinner question. Let people take turns and leave space for answers.",
  },
  {
    name: "Studio",
    mode: "focus",
    instructions:
      "Help protect a quiet work block. Keep interruptions and suggestions minimal. Only the screen controls the timer.",
  },
  {
    name: "Side B",
    mode: "music",
    instructions:
      "Offer a music conversation if asked. The Play loop button on the face plays Window Seat locally. Do not claim to control playback.",
  },
] as const;
type Draft = typeof emptyCartridge & {
  id?: string;
  originalTag?: string;
  observedTag?: string;
  physical: boolean;
};

export default function Home() {
  const { robot, connected, error, request, clearError } = useRobot();
  const captureStatus = useCaptureStatus(connected);
  const voiceLevels = useRef({ inputLevel: 0, outputLevel: 0 });
  voiceLevels.current = {
    inputLevel: captureStatus?.inputLevel ?? 0,
    outputLevel: captureStatus?.outputLevel ?? 0,
  };
  const [tab, setTab] = useState("home");
  const [utterance, setUtterance] = useState("");
  const [editor, setEditor] = useState<Draft | null>(null);
  const [saving, setSaving] = useState(false);
  const [now, setNow] = useState(Date.now());
  const [pan, setPan] = useState(0);
  const [tilt, setTilt] = useState(0);
  const [name, setName] = useState("");
  const [notice, setNotice] = useState("");
  const [captureClosedConfirmed, setCaptureClosedConfirmed] = useState(false);
  const [resettingCapture, setResettingCapture] = useState(false);
  const [captureRecoveryNotice, setCaptureRecoveryNotice] = useState("");
  useEffect(() => {
    if (captureStatus?.capture !== "unknown") setCaptureClosedConfirmed(false);
  }, [captureStatus?.capture]);
  useEffect(() => {
    const timer = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(timer);
  }, []);
  useEffect(() => {
    if (robot) {
      setPan(robot.devices.servos.pan);
      setTilt(robot.devices.servos.tilt);
    }
  }, [robot?.devices.servos.pan, robot?.devices.servos.tilt]);
  useEffect(() => {
    if (robot) setName(robot.settings.name);
  }, [robot?.settings.name]);
  const command = (body: Command) =>
    request(
      "/api/command",
      body.type === "focus" || body.type === "music"
        ? { ...body, cartridgeContext: robot?.cartridgeContext }
        : body,
    );
  const active = robot?.cartridges.find((c) => c.id === robot.activeCartridge);
  const reader = robot?.devices.nfc;
  const physical = !!reader?.status && reader.status !== "simulated";
  const status = connected ? reader?.status : "offline";
  const unassigned =
    status === "online" &&
    reader?.linkable !== false &&
    reader?.tag &&
    !robot?.cartridges.some((card) => card.tag === reader.tag)
      ? reader.tag
      : null;
  const slot =
    physical && status !== "online"
      ? status === "connecting"
        ? "Connecting to reader…"
        : "Reader offline"
      : physical && reader?.tag && reader.linkable === false
        ? "Checking cartridge…"
        : unassigned
          ? "New tag detected"
          : active
            ? `${active.name} inserted`
            : "No cartridge inserted";
  const editorWarning =
    editor &&
    robot &&
    (editor.physical !== physical ||
      (editor.id &&
        robot.cartridges.find((c) => c.id === editor.id)?.tag !==
          editor.originalTag))
      ? "The saved link changed. Close the editor and try again."
      : editor?.observedTag && unassigned !== editor.observedTag
        ? "Put the original unlinked cartridge back to save, or close the editor."
        : null;
  const remaining = robot?.focusEndsAt
    ? Math.max(0, Math.ceil((robot.focusEndsAt - now) / 1000))
    : 0;
  const interact = connected && !!robot;
  const liveVoiceState =
    captureStatus?.capture === "live"
      ? !captureStatus.ready
        ? "connecting"
        : captureStatus.outputLevel > 0.04
          ? "speaking"
          : "listening"
      : null;
  async function saveCartridge(e: React.FormEvent) {
    e.preventDefault();
    if (!editor || saving || editorWarning || !interact) return;
    const { originalTag, physical: fromReader, ...payload } = editor;
    const data =
      fromReader && payload.id ? { ...payload, originalTag } : payload;
    setSaving(true);
    if (await request("/api/cartridges", data)) {
      setEditor(null);
      setNotice(
        fromReader
          ? payload.observedTag
            ? "Cartridge linked."
            : "Cartridge saved."
          : "Cartridge saved. Ready to insert.",
      );
    }
    setSaving(false);
  }
  const editCartridge = (c?: Cartridge, link = false) => {
    if (editor || !interact || (link && !unassigned)) return;
    setNotice("");
    setEditor({
      ...(c ?? emptyCartridge),
      physical,
      originalTag: c?.tag,
      ...(link && unassigned
        ? { tag: unassigned, observedTag: unassigned }
        : {}),
    });
    setTab("cartridges");
  };
  async function resetStaleCapture() {
    if (!captureClosedConfirmed || resettingCapture) return;
    setResettingCapture(true);
    try {
      if (await request("/api/voice/capture/reset", { confirmed: true })) {
        setCaptureClosedConfirmed(false);
        setCaptureRecoveryNotice(
          "Stale reports cleared using your confirmation. This does not stop microphones.",
        );
      }
    } finally {
      setResettingCapture(false);
    }
  }

  return (
    <div className="app-shell">
      <header className="app-header">
        <a href="/" className="wordmark" aria-label="Wooden Robot home">
          <span className="brand-icon">▰</span> wooden<span>robot</span>
        </a>
        <div className="connection">
          <span className={`dot ${connected ? "online" : ""}`} />
          {connected ? "Core connected" : "Reconnecting…"}
        </div>
      </header>
      <div className="workspace">
        <aside className="sidebar">
          <span className="eyebrow">YOUR LITTLE COMPANION</span>
          <nav aria-label="Main navigation">
            <a className="memory-link" href="/memory">
              ▤ Memory
            </a>
            <a className="memory-link" href="/talk">
              ◌ Talk through your phone
            </a>
            {[
              ["home", "⌂", "Overview"],
              ["cartridges", "▱", "Cartridges"],
              ["devices", "◎", "Head & camera"],
              ["settings", "⚙", "Settings"],
            ].map(([id, icon, label]) => (
              <button
                key={id}
                aria-current={tab === id ? "page" : undefined}
                onClick={() => setTab(id)}
              >
                <span>{icon}</span>
                {label}
              </button>
            ))}
          </nav>
          <div className="sidebar-note">
            <span className="sim-label">
              {physical ? "NFC READER" : "SIMULATOR"}
            </span>
            <p>
              {physical ? (
                slot
              ) : (
                <>
                  All the personality.
                  <br />
                  No hardware required.
                </>
              )}
            </p>
            <small>Local core · {robot?.provider || "connecting"}</small>
          </div>
        </aside>
        <main>
          <OwnerAccess />
          <div className="page-heading">
            <div>
              <span className="eyebrow">A PLACE FOR YOUR ROBOT</span>
              <h1>
                {tab === "home"
                  ? "Hello, little friend."
                  : tab === "cartridges"
                    ? "A new kind of cartridge."
                    : tab === "devices"
                      ? "A view from here."
                      : "Make it yours."}
              </h1>
            </div>
            <span className="sim-label">
              {physical ? `NFC · ${status?.toUpperCase()}` : "SIMULATOR"}
            </span>
          </div>
          {!connected && (
            <div className="banner" role="status">
              Connecting to the robot core. Controls will return when it’s back.
            </div>
          )}
          {(error || robot?.error) && (
            <div className="banner error" role="alert">
              {error || robot?.error}
              {error && (
                <button aria-label="Dismiss error" onClick={clearError}>
                  ×
                </button>
              )}
            </div>
          )}
          {notice && (
            <div className="banner" role="status">
              {notice}
              <button
                aria-label="Dismiss notification"
                onClick={() => setNotice("")}
              >
                ×
              </button>
            </div>
          )}
          {!robot ? (
            <div className="loading-card">
              <span className="brand-icon">▰</span>
              <h2>Waking up the workshop…</h2>
              <p>Waiting for the local robot core.</p>
            </div>
          ) : (
            <>
              {tab === "home" && (
                <>
                  <section className="hero-grid">
                    <div className="robot-stage">
                      <div className="stage-top">
                        <span className="eyebrow">{robot.settings.name}</span>
                        <span
                          className={`state-chip ${liveVoiceState ?? robot.state}`}
                        >
                          <span className="dot online" />
                          {liveVoiceState
                            ? `voice: ${liveVoiceState}`
                            : `simulated ${robot.state}`}
                        </span>
                      </div>
                      <div className="head-stage">
                        <div
                          className="head-glow"
                          style={{
                            background: robot.devices.leds.color,
                            opacity: robot.devices.leds.brightness * 2,
                          }}
                        />
                        <div className="wooden-head">
                          <Face
                            state={
                              liveVoiceState
                                ? liveVoiceState === "connecting"
                                  ? "idle"
                                  : liveVoiceState
                                : robot.state
                            }
                            voiceLevels={
                              captureStatus?.capture === "live"
                                ? voiceLevels
                                : undefined
                            }
                            connecting={
                              captureStatus?.capture === "live" &&
                              !captureStatus.ready
                            }
                            mood={active?.mode ?? "companion"}
                            pan={robot.devices.servos.pan}
                            tilt={robot.devices.servos.tilt}
                          />
                        </div>
                        <div className="neck" />
                        <div className="head-base" />
                      </div>
                      <div className="stage-bottom">
                        <span role="status">{slot}</span>
                        <a href="/face" target="_blank" rel="noreferrer">
                          Open face ↗
                        </a>
                      </div>
                    </div>
                    <div className="conversation card">
                      {captureStatus?.enabled !== false && (
                        <div className="voice-monitor" data-voice-monitor>
                          <MicrophoneStatus
                            capture={captureStatus?.capture ?? "unknown"}
                          />
                          <p>
                            {captureStatus?.capture === "live"
                              ? captureStatus.ready
                                ? "The robot microphone stays live while it listens or speaks. Mute below to end voice."
                                : "Microphone is live while voice connects. Mute below to stop."
                              : captureStatus?.capture === "off"
                                ? "Robot voice capture is off. Tap the physical face to talk."
                                : captureStatus?.capture === "requesting"
                                  ? "A robot face is waiting for microphone permission."
                                  : "Capture status is unknown. Check the robot face; missing updates do not mean its microphone is off."}
                          </p>
                          {captureStatus?.capture === "unknown" && (
                            <div className="capture-recovery">
                              <p>
                                Close every robot voice page first, including
                                other browser windows and devices. Resetting
                                clears lost reports; it cannot stop or verify an
                                unknown microphone.
                              </p>
                              <label>
                                <input
                                  type="checkbox"
                                  checked={captureClosedConfirmed}
                                  onChange={(event) =>
                                    setCaptureClosedConfirmed(
                                      event.target.checked,
                                    )
                                  }
                                />
                                All robot voice pages are closed
                              </label>
                              <button
                                type="button"
                                disabled={
                                  !connected ||
                                  !captureClosedConfirmed ||
                                  resettingCapture
                                }
                                onClick={() => void resetStaleCapture()}
                              >
                                {resettingCapture
                                  ? "Resetting…"
                                  : "Reset stale reports"}
                              </button>
                            </div>
                          )}
                          {(captureRecoveryNotice ||
                            (captureStatus?.capture === "off" &&
                              captureStatus.ownerClearedAt)) && (
                            <p role="status">
                              {captureRecoveryNotice ||
                                "Lost reports were cleared using the owner's confirmation. This does not verify microphone hardware."}
                            </p>
                          )}
                        </div>
                      )}
                      <div className="section-label">
                        <span className="eyebrow">SIMULATED CONVERSATION</span>
                        <span className="sim-dot">Typed simulation</span>
                      </div>
                      <h2>
                        {robot.state === "muted"
                          ? "Peace & quiet."
                          : robot.state === "idle"
                            ? "Ready when you are."
                            : robot.state === "listening"
                              ? "You have my attention."
                              : robot.state === "thinking"
                                ? "Connecting the dots."
                                : "Here’s a thought."}
                      </h2>
                      <p className="muted-text">{stateCopy[robot.state]}</p>
                      <div className="conversation-history" aria-live="polite">
                        {robot.transcript && (
                          <p className="you-said">
                            <span>YOU</span>
                            {robot.transcript}
                          </p>
                        )}
                        {robot.reply && (
                          <p className="robot-said">
                            <span>{robot.settings.name.toUpperCase()}</span>
                            {robot.reply}
                          </p>
                        )}
                        {!robot.transcript && (
                          <p className="conversation-placeholder">
                            Try “hello” to watch the face listen, think, and
                            respond.
                          </p>
                        )}
                      </div>
                      <form
                        className="utterance-form"
                        onSubmit={async (e) => {
                          e.preventDefault();
                          if (
                            await command({
                              type: "utterance",
                              text: utterance.trim(),
                            })
                          )
                            setUtterance("");
                        }}
                      >
                        <label className="sr-only" htmlFor="utterance">
                          Simulated voice message
                        </label>
                        <input
                          id="utterance"
                          placeholder="Say something, by typing…"
                          value={utterance}
                          maxLength={2000}
                          onChange={(e) => setUtterance(e.target.value)}
                          disabled={!interact || robot.state === "muted"}
                        />
                        <button
                          className="send-button"
                          aria-label="Send simulated voice"
                          disabled={
                            !interact ||
                            !utterance.trim() ||
                            robot.state === "muted"
                          }
                        >
                          ↑
                        </button>
                      </form>
                      <button
                        className={`mute-button ${robot.state === "muted" ? "is-muted" : ""}`}
                        onClick={() =>
                          command({
                            type: "mute",
                            muted: robot.state !== "muted",
                          })
                        }
                        disabled={!interact}
                      >
                        {robot.state === "muted"
                          ? "◉ Unmute microphone"
                          : "◌ Mute microphone"}
                      </button>
                      <small className="helper">
                        Typed input and timed speech below are simulated. Live
                        microphone status is shown separately above.
                      </small>
                    </div>
                  </section>
                  <section className="cartridge-section">
                    <div className="section-heading">
                      <div>
                        <span className="eyebrow">
                          SMALL OBJECTS, NEW POSSIBILITIES
                        </span>
                        <h2>
                          {physical
                            ? "One Scout, different activities."
                            : "Pick a little personality."}
                        </h2>
                      </div>
                      <button
                        className="text-button"
                        onClick={() => setTab("cartridges")}
                      >
                        {unassigned
                          ? "Set up this tag ↗"
                          : "Manage cartridges ↗"}
                      </button>
                    </div>
                    <div className="cartridge-grid">
                      {robot.cartridges.slice(0, 3).map((c) => (
                        <CartridgeCard
                          key={c.id}
                          c={c}
                          active={
                            robot.activeCartridge === c.id &&
                            (!physical || status === "online")
                          }
                          physical={physical}
                          disabled={!interact || (physical && !!editor)}
                          onSelect={() =>
                            physical
                              ? editCartridge(c)
                              : command({ type: "insert", id: c.id })
                          }
                        />
                      ))}
                    </div>
                  </section>
                  {active?.mode === "focus" && (
                    <section className="mode-strip">
                      <div>
                        <span className="eyebrow">FOCUS SESSION</span>
                        <h2>
                          {robot.focusEndsAt
                            ? `${Math.floor(remaining / 60)}:${String(remaining % 60).padStart(2, "0")}`
                            : `${active.focusMinutes} quiet minutes`}
                        </h2>
                      </div>
                      <button
                        className="primary"
                        disabled={!interact}
                        onClick={() =>
                          command({
                            type: "focus",
                            running: !robot.focusEndsAt,
                          })
                        }
                      >
                        {robot.focusEndsAt ? "End session" : "Start focus"}
                      </button>
                    </section>
                  )}
                  {active?.mode === "music" && (
                    <section className="mode-strip">
                      <div>
                        <span className="eyebrow">MUSIC DEMO</span>
                        <h2>
                          {robot.musicPlaying
                            ? "A little imaginary soundtrack."
                            : "Set the mood."}
                        </h2>
                        <p>
                          This control simulates playback. Tap Play loop on the
                          face to hear Window Seat.
                        </p>
                      </div>
                      <button
                        className="primary"
                        disabled={!interact}
                        onClick={() =>
                          command({
                            type: "music",
                            playing: !robot.musicPlaying,
                          })
                        }
                      >
                        {robot.musicPlaying ? "Pause demo" : "Play demo"}
                      </button>
                    </section>
                  )}
                  <section className="activity card">
                    <div className="section-heading">
                      <h3>A little timeline</h3>
                      <span className="eyebrow">LIVE</span>
                    </div>
                    {robot.events.slice(0, 5).map((event) => (
                      <div className="event" key={event.id}>
                        <span className="event-dot" />
                        <p>{event.message}</p>
                        <time>
                          {new Date(event.time).toLocaleTimeString([], {
                            hour: "2-digit",
                            minute: "2-digit",
                          })}
                        </time>
                      </div>
                    ))}
                    {!robot.events.length && (
                      <p className="muted-text">
                        Your robot’s day starts here.
                      </p>
                    )}
                  </section>
                </>
              )}
              {tab === "cartridges" && (
                <>
                  {physical ? (
                    <div className="banner" role="status">
                      <strong>{slot}</strong>
                      {" · "}
                      {status !== "online"
                        ? "Waiting for the reader."
                        : unassigned
                          ? "Keep it in the slot. Create a cartridge or link it to one below."
                          : active
                            ? "Lift it out to return to companion mode."
                            : "Insert a cartridge to use it or set it up."}
                    </div>
                  ) : (
                    <p className="intro">
                      Slide in a different way of being. Here, a click stands in
                      for the NFC reader.
                    </p>
                  )}
                  <div className="section-heading">
                    <h2>
                      Your collection{" "}
                      <span className="count">{robot.cartridges.length}</span>
                    </h2>
                    {(!physical || unassigned) && (
                      <button
                        className="primary"
                        disabled={!interact || !!editor}
                        onClick={() => editCartridge(undefined, physical)}
                      >
                        + New cartridge
                      </button>
                    )}
                  </div>
                  <div className="cartridge-grid">
                    {robot.cartridges.map((c) => (
                      <div key={c.id}>
                        <CartridgeCard
                          c={c}
                          active={
                            robot.activeCartridge === c.id &&
                            (!physical || status === "online")
                          }
                          physical={physical}
                          disabled={!interact || (physical && !!editor)}
                          onSelect={() =>
                            physical
                              ? editCartridge(c)
                              : command({ type: "insert", id: c.id })
                          }
                        />
                        <div className="card-actions">
                          <button
                            className="text-button"
                            disabled={!interact || !!editor}
                            onClick={() => editCartridge(c, !!unassigned)}
                          >
                            {unassigned ? "Link this tag" : "Edit"}
                          </button>
                          <button
                            className="text-button"
                            disabled={!interact || !!editor}
                            onClick={async () => {
                              if (window.confirm(`Delete “${c.name}”?`))
                                await request(
                                  `/api/cartridges/${c.id}`,
                                  undefined,
                                  "DELETE",
                                );
                            }}
                          >
                            Delete
                          </button>
                        </div>
                      </div>
                    ))}
                  </div>
                  {active && !physical && (
                    <button
                      className="secondary eject"
                      disabled={!interact}
                      onClick={() => command({ type: "eject" })}
                    >
                      Eject {active.name}
                    </button>
                  )}
                  {editor && (
                    <section className="card editor">
                      <div className="section-heading">
                        <h2>
                          {editor.observedTag
                            ? editor.id
                              ? "Replace the link?"
                              : "Name this cartridge"
                            : editor.id
                              ? "Edit cartridge"
                              : "A new beginning."}
                        </h2>
                        <button
                          className="icon-button"
                          aria-label="Close cartridge editor"
                          disabled={saving}
                          onClick={() => setEditor(null)}
                        >
                          ×
                        </button>
                      </div>
                      <form onSubmit={saveCartridge}>
                        {!editor.id && !editor.name && !editor.instructions && (
                          <div
                            className="cartridge-starters"
                            role="group"
                            aria-label="Optional starters"
                          >
                            {starters.map((preset) => (
                              <button
                                type="button"
                                key={preset.mode}
                                disabled={saving || !!editorWarning}
                                onClick={() =>
                                  setEditor({ ...editor, ...preset })
                                }
                              >
                                {preset.name}
                              </button>
                            ))}
                          </div>
                        )}
                        {editor.observedTag && editor.id && (
                          <p className="helper">
                            Saving links this tag to “{editor.name}”. The
                            previous tag will stop working.
                          </p>
                        )}
                        <div className="form-grid">
                          <label>
                            Name
                            <input
                              autoFocus
                              required
                              maxLength={60}
                              value={editor.name}
                              onChange={(e) =>
                                setEditor({ ...editor, name: e.target.value })
                              }
                              placeholder="Sunday mornings"
                            />
                          </label>
                          <label>
                            NFC tag ID
                            <input
                              required
                              maxLength={100}
                              readOnly={physical || editor.physical}
                              value={editor.tag}
                              onChange={(e) =>
                                setEditor({ ...editor, tag: e.target.value })
                              }
                              placeholder="sunday-01"
                            />
                          </label>
                          <label>
                            What it does
                            <select
                              value={editor.mode}
                              onChange={(e) =>
                                setEditor({
                                  ...editor,
                                  mode: e.target.value as Mode,
                                })
                              }
                            >
                              <option value="companion">Companion</option>
                              <option value="focus">Focus timer</option>
                              <option value="music">Music loop</option>
                            </select>
                          </label>
                          <label>
                            Focus duration (minutes)
                            <input
                              type="number"
                              min={1}
                              max={180}
                              value={editor.focusMinutes}
                              onChange={(e) =>
                                setEditor({
                                  ...editor,
                                  focusMinutes: Number(e.target.value),
                                })
                              }
                            />
                          </label>
                        </div>
                        <label>
                          Activity instructions
                          <textarea
                            rows={3}
                            maxLength={2000}
                            value={editor.instructions}
                            onChange={(e) =>
                              setEditor({
                                ...editor,
                                instructions: e.target.value,
                              })
                            }
                            placeholder="Warm, curious, and fond of small details."
                          />
                        </label>
                        <p className="helper">
                          Saved on your robot. The next voice session uses these
                          instructions.
                        </p>
                        {editorWarning && (
                          <div className="banner error" role="alert">
                            {editorWarning}
                          </div>
                        )}
                        {error && (
                          <p className="helper" role="alert">
                            {error}
                          </p>
                        )}
                        <button
                          className="primary"
                          disabled={!interact || saving || !!editorWarning}
                        >
                          {saving
                            ? "Saving…"
                            : editor.observedTag && editor.id
                              ? "Replace link"
                              : "Save cartridge"}
                        </button>
                      </form>
                    </section>
                  )}
                </>
              )}
              {tab === "devices" && (
                <>
                  <p className="intro">
                    Explore the head without plugging anything in. Every control
                    below talks to a fake driver.
                  </p>
                  <div className="device-grid">
                    <section className="card camera-card">
                      <div className="section-heading">
                        <h2>A window to the world</h2>
                        <span className="sim-label">SYNTHETIC</span>
                      </div>
                      <div className="camera-view">
                        {robot.devices.camera.enabled ? (
                          <img
                            src={`/api/camera.svg?t=${Math.floor(now / 1000)}`}
                            alt="Generated simulator camera view; not a real camera"
                          />
                        ) : (
                          <div>
                            <span>◎</span>
                            <p>Camera is off</p>
                            <small>No images are being captured.</small>
                          </div>
                        )}
                      </div>
                      <button
                        className="secondary"
                        disabled={!interact}
                        onClick={() =>
                          command({
                            type: "camera",
                            enabled: !robot.devices.camera.enabled,
                          })
                        }
                      >
                        {robot.devices.camera.enabled
                          ? "Turn camera off"
                          : "Turn camera on"}
                      </button>
                      <label className="recognition-label">
                        Simulate a familiar person
                        <select
                          disabled={!interact || !robot.devices.camera.enabled}
                          value={robot.devices.camera.identity ?? ""}
                          onChange={(e) =>
                            command({
                              type: "recognize",
                              identity: e.target.value || null,
                            })
                          }
                        >
                          <option value="">No one recognized</option>
                          <option value="Jason">Jason (synthetic)</option>
                          <option value="Alex">Alex (synthetic)</option>
                        </select>
                      </label>
                      <p className="helper">
                        Recognition is a simulated event. No faces, photos, or
                        biometric data are enrolled.
                      </p>
                    </section>
                    <section className="card head-controls">
                      <h2>A small look around</h2>
                      <p className="muted-text">
                        Position feedback from the simulated servo bus.
                      </p>
                      <div className="mini-face">
                        <Face
                          state={robot.state}
                          mood={active?.mode ?? "companion"}
                          pan={pan}
                          tilt={tilt}
                        />
                      </div>
                      <label>
                        Pan <output>{pan}°</output>
                        <input
                          aria-label="Head pan"
                          type="range"
                          min={-90}
                          max={90}
                          value={pan}
                          disabled={!interact}
                          onChange={(e) => setPan(Number(e.target.value))}
                        />
                      </label>
                      <label>
                        Tilt <output>{tilt}°</output>
                        <input
                          aria-label="Head tilt"
                          type="range"
                          min={-20}
                          max={20}
                          value={tilt}
                          disabled={!interact}
                          onChange={(e) => setTilt(Number(e.target.value))}
                        />
                      </label>
                      <button
                        className="primary"
                        disabled={!interact}
                        onClick={() => command({ type: "move", pan, tilt })}
                      >
                        Move head
                      </button>
                      <button
                        className="text-button"
                        disabled={!interact}
                        onClick={() =>
                          command({ type: "move", pan: 0, tilt: 0 })
                        }
                      >
                        Look forward
                      </button>
                      <p className="helper">
                        Pan is limited to ±90°. Tilt ±20° is for simulation
                        only; physical calibration is still needed.
                      </p>
                    </section>
                  </div>
                  <section className="card home-demo">
                    <div>
                      <span className="eyebrow">HOME ASSISTANT · DEMO</span>
                      <h2>Imagine coming home.</h2>
                      <p className="muted-text">
                        Try a simulated home action. Your real home is not
                        connected.
                      </p>
                    </div>
                    <button
                      className="secondary"
                      disabled={!interact}
                      onClick={() =>
                        command({
                          type: "home",
                          action: "Turn on the living room lights",
                        })
                      }
                    >
                      Try lights on
                    </button>
                  </section>
                  <section className="card">
                    <div className="section-heading">
                      <h3>Device bench</h3>
                      <span className="sim-label">
                        {physical ? "SIMULATED EXCEPT NFC" : "ALL SIMULATED"}
                      </span>
                    </div>
                    <div className="device-status-grid">
                      {[
                        ["HDMI screen", robot.devices.screen.connected],
                        ["USB touch", robot.devices.hub.connected],
                        ["USB hub", robot.devices.hub.connected],
                        ["Microphone", robot.devices.mic.connected],
                        ["Servo bus", robot.devices.servos.connected],
                        ["NFC reader", !physical || status === "online"],
                        ["RGBW LEDs", true],
                        ["Speaker", robot.devices.hub.connected],
                      ].map(([label, ok]) => (
                        <div className="device-status" key={String(label)}>
                          <span className={`dot ${ok ? "online" : ""}`} />
                          {label}
                          <small>
                            {physical && label === "NFC reader"
                              ? status
                              : ok
                                ? "connected"
                                : "offline"}
                          </small>
                        </div>
                      ))}
                    </div>
                    {!physical && (
                      <button
                        className="text-button"
                        disabled={!interact}
                        onClick={() =>
                          command({
                            type: "hub",
                            connected: !robot.devices.hub.connected,
                          })
                        }
                      >
                        {robot.devices.hub.connected
                          ? "Simulate USB hub disconnect"
                          : "Reconnect USB hub"}
                      </button>
                    )}
                  </section>
                </>
              )}
              {tab === "settings" && (
                <div className="settings-grid">
                  <section className="card settings-card">
                    <h2>The familiar details.</h2>
                    <form
                      onSubmit={async (e) => {
                        e.preventDefault();
                        if (await request("/api/settings", { name }, "PATCH"))
                          setNotice("Name saved.");
                      }}
                    >
                      <label>
                        Robot name
                        <input
                          value={name}
                          maxLength={60}
                          required
                          onChange={(e) => setName(e.target.value)}
                        />
                      </label>
                      <button className="secondary" disabled={!interact}>
                        Save name
                      </button>
                    </form>
                    <label>
                      LED brightness{" "}
                      <output>
                        {Math.round(robot.settings.ledBrightness * 100)}%
                      </output>
                      <input
                        aria-label="LED brightness"
                        type="range"
                        min={0}
                        max={20}
                        value={Math.round(robot.settings.ledBrightness * 100)}
                        disabled={!interact}
                        onChange={(e) =>
                          request(
                            "/api/settings",
                            { ledBrightness: Number(e.target.value) / 100 },
                            "PATCH",
                          )
                        }
                      />
                    </label>
                    <p className="helper">
                      Capped at 20% of full brightness for the planned power
                      budget.
                    </p>
                    <label>
                      Screen rotation
                      <select
                        aria-label="Screen rotation"
                        value={robot.settings.screenRotation}
                        disabled={!interact}
                        onChange={(e) =>
                          request(
                            "/api/settings",
                            { screenRotation: Number(e.target.value) },
                            "PATCH",
                          )
                        }
                      >
                        <option value={0}>
                          0° — upright (current assembly)
                        </option>
                        <option value={180}>180° — inverted mounting</option>
                      </select>
                    </label>
                    <p className="helper">
                      Applies to the physical /face display. Leave at 0° for the
                      current frame; the phone preview stays upright.
                    </p>
                    <label>
                      Speaker volume{" "}
                      <output>
                        {Math.round(robot.settings.volume * 100)}%
                      </output>
                      <input
                        aria-label="Speaker volume"
                        type="range"
                        min={0}
                        max={100}
                        value={Math.round(robot.settings.volume * 100)}
                        disabled={!interact}
                        onChange={(e) =>
                          request(
                            "/api/settings",
                            { volume: Number(e.target.value) / 100 },
                            "PATCH",
                          )
                        }
                      />
                    </label>
                  </section>
                  <section className="card settings-note">
                    <span className="eyebrow">BUILT TO GROW</span>
                    <h2>
                      Small beginnings.
                      <br />
                      Room for more.
                    </h2>
                    <p>Settings and cartridges are saved on the robot.</p>
                    <dl>
                      <dt>AI direction</dt>
                      <dd>OpenAI · adapter planned</dd>
                      <dt>Camera purpose</dt>
                      <dd>Familiar-face recognition · synthetic demo</dd>
                      <dt>Smart home</dt>
                      <dd>Home Assistant · integration planned</dd>
                    </dl>
                    <p className="helper">
                      Keys belong in server environment variables, never in this
                      app or the public repository.
                    </p>
                    <div className="install-note">
                      <strong>Keep it close.</strong>
                      <p>
                        On iPhone, open in Safari, tap Share, then Add to Home
                        Screen.
                      </p>
                    </div>
                  </section>
                </div>
              )}
            </>
          )}
          <footer>
            Made of wood. Full of possibility.
            <span>{physical ? "NFC reader" : "Simulator"} · v0.1</span>
          </footer>
        </main>
      </div>
    </div>
  );
}

function CartridgeCard({
  c,
  active,
  disabled,
  physical,
  onSelect,
}: {
  c: Cartridge;
  active: boolean;
  disabled: boolean;
  physical: boolean;
  onSelect: () => void;
}) {
  return (
    <button
      className={`cartridge-card ${c.mode} ${active ? "inserted" : ""}`}
      onClick={onSelect}
      disabled={disabled}
      aria-label={`${physical ? "Edit" : "Insert"} ${c.name} cartridge`}
      aria-pressed={physical ? undefined : active}
    >
      <div className="cartridge-top">
        <span className="cartridge-icon">{modeIcons[c.mode]}</span>
        <span className="cartridge-state">
          {active ? "INSERTED" : physical ? "EDIT ↗" : "INSERT ↗"}
        </span>
      </div>
      <h3>{c.name}</h3>
      <p>
        {c.mode === "companion"
          ? "Tap Question on the face for a conversation starter."
          : c.mode === "focus"
            ? `${c.focusMinutes} minutes to find your flow.`
            : "Play an original loop on the face."}
      </p>
      <span className="cartridge-notch" />
    </button>
  );
}
