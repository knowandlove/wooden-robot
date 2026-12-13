export type RobotState =
  "idle" | "listening" | "thinking" | "speaking" | "muted";
export type Mode = "companion" | "focus" | "music";
export interface Cartridge {
  id: string;
  name: string;
  tag: string;
  mode: Mode;
  instructions: string;
  focusMinutes: number;
}
export type ScreenRotation = 0 | 180;
export interface Settings {
  screenRotation: ScreenRotation;
  name: string;
  ledBrightness: number;
  volume: number;
}
export interface Snapshot {
  revision: number;
  // Opaque per-activation value attached to HTTP and event-stream snapshots.
  cartridgeContext?: string;
  state: RobotState;
  simulator: true;
  provider: string;
  settings: Settings;
  cartridges: Cartridge[];
  activeCartridge: string | null;
  devices: {
    servos: { pan: number; tilt: number; connected: boolean };
    leds: { brightness: number; color: string };
    mic: {
      muted: boolean;
      capturing: boolean;
      direction: number;
      connected: boolean;
    };
    speaker: { playing: boolean; text: string; volume: number };
    camera: { enabled: boolean; identity: string | null };
    screen: {
      state: RobotState;
      mood: Mode;
      rotation: ScreenRotation;
      connected: boolean;
    };
    nfc: {
      tag: string | null;
      linkable?: boolean;
      status?: "simulated" | "connecting" | "online" | "offline";
    };
    hub: { connected: boolean };
  };
  focusEndsAt: number | null;
  musicPlaying: boolean;
  transcript: string;
  reply: string;
  error: string | null;
  events: { id: number; time: string; message: string }[];
}
export type Command =
  | { type: "utterance"; text: string }
  | { type: "mute"; muted: boolean }
  | { type: "insert"; id: string }
  | { type: "eject" }
  | { type: "move"; pan: number; tilt: number }
  | { type: "camera"; enabled: boolean }
  | { type: "recognize"; identity: string | null }
  | { type: "hub"; connected: boolean }
  | { type: "focus"; running: boolean }
  | { type: "music"; playing: boolean }
  | { type: "home"; action: string };
export const PAN_LIMIT = 90;
export const SIM_TILT_LIMIT = 20;
export const LED_CAP = 0.2;
