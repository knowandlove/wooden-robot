import type { Cartridge } from "../shared/types";

export type SpeechInput =
  | { kind: "text"; text: string }
  | { kind: "audio"; data: Uint8Array; mimeType: string };
export interface SpeechToText {
  transcribe(input: SpeechInput, signal: AbortSignal): Promise<string>;
}
export interface LanguageModel {
  respond(
    text: string,
    cartridge: Cartridge | null,
    signal: AbortSignal,
  ): Promise<string>;
}
export interface TextToSpeech {
  synthesize(
    text: string,
    signal: AbortSignal,
  ): Promise<{
    text: string;
    durationMs: number;
    audio?: { data: Uint8Array; mimeType: string };
  }>;
}
export interface ProviderSuite {
  name: string;
  stt: SpeechToText;
  llm: LanguageModel;
  tts: TextToSpeech;
}

/** Shared cancellation primitive. Aborted work must never revive a muted robot. */
export function abortableDelay(ms: number, signal: AbortSignal): Promise<void> {
  return new Promise((resolve, reject) => {
    if (signal.aborted) {
      reject(new DOMException("Cancelled", "AbortError"));
      return;
    }
    const timer = setTimeout(() => {
      signal.removeEventListener("abort", abort);
      resolve();
    }, ms);
    function abort() {
      clearTimeout(timer);
      signal.removeEventListener("abort", abort);
      reject(new DOMException("Cancelled", "AbortError"));
    }
    signal.addEventListener("abort", abort, { once: true });
  });
}

/** No network calls and no key required. Provider selection is server-side. */
export function createFakeProviders(delayMs = 500): ProviderSuite {
  return {
    name: "Simulator · OpenAI planned",
    stt: {
      async transcribe(input, signal) {
        if (input.kind === "audio")
          throw new Error(
            "The simulated speech provider accepts typed input only; connect a real speech provider for audio.",
          );
        await abortableDelay(delayMs, signal);
        return input.text.trim();
      },
    },
    llm: {
      async respond(text, cartridge, signal) {
        await abortableDelay(delayMs, signal);
        const topic = text.slice(0, 160);
        const guidance = cartridge?.instructions.trim().slice(0, 100);
        const prefix = guidance ? `My cartridge guide is “${guidance}”. ` : "";
        switch (cartridge?.mode) {
          case "focus":
            return `${prefix}Let's make room for one thing. Your focus session is ${cartridge.focusMinutes} minutes. I heard “${topic}”. Press Start focus when you're ready. This is a simulated response.`;
          case "music":
            return `${prefix}I've got the music mood ready. I heard “${topic}”. Press Play demo to animate simulated playback; no music service is connected.`;
          default:
            return `${prefix}I'm here with you. You said “${topic}”. In simulator mode I can show you how listening, thinking, and speaking will feel; a live AI connection comes next.`;
        }
      },
    },
    tts: {
      async synthesize(text, signal) {
        await abortableDelay(Math.min(delayMs, 250), signal);
        return { text, durationMs: Math.max(1, delayMs * 4) };
      },
    },
  };
}
