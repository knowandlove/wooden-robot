import { existsSync, readFileSync } from "node:fs";
import { parseEnv } from "node:util";
import { localAccessRequired, safeLocalRequest } from "./local-access";

export interface RequestAccess {
  mode: "local" | "tailscale";
  audience: string;
  secure: boolean;
}

/** Read only the explicitly configured private file; never trust forwarded hosts. */
export function requestAccess(
  headers: Headers,
  mutation = false,
): RequestAccess | null {
  const host = headers.get("host");
  const origin = headers.get("origin");
  const site = headers.get("sec-fetch-site");
  if (safeLocalRequest(host, origin, site, mutation))
    return { mode: "local", audience: "local", secure: false };
  if (!localAccessRequired()) return null;
  // The managed launcher sets this only after forcing Next's actual listener to
  // 127.0.0.1. Direct next start or a broadened HOST cannot enable proxy trust.
  if (
    process.env.ROBOT_LOOPBACK_BOUND !== "1" ||
    process.env.HOST !== "127.0.0.1"
  )
    return null;
  const file = process.env.ROBOT_REMOTE_ACCESS_FILE;
  if (!file || !existsSync(file)) return null;
  try {
    const env = parseEnv(readFileSync(file, "utf8"));
    const target = new URL(env.ROBOT_REMOTE_ORIGIN || "");
    const owner = env.ROBOT_REMOTE_OWNER_LOGIN;
    if (
      target.protocol !== "https:" ||
      target.port ||
      target.username ||
      target.password ||
      target.pathname !== "/" ||
      target.search ||
      target.hash ||
      target.origin !== env.ROBOT_REMOTE_ORIGIN ||
      !/^[a-z0-9-]+\.[a-z0-9-]+\.ts\.net$/.test(target.hostname) ||
      !owner ||
      !/^[^\s,*]{1,254}$/.test(owner) ||
      host !== target.host ||
      site === "cross-site" ||
      (origin && origin !== target.origin) ||
      (mutation && !origin) ||
      headers.get("tailscale-user-login") !== owner
    )
      return null;
    // Serve strips spoofed identity headers and adds its authenticated identity.
    // Next MUST remain loopback-only so LAN clients cannot bypass that proxy.
    return {
      mode: "tailscale",
      audience: `${target.origin}|${owner}`,
      secure: true,
    };
  } catch {
    return null;
  }
}
