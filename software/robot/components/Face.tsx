"use client";

import { useEffect, useRef, type RefObject } from "react";
import type { Mode, RobotState } from "../shared/types";
import type { VoiceLevels } from "../shared/voice-state";

export interface FaceProps {
  state: RobotState;
  mood?: Mode;
  pan?: number;
  tilt?: number;
  /** Physical screen mode: fill its container without a simulated bezel or head pose. */
  fullBleed?: boolean;
  rotation?: 0 | 180;
  voiceLevels?: RefObject<VoiceLevels>;
  connecting?: boolean;
}

/** Presentation only: the core owns state; touching the face never changes it. */
export default function Face({
  state,
  mood = "companion",
  pan = 0,
  tilt = 0,
  fullBleed = false,
  rotation = 0,
  voiceLevels,
  connecting = false,
}: FaceProps) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const current = useRef({ state, mood, voiceLevels, connecting });
  const refresh = useRef<(() => void) | null>(null);
  const pointer = useRef({ x: 0, y: 0, at: -Infinity });

  useEffect(() => {
    current.current = { state, mood, voiceLevels, connecting };
    refresh.current?.();
  }, [state, mood, voiceLevels, connecting]);

  useEffect(() => {
    const surface = canvas.current;
    const context = surface?.getContext("2d");
    if (!surface || !context) return;
    const media = window.matchMedia("(prefers-reduced-motion: reduce)");
    let frame = 0;
    let previous = 0;
    let gazeX = 0;
    let gazeY = 0;
    let inputEnvelope = 0;
    let outputEnvelope = 0;

    function paint(now: number) {
      if (!context) return;
      const reduced = media.matches;
      const {
        state: phase,
        mood: mode,
        voiceLevels: levels,
        connecting: waiting,
      } = current.current;
      const t = reduced ? 0 : now / 1000;
      const delta = previous ? Math.min(0.1, (now - previous) / 1000) : 1 / 60;
      previous = now;
      const input = Math.max(0, Math.min(1, levels?.current.inputLevel ?? 0));
      const output = Math.max(
        0,
        Math.min(
          1,
          levels?.current.outputLevel ?? (phase === "speaking" ? 0.4 : 0),
        ),
      );
      inputEnvelope +=
        (input - inputEnvelope) *
        (1 - Math.exp(-delta / (input > inputEnvelope ? 0.06 : 0.2)));
      outputEnvelope +=
        (output - outputEnvelope) *
        (1 - Math.exp(-delta / (output > outputEnvelope ? 0.045 : 0.16)));
      const hearing = reduced ? 0 : inputEnvelope;
      const talking = reduced ? 0 : outputEnvelope;
      const pointing = now - pointer.current.at < 3000;
      const targetX = reduced
        ? 0
        : pointing
          ? pointer.current.x
          : Math.sin(t * 0.45) * 0.35;
      const targetY = reduced
        ? 0
        : pointing
          ? pointer.current.y
          : Math.cos(t * 0.3) * 0.16;
      const follow = 1 - Math.exp(-5 * delta);
      gazeX += (targetX - gazeX) * follow;
      gazeY += (targetY - gazeY) * follow;
      const x = context;
      x.clearRect(0, 0, 1024, 600);
      x.fillStyle = "#000000";
      x.fillRect(0, 0, 1024, 600);

      let eye = "#ffe9c9";
      let glow = "#ffb45a";
      if (mode === "focus") {
        eye = "#d7dcff";
        glow = "#939fe0";
      }
      if (mode === "music") {
        eye = `hsl(${reduced ? 32 : (t * 28) % 360} 85% 83%)`;
        glow = `hsl(${reduced ? 32 : (t * 28) % 360} 85% 65%)`;
      }
      if (phase === "muted") {
        eye = "#a99d8d";
        glow = "#817462";
      }
      x.lineCap = "round";
      x.fillStyle = eye;
      x.strokeStyle = eye;
      x.shadowColor = glow;
      x.shadowBlur = phase === "muted" ? 8 : 30;
      const blinkPhase = t % 4.4;
      const blink = reduced
        ? 0
        : blinkPhase < 0.15
          ? Math.sin((blinkPhase / 0.15) * Math.PI)
          : 0;

      for (const side of [-1, 1]) {
        const bob =
          !reduced && mode === "music" ? Math.sin(t * 5) * 8 * side : 0;
        const cx = 512 + side * 190 + gazeX * 65;
        const cy = 300 + gazeY * 40 + bob - (phase === "thinking" ? 20 : 0);
        x.beginPath();
        if (phase === "muted") {
          x.lineWidth = 14;
          x.moveTo(cx - 34, cy);
          x.lineTo(cx + 34, cy);
          x.stroke();
        } else if (phase === "listening") {
          const width = 76 + hearing * 14;
          const height = Math.max(8, (118 + hearing * 18) * (1 - blink));
          x.roundRect(
            cx - width / 2,
            cy - height / 2 - hearing * 5,
            width,
            height,
            36,
          );
          x.fill();
          // A small glint reads as attentive without implying a direction sensor.
          x.shadowBlur = 0;
          x.fillStyle = "#000000";
          x.globalAlpha = 0.28;
          x.beginPath();
          x.arc(cx + 12, cy - 27, 7, 0, Math.PI * 2);
          x.fill();
          x.globalAlpha = 1;
          x.fillStyle = eye;
          x.shadowBlur = 30;
        } else if (phase === "speaking") {
          const height = Math.max(8, (48 - talking * 16) * (1 - blink));
          x.roundRect(
            cx - 43 - talking * 4,
            cy - height / 2 - talking * (side === -1 ? 10 : 6),
            86 + talking * 8,
            height,
            24,
          );
          x.fill();
          if (hearing > 0.08) {
            x.globalAlpha = 0.3 + hearing * 0.5;
            x.beginPath();
            x.arc(cx + side * 67, cy + 44, 4 + hearing * 6, 0, Math.PI * 2);
            x.fill();
            x.globalAlpha = 1;
          }
        } else {
          const h = Math.max(
            8,
            (waiting
              ? 82
              : mode === "focus"
                ? 70
                : phase === "thinking"
                  ? 78
                  : 104) *
              (1 - blink),
          );
          x.roundRect(cx - 32, cy - h / 2, 64, h, Math.min(32, h / 2));
          x.fill();
        }
      }

      if (phase === "thinking") {
        x.shadowBlur = 12;
        for (let i = 0; i < 3; i++) {
          x.globalAlpha = reduced
            ? 0.7
            : 0.35 + 0.65 * ((Math.sin(t * 4 - i) + 1) / 2);
          x.beginPath();
          x.arc(482 + i * 30, 405, 6, 0, Math.PI * 2);
          x.fill();
        }
      }
      if (phase === "listening" || phase === "speaking") {
        x.globalAlpha = phase === "speaking" ? 0.75 : 0.4;
        x.lineWidth = 7;
        for (let i = -2; i <= 2; i++) {
          const height = reduced
            ? phase === "speaking"
              ? 12
              : 4
            : 3 +
              (phase === "speaking" ? talking * 38 : hearing * 22) *
                (1 - Math.abs(i) * 0.18);
          x.beginPath();
          x.moveTo(512 + i * 13, 415 - height);
          x.lineTo(512 + i * 13, 415 + height);
          x.stroke();
        }
      }
      x.globalAlpha = 1;
      x.shadowBlur = 0;
      frame = reduced ? 0 : requestAnimationFrame(paint);
    }

    function redraw() {
      cancelAnimationFrame(frame);
      frame = requestAnimationFrame(paint);
    }
    refresh.current = redraw;
    media.addEventListener("change", redraw);
    redraw();
    return () => {
      cancelAnimationFrame(frame);
      media.removeEventListener("change", redraw);
      refresh.current = null;
    };
  }, []);

  const safePan = Math.max(-90, Math.min(90, pan));
  const safeTilt = Math.max(-20, Math.min(20, tilt));
  return (
    <div
      style={{
        perspective: fullBleed ? undefined : 1000,
        width: "100%",
        height: fullBleed ? "100%" : undefined,
        padding: fullBleed ? 0 : "2%",
        boxSizing: "border-box",
      }}
    >
      <canvas
        ref={canvas}
        width={1024}
        height={600}
        role="img"
        aria-label={`Robot face: ${state}, ${mood} mode`}
        data-state={state}
        data-presentation={fullBleed ? "physical" : "preview"}
        data-rotation={rotation}
        onPointerMove={(event) => {
          const bounds = event.currentTarget.getBoundingClientRect();
          pointer.current = {
            // CSS rotates the displayed panel; map touch back to canvas coordinates.
            x:
              (((event.clientX - bounds.left) / bounds.width) * 2 - 1) *
              (rotation === 180 ? -1 : 1),
            y:
              (((event.clientY - bounds.top) / bounds.height) * 2 - 1) *
              (rotation === 180 ? -1 : 1),
            at: performance.now(),
          };
        }}
        style={{
          width: "100%",
          height: fullBleed ? "100%" : "auto",
          display: "block",
          background: "#000000",
          borderRadius: fullBleed ? 0 : "12%",
          transform: fullBleed
            ? rotation === 180
              ? "rotate(180deg)"
              : "none"
            : `rotateY(${safePan * 0.22}deg) rotateX(${-safeTilt * 0.5}deg) rotate(${rotation}deg)`,
          boxShadow: fullBleed ? "none" : "0 12px 26px #21190d26",
        }}
      />
    </div>
  );
}
