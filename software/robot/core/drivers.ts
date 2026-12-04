import {
  LED_CAP,
  PAN_LIMIT,
  SIM_TILT_LIMIT,
  type Mode,
  type RobotState,
  type Snapshot,
} from "../shared/types";

export type HardwareEvent =
  | { type: "tag"; tag: string | null }
  | { type: "hardware-mute"; muted: boolean }
  | { type: "direction"; degrees: number }
  | { type: "touch"; x: number; y: number };

const escape = (text: string) =>
  text.replace(
    /[&<>"']/g,
    (c) =>
      ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&apos;",
      })[c]!,
  );

// Real drivers implement these contracts. The simulator never opens a device.
export interface ServoDriver {
  move(pan: number, tilt: number): void;
}
export interface LedDriver {
  setBrightness(brightness: number): void;
}
export interface NfcDriver {
  setTag(tag: string | null): void;
}
export interface MicrophoneDriver {
  startCapture(): void;
  stopCapture(): void;
  setMuted(muted: boolean): void;
}
export interface SpeakerDriver {
  playSpeech(
    text: string,
    audio?: { data: Uint8Array; mimeType: string },
  ): void;
  stopSpeech(): void;
  setVolume(volume: number): void;
}
export interface CameraFrame {
  contentType: string;
  data: string | Uint8Array;
}
export interface CameraDriver {
  setCamera(enabled: boolean): void;
  recognize(identity: string | null): void;
  frame(): CameraFrame;
}
export interface ScreenDriver {
  setScreenRotation(rotation: 0 | 180): void;
  setState(state: RobotState, mood: Mode): void;
  touch(x: number, y: number): { x: number; y: number };
}
export interface UsbHubDriver {
  setHub(connected: boolean): void;
}
export interface Hardware
  extends
    ServoDriver,
    LedDriver,
    NfcDriver,
    MicrophoneDriver,
    SpeakerDriver,
    CameraDriver,
    ScreenDriver,
    UsbHubDriver {
  readonly devices: Snapshot["devices"];
  onInput(listener: (event: HardwareEvent) => void): () => void;
}

// Passive components are modeled as dependencies, not invented control APIs.
export const SIMULATED_INVENTORY = {
  screen:
    "Hosyond 1024×600 screen and GT911 touch; upright by default; configurable rotation",
  camera: "Unistorm CSI camera; generated frames only",
  microphone:
    "reSpeaker XVF3800 microphone, direction-of-arrival and hardware mute",
  speaker: "Mono 4Ω 5W speaker using reSpeaker amplifier",
  servos: "Two ST3215 servos through Bus Servo Adapter (A)",
  nfc: "PN532 reader in the base",
  leds: "SK6812 RGBW strip through 74AHCT125; brightness capped",
  hub: "Waveshare USB HUB HAT (B); microphone and touch dependency",
} as const;

function bounded(value: number, min: number, max: number, name: string) {
  if (
    typeof value !== "number" ||
    !Number.isFinite(value) ||
    value < min ||
    value > max
  ) {
    throw new Error(`${name} must be between ${min} and ${max}`);
  }
}

export class SimulatedHardware implements Hardware {
  private readonly listeners = new Set<(event: HardwareEvent) => void>();

  onInput(listener: (event: HardwareEvent) => void): () => void {
    this.listeners.add(listener);
    return () => {
      this.listeners.delete(listener);
    };
  }

  /** Simulator input injection uses the same events a real adapter emits. */
  emitInput(event: HardwareEvent): void {
    switch (event.type) {
      case "tag":
        if (
          event.tag !== null &&
          (typeof event.tag !== "string" ||
            !event.tag.trim() ||
            event.tag.length > 120)
        )
          throw new Error("NFC tag must be 1–120 characters or null");
        break;
      case "hardware-mute":
        if (typeof event.muted !== "boolean")
          throw new Error("Muted must be boolean");
        break;
      case "direction":
        bounded(event.degrees, -180, 180, "Direction");
        break;
      case "touch":
        this.touch(event.x, event.y);
        break;
      default:
        throw new Error("Unknown hardware input");
    }
    // Input reports an observation; the core owns resulting state transitions.
    for (const listener of this.listeners) listener(event);
  }

  readonly devices: Snapshot["devices"] = {
    servos: { pan: 0, tilt: 0, connected: true },
    leds: { brightness: 0.15, color: "#e8b884" },
    mic: { muted: false, capturing: false, direction: 0, connected: true },
    speaker: { playing: false, text: "", volume: 0.5 },
    camera: { enabled: false, identity: null },
    screen: {
      state: "idle",
      mood: "companion",
      rotation: 0,
      connected: true,
    },
    nfc: { tag: null },
    hub: { connected: true },
  };

  move(pan: number, tilt: number) {
    bounded(pan, -PAN_LIMIT, PAN_LIMIT, "Pan");
    bounded(tilt, -SIM_TILT_LIMIT, SIM_TILT_LIMIT, "Simulator tilt");
    if (!this.devices.servos.connected)
      throw new Error("Servo bus is disconnected");
    this.devices.servos.pan = pan;
    this.devices.servos.tilt = tilt;
  }

  setBrightness(brightness: number) {
    bounded(brightness, 0, LED_CAP, "LED brightness");
    this.devices.leds.brightness = brightness;
  }

  setVolume(volume: number) {
    bounded(volume, 0, 1, "Volume");
    this.devices.speaker.volume = volume;
  }

  setMuted(muted: boolean) {
    if (typeof muted !== "boolean") throw new Error("Muted must be boolean");
    this.devices.mic.muted = muted;
    if (muted) {
      this.stopCapture();
      this.stopSpeech();
    }
  }

  setHub(connected: boolean) {
    if (typeof connected !== "boolean")
      throw new Error("Connected must be boolean");
    this.devices.hub.connected = connected;
    this.devices.mic.connected = connected;
    if (!connected) {
      this.stopCapture();
      this.stopSpeech();
    }
    // HDMI remains connected; touch() separately checks USB connectivity.
  }

  frame(): CameraFrame {
    const { camera } = this.devices;
    const time = new Date().toLocaleTimeString("en-GB");
    const x = 240 + Math.sin(Date.now() / 2500) * 35;
    return {
      contentType: "image/svg+xml",
      data: `<svg xmlns="http://www.w3.org/2000/svg" width="640" height="360" viewBox="0 0 640 360"><rect width="640" height="360" fill="#252c29"/><path d="M0 280L230 160L640 260V360H0Z" fill="#39433b"/><path d="M460 0v230m-120-230v250" stroke="#65705b" stroke-width="6"/>${camera.enabled ? `<rect x="${x}" y="70" width="145" height="200" rx="18" fill="none" stroke="#bcdfb9" stroke-width="2"/><circle cx="${x + 72}" cy="130" r="36" fill="#909e84"/><path d="M${x + 28} 240q44-95 88 0" fill="#909e84"/><text x="24" y="304" fill="#e3ecdd" font-family="sans-serif" font-size="18">${escape(camera.identity ?? "Unknown synthetic visitor")}</text>` : '<text x="320" y="180" text-anchor="middle" fill="#d6ddcf" font-family="sans-serif" font-size="24">Camera off</text>'}<text x="24" y="32" fill="#d6ddcf" font-family="sans-serif" font-size="14">SIMULATED CAMERA · NO REAL IMAGES</text><text x="24" y="337" fill="#c0cbb7" font-family="monospace" font-size="12">${camera.enabled ? time : "Enable in controls to view the synthetic scene"}</text></svg>`,
    };
  }

  setCamera(enabled: boolean) {
    if (typeof enabled !== "boolean")
      throw new Error("Enabled must be boolean");
    this.devices.camera.enabled = enabled;
    if (!enabled) this.devices.camera.identity = null;
  }

  recognize(identity: string | null) {
    if (!this.devices.camera.enabled)
      throw new Error("Enable the simulated camera first");
    if (
      identity !== null &&
      (typeof identity !== "string" || !identity.trim() || identity.length > 80)
    ) {
      throw new Error("Synthetic identity must be 1–80 characters or null");
    }
    this.devices.camera.identity = identity?.trim() ?? null;
  }

  setTag(tag: string | null) {
    if (
      tag !== null &&
      (typeof tag !== "string" || !tag.trim() || tag.length > 120)
    )
      throw new Error("NFC tag must be 1–120 characters or null");
    this.devices.nfc.tag = tag;
  }

  startCapture() {
    if (this.devices.mic.muted) throw new Error("Microphone is muted");
    if (!this.devices.mic.connected)
      throw new Error("Microphone USB connection is disconnected");
    this.devices.mic.capturing = true;
  }

  stopCapture() {
    this.devices.mic.capturing = false;
  }

  playSpeech(text: string, audio?: { data: Uint8Array; mimeType: string }) {
    // Fake speaker visualizes playback only; optional audio bytes are not played.
    void audio;
    if (this.devices.mic.muted) throw new Error("Robot is muted");
    if (!this.devices.hub.connected)
      throw new Error("Speaker USB connection is disconnected");
    this.devices.speaker.text = text;
    this.devices.speaker.playing = true;
  }

  stopSpeech() {
    this.devices.speaker.playing = false;
    this.devices.speaker.text = "";
  }

  setState(state: RobotState, mood: Mode) {
    this.devices.screen.state = state;
    this.devices.screen.mood = mood;
    this.devices.leds.color = {
      idle: "#e8b884",
      listening: "#80c7b8",
      thinking: "#a99cdb",
      speaking: "#edbb6b",
      muted: "#b66d6d",
    }[state];
  }

  setScreenRotation(rotation: 0 | 180) {
    if (rotation !== 0 && rotation !== 180)
      throw new Error("Screen rotation must be 0 or 180 degrees.");
    this.devices.screen.rotation = rotation;
  }

  touch(x: number, y: number) {
    if (!this.devices.hub.connected)
      throw new Error("Touch USB connection is disconnected");
    bounded(x, 0, 1024, "Touch x");
    bounded(y, 0, 600, "Touch y");
    // Coordinates are logical/upright. A physical adapter must map rotation.
    return { x, y };
  }
}

export function createSimulatedHardware(): SimulatedHardware {
  return new SimulatedHardware();
}
