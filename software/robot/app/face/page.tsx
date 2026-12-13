"use client";
import { useEffect, useRef, useState } from "react";
import Face from "../../components/Face";
import { useRobot } from "../../components/useRobot";
import { useLiveVoice } from "../../components/useLiveVoice";
import { useLocalAccess } from "../../components/useLocalAccess";
import { useCaptureStatus } from "../../components/useCaptureStatus";
import MicrophoneStatus from "../../components/MicrophoneStatus";
import CartridgeControls from "./CartridgeControls";
import "./voice.css";
export default function FacePage() {
  const { robot, connected, request } = useRobot();
  const stopLoop = useRef<(() => void) | null>(null);
  const access = useLocalAccess();
  const sharedCapture = useCaptureStatus(access.ready && access.authenticated);
  const voice = useLiveVoice({
    robot,
    enabled:
      access.ready && access.authenticated && connected && robot !== null,
    muted: robot?.devices.mic.muted ?? true,
    volume: robot?.settings.volume ?? 0.5,
  });
  const [showHint, setShowHint] = useState(true);
  useEffect(() => {
    if (!voice.configured) return;
    const timer = setTimeout(() => setShowHint(false), 12000);
    return () => clearTimeout(timer);
  }, [voice.configured]);
  useEffect(() => {
    let stopped = false;
    let pending = false;
    let lock: WakeLockSentinel | null = null;
    async function keepScreenAwake() {
      if (
        document.visibilityState !== "visible" ||
        !navigator.wakeLock ||
        pending ||
        lock
      )
        return;
      pending = true;
      try {
        const acquired = await navigator.wakeLock.request("screen");
        if (stopped || document.visibilityState !== "visible") {
          await acquired.release();
          return;
        }
        lock = acquired;
        acquired.addEventListener("release", () => {
          if (lock === acquired) lock = null;
        });
      } catch {
        /* The desktop may deny wake lock; face rendering still works. */
      } finally {
        pending = false;
      }
    }
    void keepScreenAwake();
    document.addEventListener("visibilitychange", keepScreenAwake);
    return () => {
      stopped = true;
      document.removeEventListener("visibilitychange", keepScreenAwake);
      void lock?.release();
    };
  }, []);
  const card = robot?.cartridges.find((c) => c.id === robot.activeCartridge);
  const canUseCard =
    access.ready &&
    access.authenticated &&
    connected &&
    robot?.cartridgeContext &&
    card &&
    robot.devices.hub.connected &&
    (!robot.devices.nfc.status ||
      robot.devices.nfc.status === "online" ||
      robot.devices.nfc.status === "simulated") &&
    !voice.active &&
    !voice.status?.active &&
    !voice.status?.uncertain &&
    voice.capture === "off" &&
    sharedCapture?.capture === "off" &&
    !robot.devices.mic.capturing &&
    !robot.devices.speaker.playing &&
    !robot.musicPlaying &&
    (robot.state === "idle" || robot.state === "muted") &&
    (card.mode !== "music" ||
      (robot.state === "idle" &&
        !robot.devices.mic.muted &&
        robot.settings.volume > 0));
  const face = (
    <Face
      state={voice.active ? voice.state : (robot?.state ?? "idle")}
      mood={robot?.devices.screen.mood ?? "companion"}
      fullBleed
      rotation={robot?.devices.screen.rotation === 180 ? 180 : 0}
      voiceLevels={voice.levels}
      connecting={voice.phase === "connecting"}
    />
  );
  const notice =
    access.ready && access.required && !access.authenticated
      ? access.error ||
        "Open the face with the local hub launcher to enable voice."
      : (voice.status?.uncertain ? voice.status.message : null) ||
        voice.message ||
        (voice.configured && showHint && !voice.active
          ? "Tap to talk to AI. Your microphone audio goes to OpenAI. Tap again to end."
          : null);
  return (
    <main className="fullscreen-face" data-voice-phase={voice.phase}>
      <div className="face-microphone">
        <MicrophoneStatus
          capture={
            voice.capture === "live" || sharedCapture?.capture === "live"
              ? "live"
              : !sharedCapture || sharedCapture.capture === "unknown"
                ? "unknown"
                : voice.capture === "requesting" ||
                    sharedCapture.capture === "requesting"
                  ? "requesting"
                  : "off"
          }
        />
      </div>
      {voice.configured ? (
        <button
          className="face-voice-target"
          type="button"
          aria-label={
            voice.active ? "End voice conversation" : "Start voice conversation"
          }
          aria-describedby="face-voice-description"
          aria-pressed={voice.active}
          onClick={() => {
            stopLoop.current?.();
            setShowHint(false);
            void voice.toggle();
          }}
        >
          {face}
        </button>
      ) : (
        face
      )}
      {voice.configured && (
        <span id="face-voice-description" className="face-voice-description">
          Talk to an AI voice. Starting sends microphone audio to OpenAI. Tap
          again to end. Conversations end after a quiet pause.
        </span>
      )}
      <div className="face-footer">
        {canUseCard && robot && card && (
          <CartridgeControls
            key={`${robot.cartridgeContext}:${robot.settings.volume}:${robot.settings.screenRotation}`}
            card={card}
            volume={robot.settings.volume}
            stopLoop={stopLoop}
            endsAt={robot.focusEndsAt}
            setFocus={(running) =>
              request("/api/command", {
                type: "focus",
                running,
                cartridgeContext: robot.cartridgeContext,
              })
            }
          />
        )}
        {notice && (
          <p className="face-voice-message" role="status">
            {notice}
          </p>
        )}
      </div>
    </main>
  );
}
