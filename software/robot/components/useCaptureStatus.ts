"use client";
import { useEffect, useState } from "react";
import type { CaptureStatus } from "../shared/voice-state";

export function useCaptureStatus(enabled: boolean) {
  const [status, setStatus] = useState<CaptureStatus | null>(null);
  useEffect(() => {
    if (!enabled) {
      setStatus(null);
      return;
    }
    let alive = true,
      pending = false;
    const refresh = async () => {
      if (pending) return;
      pending = true;
      try {
        const response = await fetch("/api/voice/capture", {
          cache: "no-store",
          signal: AbortSignal.timeout(2500),
        });
        if (!response.ok) throw new Error();
        const next = (await response.json()) as CaptureStatus;
        if (alive) setStatus(next);
      } catch {
        if (alive)
          setStatus((previous) => ({
            enabled: previous?.enabled ?? true,
            capture: "unknown",
            ready: false,
            inputLevel: 0,
            outputLevel: 0,
            updatedAt: Date.now(),
          }));
      } finally {
        pending = false;
      }
    };
    void refresh();
    const timer = setInterval(() => void refresh(), 1000);
    return () => {
      alive = false;
      clearInterval(timer);
    };
  }, [enabled]);
  return status;
}
