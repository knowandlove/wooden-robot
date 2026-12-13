import { EventEmitter } from "node:events";
import { isDeepStrictEqual } from "node:util";
import {
  PAN_LIMIT,
  SIM_TILT_LIMIT,
  type Cartridge,
  type Command,
  type Mode,
  type Snapshot,
} from "../shared/types";
import {
  createSimulatedHardware,
  type Hardware,
  type HardwareEvent,
} from "./drivers";
import { createFakeProviders } from "./providers";
import {
  boolean,
  cartridge,
  configuration,
  nfcTag,
  number,
  object,
  settings,
  text,
  type Configuration,
} from "./persistence";

export class Robot extends EventEmitter {
  readonly hardware: Hardware;
  private unsubscribeHardware: () => void;
  private hardwareMuted = false;
  private config: Configuration;
  private state: Snapshot["state"] = "idle";
  private active: string | null = null;
  private revision = 0;
  private events: Snapshot["events"] = [];
  private transcript = "";
  private reply = "";
  private error: string | null = null;
  private interaction?: AbortController;
  private generation = 0;
  private focusEndsAt: number | null = null;
  private focusTimer?: ReturnType<typeof setTimeout>;
  private musicPlaying = false;
  constructor(
    config: Configuration,
    private save: (config: Configuration) => void = () => {},
    private providers = createFakeProviders(),
    hardware: Hardware = createSimulatedHardware(),
  ) {
    super();
    this.config = configuration(config);
    this.hardware = hardware;
    this.unsubscribeHardware = hardware.onInput((event) =>
      this.handleHardwareInput(event),
    );
    this.hardware.setBrightness(config.settings.ledBrightness);
    this.hardware.setVolume(config.settings.volume);
    this.hardware.setScreenRotation(config.settings.screenRotation);
    this.log("Robot core ready.");
    this.update();
  }
  private current(): Cartridge | null {
    return this.config.cartridges.find((c) => c.id === this.active) ?? null;
  }
  private mode(): Mode {
    return this.current()?.mode ?? "companion";
  }
  snapshot(): Snapshot {
    return structuredClone({
      revision: this.revision,
      state: this.state,
      simulator: true,
      provider: this.providers.name,
      settings: this.config.settings,
      cartridges: this.config.cartridges,
      activeCartridge: this.active,
      devices: this.hardware.devices,
      focusEndsAt: this.focusEndsAt,
      musicPlaying: this.musicPlaying,
      transcript: this.transcript,
      reply: this.reply,
      error: this.error,
      events: this.events,
    });
  }
  private log(message: string): void {
    this.events.unshift({
      id: (this.events[0]?.id ?? 0) + 1,
      time: new Date().toISOString(),
      message,
    });
    this.events = this.events.slice(0, 40);
  }
  private update(): void {
    this.hardware.setState(this.state, this.mode());
    this.revision++;
    this.emit("snapshot", this.snapshot());
  }
  private cancel(): void {
    this.generation++;
    this.interaction?.abort();
    this.interaction = undefined;
    this.hardware.stopCapture();
    this.hardware.stopSpeech();
    this.musicPlaying = false;
    if (this.state !== "muted") this.state = "idle";
  }
  private stopModes(): void {
    if (this.focusTimer) clearTimeout(this.focusTimer);
    this.focusTimer = undefined;
    this.focusEndsAt = null;
    this.musicPlaying = false;
  }
  setNfcStatus(
    status: "connecting" | "online" | "offline",
    linkable = false,
  ): void {
    const slot = this.hardware.devices.nfc;
    if (slot.status === status && slot.linkable === linkable) return;
    slot.status = status;
    slot.linkable = linkable;
    this.update();
  }
  private switchCartridge(id: string | null): void {
    this.cancel();
    this.stopModes();
    this.transcript = "";
    this.reply = "";
    this.error = null;
    this.active = id;
  }
  private commitCartridges(next: Configuration): void {
    // Editing an assignment cannot change which sticker is physically present.
    const previous = this.current();
    this.save(next);
    this.config = next;
    const observed = this.hardware.devices.nfc.tag;
    const selected = next.cartridges.find((c) => c.tag === observed) ?? null;
    if (!isDeepStrictEqual(previous, selected))
      this.switchCartridge(selected?.id ?? null);
  }
  command(raw: unknown): Snapshot {
    const c = object(raw);
    if (c.type !== "insert" && c.type !== "eject") this.error = null;
    switch (c.type as Command["type"]) {
      case "utterance": {
        const input = text(c.text, "Message", 2000);
        if (this.state === "muted")
          throw new Error("Unmute the robot before speaking.");
        if (!this.hardware.devices.hub.connected)
          throw new Error("Reconnect the simulated USB hub before speaking.");
        this.cancel();
        const generation = this.generation;
        this.interaction = new AbortController();
        this.state = "listening";
        this.transcript = input;
        this.reply = "";
        this.hardware.startCapture();
        this.log("Simulated microphone received an utterance.");
        this.update();
        void this.conversation(input, generation, this.interaction.signal);
        return this.snapshot();
      }
      case "mute": {
        const muted = boolean(c.muted, "Muted");
        if (!muted && this.hardwareMuted)
          throw new Error("Release hardware mute before unmuting.");
        this.cancel();
        this.hardware.setMuted(muted);
        this.state = muted ? "muted" : "idle";
        if (muted) this.musicPlaying = false;
        this.log(
          muted ? "Muted: capture and speech stopped." : "Microphone unmuted.",
        );
        break;
      }
      case "insert": {
        const id = text(c.id, "Cartridge ID", 80),
          selected = this.config.cartridges.find((v) => v.id === id);
        if (!selected)
          throw new Error("Unknown cartridge. Add it before inserting it.");
        this.handleHardwareInput({ type: "tag", tag: selected.tag });
        return this.snapshot();
      }
      case "eject":
        this.handleHardwareInput({ type: "tag", tag: null });
        return this.snapshot();
      case "move":
        this.hardware.move(
          number(c.pan, "Pan", -PAN_LIMIT, PAN_LIMIT),
          number(c.tilt, "Simulator tilt", -SIM_TILT_LIMIT, SIM_TILT_LIMIT),
        );
        break;
      case "camera":
        this.hardware.setCamera(boolean(c.enabled, "Camera enabled"));
        this.log(
          this.hardware.devices.camera.enabled
            ? "Synthetic camera enabled; no real images are captured."
            : "Camera disabled.",
        );
        break;
      case "recognize": {
        const identity =
          c.identity === null
            ? null
            : text(c.identity, "Synthetic identity", 60);
        this.hardware.recognize(identity);
        this.log(
          identity
            ? `Simulated recognition: ${identity}. No biometric data used.`
            : "Simulated visitor: unknown person.",
        );
        break;
      }
      case "hub": {
        const connected = boolean(c.connected, "Hub connected");
        this.cancel();
        this.musicPlaying = false;
        this.hardware.setHub(connected);
        this.log(
          connected
            ? "Simulated USB hub reconnected."
            : "Simulated USB hub disconnected; microphone and touch unavailable.",
        );
        break;
      }
      case "focus": {
        const running = boolean(c.running, "Focus running");
        if (this.mode() !== "focus" || !this.active)
          throw new Error("Insert a Focus cartridge first.");
        if (this.focusTimer) clearTimeout(this.focusTimer);
        this.focusEndsAt = running
          ? Date.now() + this.current()!.focusMinutes * 60000
          : null;
        if (running)
          this.focusTimer = setTimeout(() => {
            this.focusEndsAt = null;
            this.log("Focus block finished.");
            this.update();
          }, this.current()!.focusMinutes * 60000);
        this.log(running ? "Focus timer started." : "Focus timer stopped.");
        break;
      }
      case "music": {
        const playing = boolean(c.playing, "Music playing");
        if (this.mode() !== "music" || !this.active)
          throw new Error("Insert a Music cartridge first.");
        if (playing && !this.hardware.devices.hub.connected)
          throw new Error("Reconnect the USB hub before playback.");
        if (playing && this.state === "muted")
          throw new Error("Unmute before simulated playback.");
        this.cancel();
        this.musicPlaying = playing;
        if (playing) {
          this.state = "speaking";
          this.hardware.playSpeech(
            "Music demo · simulated playback, no audio service",
          );
        }
        this.log(
          playing
            ? "Music demo playing (simulated, no audio service)."
            : "Music demo paused.",
        );
        break;
      }
      case "home":
        this.log(
          `Simulated Home Assistant action: ${text(c.action, "Home action", 100)}. Nothing was sent to your home.`,
        );
        break;
      default:
        throw new Error("Unknown robot command.");
    }
    this.update();
    return this.snapshot();
  }
  handleHardwareInput(event: HardwareEvent): void {
    switch (event.type) {
      case "tag": {
        const tag = event.tag === null ? null : nfcTag(event.tag);
        if (tag === this.hardware.devices.nfc.tag) return;
        const selected = this.config.cartridges.find((c) => c.tag === tag);
        this.hardware.setTag(tag);
        this.switchCartridge(selected?.id ?? null);
        this.log(
          tag === null
            ? "Cartridge removed."
            : selected
              ? `Inserted ${selected.name}.`
              : "Unknown NFC tag; returned to default companion mode.",
        );
        break;
      }
      case "hardware-mute":
        this.hardwareMuted = boolean(event.muted, "Hardware mute");
        this.command({ type: "mute", muted: this.hardwareMuted });
        return;
      case "direction":
        this.hardware.devices.mic.direction = number(
          event.degrees,
          "Direction of arrival",
          -180,
          180,
        );
        break;
      case "touch":
        this.hardware.touch(event.x, event.y);
        this.log("Simulated touch received on face.");
        break;
    }
    this.update();
  }
  private async conversation(
    input: string,
    generation: number,
    signal: AbortSignal,
  ): Promise<void> {
    const live = () => !signal.aborted && generation === this.generation;
    try {
      const words = await this.providers.stt.transcribe(
        { kind: "text", text: input },
        signal,
      );
      if (!live()) return;
      this.hardware.stopCapture();
      this.transcript = words;
      this.state = "thinking";
      this.update();
      const reply = await this.providers.llm.respond(
        words,
        this.current(),
        signal,
      );
      if (!live()) return;
      const speech = await this.providers.tts.synthesize(reply, signal);
      if (!live()) return;
      this.reply = reply;
      this.state = "speaking";
      this.hardware.playSpeech(speech.text, speech.audio);
      this.update();
      await new Promise<void>((resolve) => {
        const timer = setTimeout(resolve, speech.durationMs);
        signal.addEventListener(
          "abort",
          () => {
            clearTimeout(timer);
            resolve();
          },
          { once: true },
        );
      });
      if (!live()) return;
      this.hardware.stopSpeech();
      this.state = "idle";
      this.log("Simulated conversation completed.");
      this.update();
    } catch {
      if (!live()) return;
      this.cancel();
      this.error =
        "The voice provider could not complete this request. Please try again.";
      this.log(this.error);
      this.update();
    }
  }
  saveCartridge(raw: unknown): Snapshot {
    const value = cartridge(raw, true),
      existing = this.config.cartridges.find((c) => c.id === value.id);
    if (!existing && this.config.cartridges.length >= 100)
      throw new Error("Maximum 100 cartridges.");
    if (
      this.config.cartridges.some(
        (c) => c.tag === value.tag && c.id !== value.id,
      )
    )
      throw new Error("That NFC tag is already assigned.");
    const next = structuredClone(this.config);
    next.cartridges = existing
      ? next.cartridges.map((c) => (c.id === value.id ? value : c))
      : [...next.cartridges, value];
    this.commitCartridges(next);
    this.log(`${existing ? "Updated" : "Added"} cartridge ${value.name}.`);
    this.update();
    return this.snapshot();
  }
  deleteCartridge(id: string): Snapshot {
    if (!this.config.cartridges.some((c) => c.id === id))
      throw new Error("Cartridge not found.");
    const next = structuredClone(this.config);
    next.cartridges = next.cartridges.filter((c) => c.id !== id);
    this.commitCartridges(next);
    this.log("Cartridge deleted.");
    this.update();
    return this.snapshot();
  }
  saveSettings(raw: unknown): Snapshot {
    const partial = object(raw);
    const next = {
      ...this.config,
      settings: settings({ ...this.config.settings, ...partial }),
    };
    this.save(next);
    this.config = next;
    this.hardware.setBrightness(next.settings.ledBrightness);
    this.hardware.setVolume(next.settings.volume);
    this.hardware.setScreenRotation(next.settings.screenRotation);
    this.log("Settings saved.");
    this.update();
    return this.snapshot();
  }
  close(): void {
    this.cancel();
    this.stopModes();
    this.unsubscribeHardware();
    this.removeAllListeners();
  }
}
