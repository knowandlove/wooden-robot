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
        pan={robot?.devices.servos.pan ?? 0}
        tilt={robot?.devices.servos.tilt ?? 0}
      />
      <div className="face-status">
        {connected
          ? `${robot?.settings.name} · ${robot?.state} · simulator`
          : "Disconnected · waiting for robot core"}{" "}
        <a href="/">Controls ↗</a>
      </div>
    </main>
  );
}
