import WebSocket from "ws";

export interface VoiceProviderEvent {
  type: string;
  event_id?: string;
  client_event_id?: string;
  delta?: string;
  start_ms?: number;
  end_ms?: number;
  offset_ms?: number;
  delegation?: { id: string; target: string };
  usage?: { seconds?: number };
  reason?: unknown;
  error?: { code?: unknown; client_event_id?: string };
}
export interface VoiceContextEvent {
  type:
    | "session.commentary.append"
    | "session.thinking.append"
    | "session.instructions.append";
  event_id: string;
  delegation_id: string | null;
  content: string;
}
export interface VoiceConnection {
  closeSession(): void;
  dispose(): void;
  sendContext?(event: VoiceContextEvent): void;
}
export interface VoiceProvider {
  create(input: {
    apiKey: string;
    sdp: string;
    instructions: string;
    onSessionId: (id: string) => void;
  }): Promise<{ id: string; sdp: string; expiresAt?: number }>;
  attach(input: {
    apiKey: string;
    id: string;
    onEvent: (event: VoiceProviderEvent) => void;
    onDisconnect: () => void;
  }): Promise<VoiceConnection>;
}

/** Only an explicit HTTP rejection proves that creation did not succeed. */
export class VoiceCreationRejected extends Error {
  constructor() {
    super("OpenAI rejected the voice session. Check model access and billing.");
  }
}

export class OpenAILiveProvider implements VoiceProvider {
  async create(input: Parameters<VoiceProvider["create"]>[0]) {
    // No retries: after a lost response, another POST could create a second bill.
    const response = await fetch("https://api.openai.com/v1/live/sessions", {
      method: "POST",
      headers: {
        Authorization: `Bearer ${input.apiKey}`,
        "Content-Type": "application/json",
      },
      signal: AbortSignal.timeout(20_000),
      body: JSON.stringify({
        session: {
          model: "gpt-live-1.1",
          instructions: input.instructions,
          store: false,
          delegation: { type: "client" },
          client: {
            data_channel: {
              allowed_client_events: ["session.close"],
              allowed_server_events: [
                "session.started",
                "session.closed",
                "session.resumed",
                "session.paused",
                "session.input_transcript.delta",
                "session.output_transcript.delta",
                "session.usage.updated",
                "session.delegation.created",
                "error",
              ].map((type) => ({ type })),
            },
          },
        },
        transport: { type: "webrtc", sdp: input.sdp },
      }),
    });
    // A 5xx response may follow creation; do not release its reservation.
    if (response.status >= 400 && response.status < 500)
      throw new VoiceCreationRejected();
    if (!response.ok) throw new Error("Voice creation outcome is unknown.");
    const result = (await response.json()) as {
      session?: { id?: unknown; expires_at?: unknown };
      transport?: { type?: unknown; sdp?: unknown };
    };
    const id = result.session?.id;
    if (typeof id !== "string" || !/^[A-Za-z0-9_-]{1,256}$/.test(id))
      throw new Error("Voice creation outcome is unknown.");
    // Persist the provider ID even when the subsequent SDP validation fails.
    input.onSessionId(id);
    const sdp = result.transport?.sdp;
    if (
      result.transport?.type !== "webrtc" ||
      typeof sdp !== "string" ||
      !sdp ||
      sdp.length > 131072
    )
      throw new Error("Invalid voice answer.");
    const expiry = result.session?.expires_at;
    return {
      id,
      sdp,
      expiresAt:
        typeof expiry === "number" && Number.isFinite(expiry)
          ? expiry * 1000
          : undefined,
    };
  }

  async attach(
    input: Parameters<VoiceProvider["attach"]>[0],
  ): Promise<VoiceConnection> {
    return new Promise((resolve, reject) => {
      const socket = new WebSocket(
        `wss://api.openai.com/v1/live/sessions/${encodeURIComponent(input.id)}/attach`,
        {
          headers: { Authorization: `Bearer ${input.apiKey}` },
          handshakeTimeout: 10_000,
          maxPayload: 1024 * 1024,
        },
      );
      let disposed = false;
      let opened = false;
      socket.on("message", (data) => {
        try {
          const event = JSON.parse(data.toString()) as VoiceProviderEvent;
          if (typeof event.type === "string") input.onEvent(event);
        } catch {
          // Ignore malformed events; server deadlines remain authoritative.
        }
      });
      socket.once("open", () => {
        opened = true;
        resolve({
          sendContext(event) {
            if (socket.readyState !== WebSocket.OPEN)
              throw new Error("Voice control disconnected.");
            socket.send(JSON.stringify(event));
          },
          closeSession() {
            if (socket.readyState !== WebSocket.OPEN)
              throw new Error("Voice control disconnected.");
            socket.send(JSON.stringify({ type: "session.close" }));
          },
          dispose() {
            disposed = true;
            socket.terminate();
          },
        });
      });
      socket.on("error", () => {
        if (!opened) reject(new Error("Could not attach voice control."));
      });
      socket.on("close", () => {
        if (!opened) reject(new Error("Could not attach voice control."));
        else if (!disposed) input.onDisconnect();
      });
    });
  }
}
