import { spawn } from "node:child_process";
import { fileURLToPath } from "node:url";
process.chdir(fileURLToPath(new URL("..", import.meta.url)));
const production = process.argv.includes("--production");
const port = process.env.PORT || "3000";
// Private owner/memory deployments cannot be widened by a HOST override.
const host =
  process.env.ROBOT_LOCAL_TOKEN ||
  process.env.ROBOT_REMOTE_ACCESS_FILE ||
  process.env.ROBOT_MEMORY_DB
    ? "127.0.0.1"
    : process.env.HOST || "0.0.0.0";
const children = [];
const closed = new Set();
let stopping = false;
function stop(code = 0) {
  if (stopping) return;
  stopping = true;
  for (const child of children) {
    if (closed.has(child)) continue;
    // Windows cannot deliver SIGTERM. IPC lets each server close cleanly.
    if (child.connected) child.send({ type: "shutdown" }, () => {});
    else child.kill("SIGTERM");
  }
  const timer = setTimeout(
    () => {
      for (const child of children) child.kill("SIGKILL");
      process.exit(code);
    },
    process.env.ROBOT_LOCAL_TOKEN ? 63000 : 4000,
  );
  timer.unref();
  Promise.all(
    children.map((child) =>
      closed.has(child)
        ? Promise.resolve()
        : new Promise((resolve) => child.once("close", resolve)),
    ),
  ).then(() => process.exit(code));
}
for (const args of [
  ["--import", "tsx", "core/server.ts"],
  [
    "node_modules/next/dist/bin/next",
    production ? "start" : "dev",
    "--hostname",
    host,
    "--port",
    port,
  ],
]) {
  const child = spawn(
    process.execPath,
    ["--import", "./scripts/managed-child.mjs", ...args],
    {
      stdio: ["inherit", "inherit", "inherit", "ipc"],
      env: {
        ...process.env,
        HOST: host,
        ROBOT_LOOPBACK_BOUND: host === "127.0.0.1" ? "1" : "",
      },
      windowsHide: true,
    },
  );
  children.push(child);
  child.on("error", (error) => {
    console.error(error.message);
    stop(1);
  });
  child.on("close", (code) => {
    closed.add(child);
    if (!stopping) stop(code || 1);
  });
}
process.on("SIGINT", () => stop());
process.on("SIGTERM", () => stop());
process.on("message", (message) => {
  if (message?.type === "shutdown") stop();
});
if (process.channel) process.on("disconnect", () => stop());
