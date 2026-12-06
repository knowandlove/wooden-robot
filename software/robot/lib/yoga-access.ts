import { localAccessRequired, readAccess } from "./local-access";

export type YogaAccess =
  | { ok: true; session: { nonce: string; expiry: number } }
  | { ok: false; status: 401 | 403 | 503; error: string };

const loopbackAddresses = new Set(["127.0.0.1", "::1", "::ffff:127.0.0.1"]);

function directLocalBrowser(headers: Headers, mutation: boolean) {
  const port = process.env.PORT || "3000";
  if (!/^[1-9]\d{0,4}$/.test(port) || Number(port) > 65535) return false;
  const host = headers.get("host");
  const hosts = ["127.0.0.1", "localhost", "[::1]"].flatMap((name) =>
    port === "80" ? [name, `${name}:80`] : [`${name}:${port}`],
  );
  if (!host || !hosts.includes(host)) return false;
  // The diagnostic page uses same-origin fetch. Navigation, same-site requests
  // from another port, and requests without browser metadata are not readers.
  if (headers.get("sec-fetch-site") !== "same-origin") return false;
  const origin = headers.get("origin");
  if (mutation && !origin) return false;
  if (origin !== null && origin !== new URL(`http://${host}`).origin)
    return false;

  // Next adds these four headers even for a direct loopback browser. Serve
  // overwrites the source IP/protocol for proxied traffic, including tagged
  // clients without Tailscale identity headers. Never trust Host alone.
  for (const [rawName, value] of headers) {
    const name = rawName.toLowerCase().replaceAll("_", "-");
    if (name === "forwarded" || name.startsWith("tailscale-")) return false;
    if (!name.startsWith("x-forwarded-")) continue;
    if (name !== rawName) return false;
    switch (name) {
      case "x-forwarded-for":
        if (!loopbackAddresses.has(value)) return false;
        break;
      case "x-forwarded-host":
        if (value !== host) return false;
        break;
      case "x-forwarded-proto":
        if (value !== "http") return false;
        break;
      case "x-forwarded-port":
        if (value !== port) return false;
        break;
      default:
        return false;
    }
  }
  return true;
}

/** Local sensor access never inherits the simulator or remote-owner bypass. */
export function authorizeYogaRequest(
  headers: Headers,
  cookie: string | undefined,
  mutation = false,
  now = Date.now(),
): YogaAccess {
  if (!localAccessRequired())
    return {
      ok: false,
      status: 503,
      error: "Start the paired local robot app to use Yoga diagnostics.",
    };
  if (!directLocalBrowser(headers, mutation))
    return {
      ok: false,
      status: 403,
      error: "Yoga diagnostics are only available in the local paired browser.",
    };
  // On the phone/memory branch, readAccess defaults to the local audience;
  // a Tailscale owner cookie must never be substituted here.
  const session = readAccess(cookie, now);
  if (!session)
    return { ok: false, status: 401, error: "Local pairing required." };
  return { ok: true, session };
}
