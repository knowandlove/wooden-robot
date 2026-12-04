import {
  createServer,
  type IncomingMessage,
  type ServerResponse,
} from "node:http";
import { resolve } from "node:path";
import { Robot } from "./robot";
import { ConfigStore } from "./persistence";

const store = new ConfigStore(resolve(process.env.ROBOT_DATA_DIR ?? "data"));
const robot = new Robot(store.load(), (config) => store.save(config));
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
    if (size > 32768) throw new Error("Request is too large.");
    chunks.push(chunk);
  }
  return JSON.parse(Buffer.concat(chunks).toString());
}
const server = createServer(async (req, res) => {
  try {
    const url = new URL(req.url ?? "/", "http://localhost");
    if (req.method === "GET" && url.pathname === "/api/state")
      return json(res, 200, robot.snapshot());
    if (req.method === "GET" && url.pathname === "/api/events") {
      res.writeHead(200, {
        "Content-Type": "text/event-stream",
        "Cache-Control": "no-cache, no-transform",
        Connection: "keep-alive",
        "X-Accel-Buffering": "no",
      });
      res.write("retry: 1500\n\n");
      const send = (snapshot: unknown) => {
        if (res.writableLength > 1_000_000) return res.end();
        res.write(`data: ${JSON.stringify(snapshot)}\n\n`);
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
      if (req.method === "POST" && url.pathname === "/api/command")
        return json(res, 200, robot.command(await body(req)));
      if (req.method === "POST" && url.pathname === "/api/cartridges")
        return json(res, 200, robot.saveCartridge(await body(req)));
      if (req.method === "PATCH" && url.pathname === "/api/settings")
        return json(res, 200, robot.saveSettings(await body(req)));
      if (
        req.method === "DELETE" &&
        url.pathname.startsWith("/api/cartridges/")
      )
        return json(
          res,
          200,
          robot.deleteCartridge(
            decodeURIComponent(url.pathname.slice("/api/cartridges/".length)),
          ),
        );
    }
    json(res, 404, { error: "Route not found." });
  } catch (error) {
    if (!res.headersSent)
      json(res, 400, {
        error: error instanceof Error ? error.message : "Invalid request.",
      });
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
function stop() {
  if (stopping) return;
  stopping = true;
  robot.close();
  server.closeAllConnections();
  server.close(() => process.exit(0));
  setTimeout(() => process.exit(0), 1000).unref();
}
process.on("SIGINT", stop);
process.on("SIGTERM", stop);
