/** Responses stays server-side. No SDK retries, tools, background job, or stored conversation. */
export interface ReasoningUsage {
  input_tokens: number;
  output_tokens: number;
  input_tokens_details?: {
    cached_tokens?: number;
    cache_write_tokens?: number;
  };
}
export interface ReasoningResult {
  id: string;
  model: string;
  service_tier?: string;
  status: string;
  output?: unknown;
  usage?: ReasoningUsage;
}
export interface ReasoningProvider {
  run(input: {
    apiKey: string;
    instructions: string;
    context: string;
    signal: AbortSignal;
    onResponseId: (id: string) => void;
  }): Promise<ReasoningResult>;
}
export class ReasoningRejected extends Error {
  constructor() {
    super("The reasoning request was rejected.");
  }
}
export function responseId(value: unknown): value is string {
  return typeof value === "string" && /^[A-Za-z0-9_-]{1,256}$/.test(value);
}

export class OpenAIReasoningProvider implements ReasoningProvider {
  async run(
    input: Parameters<ReasoningProvider["run"]>[0],
  ): Promise<ReasoningResult> {
    const response = await fetch("https://api.openai.com/v1/responses", {
      method: "POST",
      headers: {
        Authorization: `Bearer ${input.apiKey}`,
        "Content-Type": "application/json",
      },
      signal: input.signal,
      body: JSON.stringify({
        model: "gpt-6-luna",
        instructions: input.instructions,
        input: input.context,
        reasoning: { effort: "low" },
        service_tier: "default",
        store: false,
        background: false,
        stream: true,
        max_output_tokens: 2048,
        tools: [],
        tool_choice: "none",
      }),
    });
    if (response.status >= 400 && response.status < 500) {
      await response.body?.cancel();
      throw new ReasoningRejected();
    }
    if (!response.ok || !response.body) {
      await response.body?.cancel();
      throw new Error("Reasoning outcome is unknown.");
    }
    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";
    let received = 0;
    let knownId: string | undefined;
    let final: ReasoningResult | undefined;
    try {
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        received += value.byteLength;
        if (received > 1024 * 1024)
          throw new Error("Reasoning response exceeded its limit.");
        buffer += decoder.decode(value, { stream: true });
        // SSE can split both UTF-8 characters and CRLF boundaries across chunks.
        let boundary: RegExpExecArray | null;
        while ((boundary = /\r?\n\r?\n/.exec(buffer))) {
          const block = buffer.slice(0, boundary.index);
          buffer = buffer.slice(boundary.index + boundary[0].length);
          const data = block
            .split(/\r?\n/)
            .filter((line) => line.startsWith("data:"))
            .map((line) => line.slice(5).replace(/^ /, ""))
            .join("\n");
          if (!data || data === "[DONE]") continue;
          const event = JSON.parse(data) as {
            type?: string;
            response?: ReasoningResult;
          };
          const result = event.response;
          if (event.type === "response.created") {
            if (
              !result ||
              !responseId(result.id) ||
              (knownId && knownId !== result.id)
            )
              throw new Error("Invalid reasoning response identifier.");
            if (!knownId) input.onResponseId(result.id);
            knownId = result.id;
          }
          if (
            [
              "response.completed",
              "response.incomplete",
              "response.failed",
            ].includes(event.type ?? "")
          ) {
            if (
              !result ||
              !responseId(result.id) ||
              (knownId && knownId !== result.id)
            )
              throw new Error("Invalid reasoning result.");
            if (!knownId) input.onResponseId(result.id);
            knownId = result.id;
            final = result;
            break;
          }
          if (event.type === "error")
            throw new Error("Reasoning provider error.");
        }
        if (final) break;
      }
      if (!final) throw new Error("Reasoning outcome is unknown.");
      return final;
    } finally {
      await reader.cancel().catch(() => {});
    }
  }
}

/** Read only completed assistant text, never reasoning items or tool output. */
export function answerText(result: ReasoningResult): string | undefined {
  if (result.status !== "completed" || !Array.isArray(result.output)) return;
  const pieces: string[] = [];
  for (const item of result.output) {
    if (!item || typeof item !== "object") return;
    if (item.type === "reasoning") continue;
    if (
      item.type !== "message" ||
      item.role !== "assistant" ||
      item.status !== "completed" ||
      !Array.isArray(item.content)
    )
      return;
    for (const part of item.content) {
      if (part?.type === "output_text" && typeof part.text === "string")
        pieces.push(part.text);
      else if (part?.type === "refusal" && typeof part.refusal === "string")
        pieces.push(part.refusal);
      else return;
    }
  }
  const text = pieces.join("\n").trim();
  return text || undefined;
}
