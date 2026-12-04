import type { CaptureState } from "../shared/voice-state";

const labels = {
  live: "MIC LIVE",
  off: "MIC OFF",
  requesting: "MIC PERMISSION",
  unknown: "MIC STATUS UNKNOWN",
};
export default function MicrophoneStatus({
  capture,
}: {
  capture: CaptureState;
}) {
  return (
    <div
      className={`microphone-status microphone-status-${capture}`}
      data-capture={capture}
      role="status"
      aria-live="polite"
    >
      <svg
        width="24"
        height="28"
        viewBox="0 0 24 28"
        aria-hidden="true"
        fill="none"
        stroke="currentColor"
        strokeWidth="2.5"
        strokeLinecap="round"
      >
        <rect x="8" y="2" width="8" height="14" rx="4" />
        <path d="M4 11v2a8 8 0 0 0 16 0v-2M12 21v5M7 26h10" />
        {capture === "off" && <path d="M2 2l20 24" />}
      </svg>
      <span>{labels[capture]}</span>
      {capture === "live" && (
        <span className="microphone-live-dot" aria-hidden="true" />
      )}
    </div>
  );
}
