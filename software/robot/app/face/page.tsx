"use client";
import { useEffect } from "react";
import Face from "../../components/Face";
import { useRobot } from "../../components/useRobot";
export default function FacePage() {
  const { robot } = useRobot();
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
  return (
    <main className="fullscreen-face">
      <Face
        state={robot?.state ?? "idle"}
        mood={robot?.devices.screen.mood ?? "companion"}
        fullBleed
        rotation={robot?.devices.screen.rotation === 180 ? 180 : 0}
      />
    </main>
  );
}
