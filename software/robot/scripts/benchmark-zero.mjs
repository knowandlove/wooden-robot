#!/usr/bin/env node
// Both budgets against the already-running simulator; never starts a second core.
import { spawnSync } from "node:child_process";
import { fileURLToPath, pathToFileURL } from "node:url";
import { resolve } from "node:path";
const runner = fileURLToPath(new URL("./benchmark-pi.mjs", import.meta.url));
export function runBudgets(args, execute = spawnSync) {
  let failed = false;
  for (const memory of [512, 384]) {
    console.log(
      `\nWooden Robot: ${memory} MiB browser stress test (about 4¼ minutes).`,
    );
    const result = execute(
      process.execPath,
      [runner, "--memory-mib", String(memory), ...args],
      { stdio: "inherit" },
    );
    if (result.signal || result.status === 130 || result.status === 143)
      return 130;
    if (result.error) {
      console.error(result.error.message);
      return 1;
    }
    failed ||= result.status !== 0;
  }
  return failed ? 1 : 0;
}
if (
  process.argv[1] &&
  import.meta.url === pathToFileURL(resolve(process.argv[1])).href
)
  process.exitCode = runBudgets(process.argv.slice(2));
