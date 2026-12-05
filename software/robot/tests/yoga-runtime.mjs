// Explicitly approved Windows-only smoke test. Actual readings are consumed and
// discarded locally. Output is limited to static capabilities/protocol health.
import { spawn } from "node:child_process";
import path from "node:path";
if (
  process.platform !== "win32" ||
  !process.argv.includes("--allow-local-script")
)
  throw new Error(
    "This hardware check needs Windows and explicit worker approval.",
  );
const child = spawn(
  path.join(
    process.env.SystemRoot,
    "System32",
    "WindowsPowerShell",
    "v1.0",
    "powershell.exe",
  ),
  [
    "-NoProfile",
    "-NonInteractive",
    "-ExecutionPolicy",
    "RemoteSigned",
    "-File",
    path.join(process.cwd(), "scripts", "yoga-observe.ps1"),
    "-ParentProcessId",
    String(process.pid),
    "-DurationSeconds",
    "5",
  ],
  {
    windowsHide: true,
    stdio: ["ignore", "pipe", "ignore"],
    env: {
      SystemRoot: process.env.SystemRoot,
      TEMP: process.env.TEMP,
      TMP: process.env.TMP,
    },
  },
);
let buffer = "",
  capabilities,
  valid = false,
  error = false;
const readHealth = { presence: false, accelerometer: false };
const timer = setTimeout(() => {
  error = true;
  child.kill();
}, 15000);
child.stdout.setEncoding("utf8");
child.stdout.on("data", (chunk) => {
  buffer += chunk;
  if (buffer.length > 32768) {
    error = true;
    child.kill();
    return;
  }
  let end;
  while ((end = buffer.indexOf("\n")) >= 0) {
    const line = buffer.slice(0, end);
    buffer = buffer.slice(end + 1);
    try {
      const frame = JSON.parse(line);
      if (frame.type === "capabilities") capabilities = frame;
      else if (frame.type === "snapshot") {
        valid =
          frame.version === 1 &&
          typeof frame.presence?.state === "string" &&
          Boolean(frame.accelerometer);
        for (const name of Object.keys(readHealth)) {
          if (
            frame[name] &&
            (frame[name].reason === null ||
              frame[name].reason === "stale-reading")
          )
            readHealth[name] = true;
        }
      } else error = true;
      // Never print, save, or retain the snapshot or any values from it.
    } catch {
      error = true;
    }
  }
});
child.on("error", () => {
  error = true;
});
await new Promise((resolve) => child.once("close", resolve));
clearTimeout(timer);
buffer = "";
console.log(
  JSON.stringify({ capabilities, protocolValid: valid && !error, readHealth }),
);
if (!valid || error) process.exitCode = 1;
