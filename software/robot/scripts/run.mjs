import { spawn } from "node:child_process";
import { fileURLToPath } from "node:url";
process.chdir(fileURLToPath(new URL("..", import.meta.url)));
const production = process.argv.includes("--production");
const port = process.env.PORT || "3000";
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
    process.env.HOST || "0.0.0.0",
    "--port",
    port,
  ],
]) {
  const child = spawn(
    process.execPath,
    ["--import", "./scripts/managed-child.mjs", ...args],
    {
      stdio: ["inherit", "inherit", "inherit", "ipc"],
      env: process.env,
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
