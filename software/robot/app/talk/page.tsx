"use client";
import Face from "../../components/Face";
import MicrophoneStatus from "../../components/MicrophoneStatus";
import OwnerAccess from "../../components/OwnerAccess";
import { useCaptureStatus } from "../../components/useCaptureStatus";
import { useConversationWakeLock } from "../../components/useConversationWakeLock";
import { useLiveVoice } from "../../components/useLiveVoice";
import { useLocalAccess } from "../../components/useLocalAccess";
import { useRobot } from "../../components/useRobot";
import "./talk.css";

export default function TalkPage() {
  const access = useLocalAccess();
  const { robot, connected } = useRobot();
  const signedIn = access.ready && access.authenticated;
  const sharedCapture = useCaptureStatus(signedIn);
  const voice = useLiveVoice({
    robot,
    enabled: signedIn && connected && robot !== null,
    muted: robot?.devices.mic.muted ?? true,
    volume: robot?.settings.volume ?? 0.5,
  });
  useConversationWakeLock(
    voice.phase === "connecting" || voice.phase === "active",
  );
  const sharedState =
    voice.capture === "live" || sharedCapture?.capture === "live"
      ? "live"
      : !sharedCapture || sharedCapture.capture === "unknown"
        ? "unknown"
        : voice.capture === "requesting" ||
            sharedCapture.capture === "requesting"
          ? "requesting"
          : "off";
  const unavailable =
    !connected || !robot
      ? "Connecting to the robot…"
      : robot.devices.mic.muted
        ? "The robot microphone control is muted. Unmute it in Robot controls to start."
        : !voice.status
          ? "Checking voice availability…"
          : !voice.configured
            ? "Voice is not configured on the hub yet."
            : !voice.active && voice.status.active
              ? "The hub has an open or closing conversation. Wait for it to finish before starting here."
              : !voice.status.available
                ? voice.status.message || "Voice is unavailable right now."
                : null;
  const phaseLabel =
    voice.phase === "connecting"
      ? "Connecting"
      : voice.phase === "closing"
        ? "Ending conversation"
        : voice.phase === "active"
          ? voice.state === "speaking"
            ? "Speaking"
            : voice.state === "thinking"
              ? "Thinking"
              : "Listening"
          : "Ready when you are";
  return (
    <main className="talk-app" data-voice-phase={voice.phase}>
      <nav className="talk-nav" aria-label="Robot navigation">
        <a href="/">Robot controls</a>
        <a href="/memory">Memory</a>
        <a href="/talk" aria-current="page">
          Talk
        </a>
      </nav>
      <header className="talk-heading">
        <span className="eyebrow">YOUR ROBOT, RIGHT HERE</span>
        <h1>Talk through your phone</h1>
        <p>This page uses this device’s microphone and speaker.</p>
      </header>
      <OwnerAccess />
      <section className="talk-microphone" aria-label="This device microphone">
        <span>This page’s microphone</span>
        <MicrophoneStatus capture={voice.capture} />
      </section>
      {!signedIn && voice.capture === "requesting" && (
        <p className="talk-message" role="status">
          Microphone permission is still pending. Dismiss the browser permission
          prompt to finish stopping.
        </p>
      )}
      {signedIn && (
        <>
          <section className="talk-card" aria-label="Voice conversation">
            <div className="talk-face">
              <Face
                state={voice.active ? voice.state : "idle"}
                mood={robot?.devices.screen.mood ?? "companion"}
                voiceLevels={voice.levels}
                connecting={voice.phase === "connecting"}
              />
            </div>
            <h2 className="talk-phase" role="status">
              {phaseLabel}
            </h2>
            <p id="talk-consent" className="talk-consent">
              You’ll be talking to an AI voice. Starting sends this device’s
              microphone audio to OpenAI.
            </p>
            <div className="talk-actions">
              <button
                type="button"
                className="talk-start"
                aria-label="Start voice conversation"
                aria-describedby="talk-consent"
                disabled={voice.active || Boolean(unavailable)}
                onClick={() => void voice.toggle()}
              >
                Start talking
              </button>
              <button
                type="button"
                className="talk-end"
                aria-label="End voice conversation"
                disabled={!voice.active}
                onClick={voice.stop}
              >
                End
              </button>
            </div>
            {(voice.message || (!voice.active && unavailable)) && (
              <p className="talk-message" role="status">
                {voice.message || unavailable}
              </p>
            )}
            <p className="talk-policy">
              Keep this page open. Switching apps or locking your phone ends the
              conversation. Tap Start to talk again.
            </p>
          </section>
          <section className="talk-details" aria-label="Conversation limits">
            <p>
              Ends after {voice.status?.idleSeconds ?? 30} seconds of quiet,
              with a maximum of {voice.status?.sessionMinutes ?? 5} minutes per
              conversation.
            </p>
            {voice.status && (
              <p>
                {Math.floor(voice.status.remainingSeconds / 60)}m{" "}
                {Math.floor(voice.status.remainingSeconds % 60)}s left today
                across all voice pages.
              </p>
            )}
          </section>
          <section className="talk-shared" aria-label="Robot microphone status">
            <span>Across all robot voice pages</span>
            <MicrophoneStatus capture={sharedState} />
            {sharedState === "unknown" && (
              <p>
                A page’s microphone report is missing. Robot controls can help
                you check it.
              </p>
            )}
          </section>
        </>
      )}
    </main>
  );
}
