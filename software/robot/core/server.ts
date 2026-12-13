import {
  createServer,
  type IncomingMessage,
  type ServerResponse,
} from "node:http";
import { randomUUID } from "node:crypto";
import { resolve } from "node:path";
import { cartridgeStation } from "./cartridge-station";
import { startWindowsNfc } from "./nfc-windows";
import { Robot } from "./robot";
import { ConfigStore, object } from "./persistence";
import { VoiceManager, VoiceError } from "./voice";
import { sameSecret } from "../lib/local-access";
import { CaptureRegistry } from "./capture";
import type { CaptureReport } from "../shared/voice-state";
import type { Snapshot } from "../shared/types";
import { MemoryStore, MemoryError } from "./memory";

const store = new ConfigStore(resolve(process.env.ROBOT_DATA_DIR ?? "data"));
const robot = new Robot(store.load(), (config) => store.save(config));
const capture = new CaptureRegistry(
  resolve(process.env.ROBOT_DATA_DIR ?? "data", "capture-state.json"),
);
let memory: MemoryStore | null = null;
if (process.env.ROBOT_LOCAL_TOKEN && process.env.ROBOT_MEMORY_DB) {
  try {
    memory = new MemoryStore(process.env.ROBOT_MEMORY_DB);
  } catch {
    console.error(
      "Robot Memory storage is unavailable; other robot functions remain active.",
    );
  }
}
const voice =
  process.env.ROBOT_LOCAL_TOKEN && process.env.ROBOT_VOICE_ENV_FILE
    ? new VoiceManager({
        dataDirectory: resolve(process.env.ROBOT_DATA_DIR ?? "data"),
        configPath: process.env.ROBOT_VOICE_ENV_FILE,
      })
    : null;
// A tap belongs to one activation, even if a card is removed and put back.
// The station runs before the SSE listeners, including on active profile edits.
let cartridgeContext = randomUUID();
const station = cartridgeStation(robot, process.env, startWindowsNfc, () => {
  cartridgeContext = randomUUID();
  void voice?.stop().catch(() => {});
});
const voiceSnapshot = (snapshot: Snapshot) => ({
  ...snapshot,
  cartridgeContext,
});
const json = (res: ServerResponse, status: number, value: unknown) => {
  res.writeHead(status, {
    "Content-Type": "application/json",
    "Cache-Control": "no-store",
  });
  res.end(JSON.stringify(value));
};
async function body(req: IncomingMessage): Promise<unknown> {
  if (!req.headers["content-type"]?.startsWith("application/json"))
    throw new Error("Send application/json.");
  let size = 0;
  const chunks: Buffer[] = [];
  for await (const chunk of req) {
    size += chunk.length;
    if (size > 65536) throw new Error("Request is too large.");
    chunks.push(chunk);
  }
  return JSON.parse(Buffer.concat(chunks).toString());
}
const server = createServer(async (req, res) => {
  try {
    const url = new URL(req.url ?? "/", "http://localhost");
    if (req.method === "GET" && url.pathname === "/api/health")
      return json(res, 200, { ok: true });
    if (
      process.env.ROBOT_LOCAL_TOKEN &&
      !sameSecret(
        req.headers["x-robot-local-token"],
        process.env.ROBOT_LOCAL_TOKEN,
      )
    )
      return json(res, 401, { error: "Local pairing required." });
    if (
      url.pathname === "/api/memory" ||
      url.pathname.startsWith("/api/memory/")
    ) {
      if (req.method === "GET" && url.pathname === "/api/memory/status")
        return json(res, 200, {
          available: Boolean(memory),
          shared: true,
          voiceConnected: false,
        });
      if (!process.env.ROBOT_LOCAL_TOKEN || !memory)
        return json(res, 503, {
          error: "Memory requires the paired hub and its private database.",
        });
      const actor = req.headers["x-robot-session-id"];
      if (typeof actor !== "string" || !/^[A-Za-z0-9_-]{32}$/.test(actor))
        return json(res, 401, {
          error: "A signed-in owner session is required.",
        });
      if (req.method === "GET" && url.pathname === "/api/memory/revision")
        return json(res, 200, { revision: memory.getRevision() });
      if (
        req.method === "GET" &&
        url.pathname.startsWith("/api/memory/records/")
      )
        return json(res, 200, {
          memory: memory.get(
            decodeURIComponent(
              url.pathname.slice("/api/memory/records/".length),
            ),
          ),
        });
      if (req.method === "GET" && url.pathname === "/api/memory")
        return json(
          res,
          200,
          memory.listPage(url.searchParams.get("query") || "", {
            limit: 50,
            offset: Number(url.searchParams.get("offset") || 0),
            ...(url.searchParams.has("revision")
              ? { expectedRevision: Number(url.searchParams.get("revision")) }
              : {}),
          }),
        );
      if (req.method === "POST" && url.pathname === "/api/memory/proposals")
        return json(res, 200, memory.propose(await body(req), actor));
      if (req.method === "POST" && url.pathname === "/api/memory/confirm")
        return json(res, 200, memory.confirm(await body(req), actor));
      return json(res, 404, { error: "Memory route not found." });
    }
    if (url.pathname.startsWith("/api/voice/")) {
      if (req.method === "GET" && url.pathname === "/api/voice/capture")
        return json(res, 200, { ...capture.status(), enabled: !!voice });
      if (!voice) {
        if (req.method === "GET" && url.pathname === "/api/voice/status")
          return json(res, 200, {
            configured: false,
            available: false,
            active: false,
            uncertain: false,
            dailyMinutes: 20,
            usedSeconds: 0,
            remainingSeconds: 0,
            idleSeconds: 30,
            sessionMinutes: 5,
            timezone: "UTC",
            message: "Start the local Windows hub to enable voice.",
          });
        return json(res, 503, {
          error: "Voice requires the authenticated local hub launcher.",
        });
      }
      if (req.method === "GET" && url.pathname === "/api/voice/status")
        return json(res, 200, voice.status());
      if (req.method === "POST" && url.pathname === "/api/voice/revoke") {
        await voice.stop();
        return json(res, 200, voice.status());
      }
      if (req.method === "POST") {
        const input = object(await body(req));
        if (url.pathname === "/api/voice/capture/reset")
          return json(res, 200, capture.clearStale(input.confirmed));
        if (url.pathname === "/api/voice/capture")
          return json(
            res,
            200,
            capture.report(input as unknown as CaptureReport),
          );
        if (url.pathname === "/api/voice/session") {
          const snapshot = robot.snapshot();
          if (snapshot.devices.mic.muted || !snapshot.devices.hub.connected)
            return json(res, 409, {
              error: "Unmute the robot and connect the hub first.",
            });
          if (
            typeof input.sdp !== "string" ||
            typeof input.clientId !== "string"
          )
            return json(res, 400, {
              error: "An SDP offer and client ID are required.",
            });
          if (!capture.isLive(input.clientId))
            return json(res, 409, {
              error: "A fresh microphone capture report is required.",
            });
          if (input.cartridgeContext !== cartridgeContext) {
            const status = voice.status();
            if (!status.configured)
              return json(res, 503, { error: status.message });
            return json(res, 409, {
              error: "Cartridge changed. Tap to talk again.",
            });
          }
          const cartridge = snapshot.cartridges.find(
            (c) => c.id === snapshot.activeCartridge,
          );
          const session = await voice.start({
            sdp: input.sdp,
            clientId: input.clientId,
            instructions:
              cartridge?.instructions ||
              "Be a warm, curious desk companion. Keep replies short.",
          });
          if (input.cartridgeContext !== cartridgeContext) {
            await voice.stop(session.id);
            return json(res, 409, {
              error: "Cartridge changed. Tap to talk again.",
            });
          }
          return json(res, 201, session);
        }
        if (typeof input.id !== "string")
          return json(res, 400, { error: "A session ID is required." });
        if (url.pathname === "/api/voice/heartbeat") {
          if (
            typeof input.inputActive !== "boolean" ||
            typeof input.outputActive !== "boolean"
          )
            return json(res, 400, {
              error: "Audio activity flags are required.",
            });
          return json(
            res,
            200,
            voice.heartbeat({
              id: input.id,
              inputActive: input.inputActive,
              outputActive: input.outputActive,
              diagnostics: input.diagnostics,
            }),
          );
        }
        if (url.pathname === "/api/voice/stop") {
          await voice.stop(input.id);
          return json(res, 200, voice.status());
        }
      }
      return json(res, 404, { error: "Voice route not found." });
    }
    if (req.method === "GET" && url.pathname === "/api/state")
      return json(res, 200, voiceSnapshot(robot.snapshot()));
    if (req.method === "GET" && url.pathname === "/api/events") {
      res.writeHead(200, {
        "Content-Type": "text/event-stream",
        "Cache-Control": "no-cache, no-transform",
        Connection: "keep-alive",
        "X-Accel-Buffering": "no",
      });
      res.write("retry: 1500\n\n");
      const send = (snapshot: Snapshot) => {
        if (res.writableLength > 1_000_000) return res.end();
        res.write(`data: ${JSON.stringify(voiceSnapshot(snapshot))}\n\n`);
      };
      send(robot.snapshot());
      robot.on("snapshot", send);
      const heartbeat = setInterval(() => res.write(": heartbeat\n\n"), 15000);
      res.on("close", () => {
        clearInterval(heartbeat);
        robot.off("snapshot", send);
      });
      return;
    }
    if (req.method === "GET" && url.pathname === "/api/camera.svg") {
      const frame = robot.hardware.frame();
      res.writeHead(200, {
        "Content-Type": frame.contentType,
        "Cache-Control": "no-store",
        "Content-Security-Policy":
          "default-src 'none'; style-src 'unsafe-inline'; sandbox",
      });
      return res.end(frame.data);
    }
    if (
      req.method === "POST" ||
      req.method === "PATCH" ||
      req.method === "DELETE"
    ) {
      // Browser requests must originate from the same control app. The core remains loopback-only.
      const origin = req.headers.origin;
      const forwarded = req.headers["x-forwarded-host"];
      const expectedHost =
        typeof forwarded === "string" ? forwarded : req.headers.host;
      if (origin && new URL(origin).host !== expectedHost)
        return json(res, 403, {
          error: "Cross-origin control requests are not allowed.",
        });
      if (req.method === "POST" && url.pathname === "/api/command") {
        const command = object(await body(req));
        if (
          (command.type === "focus" || command.type === "music") &&
          (command.cartridgeContext !== undefined ||
            process.env.ROBOT_NFC_DEVICE_ID?.trim()) &&
          command.cartridgeContext !== cartridgeContext
        )
          return json(res, 409, { error: "Cartridge changed. Try again." });
        const snapshot = station.command(command);
        if (
          (command.type === "mute" && command.muted === true) ||
          (command.type === "hub" && command.connected === false)
        )
          void voice?.stop().catch(() => {});
        return json(res, 200, voiceSnapshot(snapshot));
      }
      if (req.method === "POST" && url.pathname === "/api/cartridges")
        return json(res, 200, voiceSnapshot(station.save(await body(req))));
      if (req.method === "PATCH" && url.pathname === "/api/settings")
        return json(
          res,
          200,
          voiceSnapshot(robot.saveSettings(await body(req))),
        );
      if (
        req.method === "DELETE" &&
        url.pathname.startsWith("/api/cartridges/")
      )
        return json(
          res,
          200,
          voiceSnapshot(
            robot.deleteCartridge(
              decodeURIComponent(url.pathname.slice("/api/cartridges/".length)),
            ),
          ),
        );
    }
    json(res, 404, { error: "Route not found." });
  } catch (error) {
    if (!res.headersSent)
      json(
        res,
        error instanceof VoiceError || error instanceof MemoryError
          ? error.status
          : 400,
        {
          error: error instanceof Error ? error.message : "Invalid request.",
        },
      );
    else res.end();
  }
});
const port = Number(process.env.CORE_PORT ?? 4100);
if (!Number.isInteger(port) || port < 1 || port > 65535)
  throw new Error("CORE_PORT must be a valid TCP port.");
server.listen(port, "127.0.0.1", () =>
  console.log(`Robot simulator core listening on 127.0.0.1:${port}`),
);
let stopping = false;
async function stop() {
  if (stopping) return;
  stopping = true;
  station.close();
  const force = setTimeout(() => process.exit(1), 55000);
  force.unref();
  await voice?.shutdown().catch(() => {});
  robot.close();
  memory?.close();
  server.closeAllConnections();
  server.close(() => process.exit(0));
  setTimeout(() => process.exit(0), 1000).unref();
}
process.on("SIGINT", stop);
process.on("SIGTERM", stop);
