"use client";
import { useEffect, useLayoutEffect, useState, type RefObject } from "react";
import { TABLE_QUESTIONS, playLoop } from "../../shared/cartridge-activities";
import type { Cartridge } from "../../shared/types";

type StopRef = RefObject<(() => void) | null>;

function Music({ volume, stop }: { volume: number; stop: StopRef }) {
  const [playing, setPlaying] = useState(false);
  const [failed, setFailed] = useState(false);
  useLayoutEffect(() => {
    const silence = () => stop.current?.();
    const visibility = () => {
      if (document.hidden) silence();
    };
    document.addEventListener("visibilitychange", visibility);
    window.addEventListener("pagehide", silence);
    return () => {
      document.removeEventListener("visibilitychange", visibility);
      window.removeEventListener("pagehide", silence);
      silence();
    };
  }, [stop]);

  function toggle() {
    if (stop.current) return stop.current();
    if (document.visibilityState !== "visible") return;
    setFailed(false);
    try {
      const loop = playLoop(volume);
      const end = () => {
        stop.current = null;
        loop.stop();
        setPlaying(false);
      };
      stop.current = end;
      setPlaying(true);
      void loop.ready.catch(() => {
        if (stop.current !== end) return;
        end();
        setFailed(true);
      });
    } catch {
      setFailed(true);
    }
  }
  return (
    <button type="button" onClick={toggle}>
      {playing ? "Stop loop" : failed ? "Retry loop" : "Play loop"}
    </button>
  );
}

type Props = {
  card: Cartridge;
  volume: number;
  stopLoop: StopRef;
  endsAt: number | null;
  setFocus: (running: boolean) => Promise<boolean>;
};

function Focus({
  endsAt,
  setFocus,
  card,
}: Pick<Props, "endsAt" | "setFocus" | "card">) {
  const [now, setNow] = useState(Date.now);
  const [pending, setPending] = useState(false);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    if (endsAt === null) return;
    setNow(Date.now());
    const tick = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(tick);
  }, [endsAt]);
  const seconds = Math.max(0, Math.ceil(((endsAt ?? now) - now) / 1000));
  return (
    <>
      <span role="timer">
        {endsAt === null
          ? `${card.focusMinutes} min`
          : `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, "0")}`}
      </span>
      <button
        type="button"
        disabled={pending}
        onClick={async () => {
          setPending(true);
          setFailed(!(await setFocus(endsAt === null)));
          setPending(false);
        }}
      >
        {endsAt === null ? "Start focus" : "End focus"}
      </button>
      {failed && <span role="status">Try again</span>}
    </>
  );
}

export default function CartridgeControls(props: Props) {
  const [index, setIndex] = useState<number | null>(null);
  const { card, volume, stopLoop } = props;
  return (
    <div className="face-cartridge" role="group" aria-label={card.name}>
      {card.mode === "focus" ? (
        <Focus {...props} />
      ) : card.mode === "music" ? (
        <Music volume={volume} stop={stopLoop} />
      ) : index === null ? (
        <button
          type="button"
          onClick={() =>
            setIndex(Math.floor(Math.random() * TABLE_QUESTIONS.length))
          }
        >
          Question
        </button>
      ) : (
        <>
          <span aria-live="polite">{TABLE_QUESTIONS[index]}</span>
          <button
            type="button"
            onClick={() => setIndex((index + 1) % TABLE_QUESTIONS.length)}
          >
            Next
          </button>
          <button type="button" onClick={() => setIndex(null)}>
            Close
          </button>
        </>
      )}
    </div>
  );
}
