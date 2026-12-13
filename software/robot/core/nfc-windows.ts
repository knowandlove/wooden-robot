import { spawn } from "node:child_process";
import type { EventEmitter } from "node:events";
import { win32 } from "node:path";
import type { Readable, Writable } from "node:stream";
import { Pn532Reader } from "./pn532";
import type { TagEvent } from "./tag-presence";

type Status = "connecting" | "online" | "offline";
type Bridge = EventEmitter & {
  stdin: Writable;
  stdout: Readable;
  kill(): boolean;
};
type Runtime = {
  platform: string;
  launch(): Bridge;
  startupMs: number;
  retryMs: number;
  pollMs: number;
};

// The Windows child uses only its built-in modules. No profile, inherited
// credentials, device supplied script text, policy changes or port probing.
// The same exclusive handle survives from the second ID check until teardown.
const bridgeScript = String.raw`
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
function Send-Map {
  $items = @(Get-PnpDevice -PresentOnly -Class Ports | ForEach-Object {
    $key = 'Registry::HKEY_LOCAL_MACHINE\SYSTEM\CurrentControlSet\Enum\' + $_.InstanceId + '\Device Parameters'
    $name = Get-ItemPropertyValue -LiteralPath $key -Name PortName
    [pscustomobject]@{id=$_.InstanceId; port=$name; ok=($_.Status -eq 'OK')}
  })
  if ($items.Count -gt 64) { throw 'ports' }
  [Console]::WriteLine((ConvertTo-Json -InputObject $items -Compress))
}
$port = $null
try {
  if ([Console]::ReadLine() -cne 'MAP') { throw 'protocol' }
  Send-Map
  $name = [Console]::ReadLine()
  if ($name -cnotmatch '^COM[1-9][0-9]{0,3}$') { throw 'port' }
  $port = [System.IO.Ports.SerialPort]::new($name,115200,[System.IO.Ports.Parity]::None,8,[System.IO.Ports.StopBits]::One)
  $port.ReadTimeout = 500
  $port.WriteTimeout = 300
  $port.Open()
  Send-Map
  if ([Console]::ReadLine() -cne 'DRAIN') { throw 'protocol' }
  $port.DiscardInBuffer()
  [Console]::WriteLine('OK')
  $buffer = [byte[]]::new(512)
  while ($null -ne ($cmd = [Console]::ReadLine())) {
    if ($cmd -ceq 'R') {
      $n = $port.Read($buffer,0,$buffer.Length)
      if ($n -lt 1) { throw 'read' }
      [Console]::WriteLine([Convert]::ToBase64String($buffer,0,$n))
    } elseif ($cmd -cmatch '^W [a-zA-Z0-9+/=]{4,684}$') {
      $bytes = [Convert]::FromBase64String($cmd.Substring(2))
      $port.Write($bytes,0,$bytes.Length)
      [Console]::WriteLine('OK')
    } else { throw 'protocol' }
  }
} finally {
  if ($null -ne $port) { $port.Dispose() }
}
`;

function launch(): Bridge {
  const root = process.env.SystemRoot || "C:\\Windows";
  const system = win32.join(root, "System32");
  const shell = win32.join(system, "WindowsPowerShell", "v1.0");
  return spawn(
    win32.join(shell, "powershell.exe"),
    ["-NoLogo", "-NoProfile", "-NonInteractive", "-Command", bridgeScript],
    {
      cwd: system,
      stdio: ["pipe", "pipe", "ignore"],
      windowsHide: true,
      shell: false,
      env: {
        NODE_ENV: "production",
        SystemRoot: root,
        WINDIR: root,
        PATH: [system, root, shell].join(";"),
        PSModulePath: win32.join(shell, "Modules"),
      },
    },
  );
}

// A location-generated suffix contains ampersands and isn't a stable serial.
// Fail closed even if one of two CP210x devices has the configured ID.
const readerId = /^USB\\VID_10C4&PID_EA60\\[a-z0-9][a-z0-9._-]{0,127}$/i;
function check(condition: boolean): asserts condition {
  if (!condition) throw new Error("NFC unavailable");
}
function selectPort(raw: string, id: string): string {
  const rows: unknown = JSON.parse(raw);
  check(Array.isArray(rows) && rows.length > 0 && rows.length <= 64);
  check(
    rows.every(
      (row) => typeof row?.id === "string" && typeof row.port === "string",
    ),
  );
  const readers = rows.filter((row) =>
    /^USB\\VID_10C4&PID_EA60[\\&]/i.test(row.id),
  );
  check(readers.length === 1);
  const entry = readers[0];
  check(entry.ok === true && entry.id.toUpperCase() === id);
  const name = entry.port.toUpperCase();
  check(/^COM[1-9][0-9]{0,3}$/.test(name));
  check(rows.filter((row) => row.port.toUpperCase() === name).length === 1);
  return name;
}

const windows: Runtime = {
  platform: process.platform,
  launch,
  startupMs: 12_000,
  retryMs: 2_000,
  pollMs: 180,
};

export function startWindowsNfc(
  deviceId: string,
  onTag: (event: TagEvent) => void,
  onStatus: (state: Status) => void,
  confirmSlot: (linkable: boolean) => void,
  runtime: Runtime = windows,
): () => void {
  if (runtime.platform !== "win32" || !readerId.test(deviceId)) {
    onStatus("offline");
    return () => {};
  }
  const id = deviceId.toUpperCase();
  let stopped = false;
  let retry: ReturnType<typeof setTimeout> | undefined;
  let cancel: (() => void) | undefined;
  let delay = runtime.retryMs;

  function later() {
    if (stopped) return;
    retry = setTimeout(attempt, delay);
    delay = Math.min(delay * 2, 30_000);
  }

  function attempt() {
    if (stopped) return;
    onStatus("connecting");
    if (stopped) return;
    let child: Bridge;
    try {
      child = runtime.launch();
    } catch {
      onStatus("offline");
      return later();
    }
    let closed = false;
    let ready = false;
    let line = "";
    let pending: ((s: string | null) => void) | undefined;
    let timer = setTimeout(end, runtime.startupMs);
    // The server clears active modes on offline. Reconfirm even the same UID.
    const reader = new Pn532Reader((event) => {
      if (!closed && ready) onTag(event);
    });

    function end() {
      if (closed) return;
      closed = true;
      clearTimeout(timer);
      reader.disconnect();
      pending?.(null);
      child.kill();
      onStatus("offline");
    }
    cancel = end;
    // Never spawn a replacement until the previous process and pipes close.
    child.once("close", () => {
      end();
      later();
    });
    child.once("exit", end);
    child.on("error", end);
    child.stdin.on("error", end);
    child.stdout.on("error", end);
    child.stdout.once("end", end);
    child.stdout.on("data", (buf: Buffer) => {
      const limit = ready ? 700 : 16_384;
      if (!pending || buf.length + line.length > limit) return end();
      line += buf.toString("utf8");
      if (!line.includes("\n")) return;
      if (line.indexOf("\n") !== line.length - 1) return end();
      const response = line.replace(/\r?\n$/, "");
      line = "";
      pending(response);
    });

    function send(cmd: string, signal?: AbortSignal): Promise<string> {
      return new Promise((resolve, reject) => {
        check(!pending && !closed && !signal?.aborted);
        pending = (value) => {
          signal?.removeEventListener("abort", end);
          pending = undefined;
          if (value === null) reject(new Error("NFC unavailable"));
          else resolve(value);
        };
        signal?.addEventListener("abort", end, { once: true });
        child.stdin.write(cmd + "\n");
      });
    }

    async function poll() {
      await reader.poll();
      if (!closed) confirmSlot(reader.linkable);
      if (!closed)
        timer = setTimeout(() => void poll().catch(end), runtime.pollMs);
    }

    async function open() {
      const port = selectPort(await send("MAP"), id);
      check(selectPort(await send(port), id) === port);
      check((await send("DRAIN")) === "OK");
      clearTimeout(timer);
      check(!closed);
      await reader.connect({
        async write(bytes, signal) {
          const payload = Buffer.from(bytes).toString("base64");
          check((await send("W " + payload, signal)) === "OK");
        },
        async read(signal) {
          const raw = await send("R", signal);
          const bytes = Buffer.from(raw, "base64");
          check(
            bytes.length > 0 &&
              bytes.length <= 512 &&
              bytes.toString("base64") === raw,
          );
          return Uint8Array.from(bytes);
        },
      });
      if (closed) return;
      ready = true;
      delay = runtime.retryMs;
      onStatus("online");
      if (!closed) await poll();
    }
    void open().catch(end);
  }

  attempt();
  return () => {
    stopped = true;
    clearTimeout(retry);
    cancel?.();
  };
}
