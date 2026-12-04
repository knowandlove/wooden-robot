"use client";
import Face from "../../components/Face";
import { useRobot } from "../../components/useRobot";
export default function FacePage() {
  const { robot, connected } = useRobot();
  return (
    <main className="fullscreen-face">
      <Face
        state={robot?.state ?? "idle"}
        mood={robot?.devices.screen.mood ?? "companion"}
        fullBleed
        rotation={robot?.devices.screen.rotation === 180 ? 180 : 0}
      />
      <div className="face-status" role="status">
        {connected
          ? `${robot?.settings.name} · ${robot?.state} · simulator`
          : "Disconnected · waiting for robot core"}
      </div>
    </main>
  );
}
