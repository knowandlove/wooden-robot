"use client";
import { useEffect } from "react";

/** Keep a visible conversation awake, without holding the phone on at rest. */
export function useConversationWakeLock(active: boolean) {
  useEffect(() => {
    if (!active || !navigator.wakeLock) return;
    let stopped = false;
    let pending = false;
    let lock: WakeLockSentinel | null = null;
    const release = () => {
      const current = lock;
      lock = null;
      void current?.release().catch(() => {});
    };
    const request = async () => {
      if (stopped || pending || lock || document.visibilityState !== "visible")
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
        // Some mobile/browser power policies deny a wake lock. Voice still works;
        // hiding or locking the page ends the conversation through useLiveVoice.
      } finally {
        pending = false;
      }
    };
    const visibility = () => {
      if (document.visibilityState === "visible") void request();
      else release();
    };
    void request();
    document.addEventListener("visibilitychange", visibility);
    document.addEventListener("freeze", release);
    window.addEventListener("pagehide", release);
    return () => {
      stopped = true;
      document.removeEventListener("visibilitychange", visibility);
      document.removeEventListener("freeze", release);
      window.removeEventListener("pagehide", release);
      release();
    };
  }, [active]);
}
