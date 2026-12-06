import { createHmac, randomBytes, timingSafeEqual } from "node:crypto";

// Cookies share a host across ports. The isolated sensor lab must not replace
// the running face's pairing cookie at 127.0.0.1:3000.
export const ACCESS_COOKIE =
  process.env.ROBOT_YOGA_LAB === "1"
    ? "robot_yoga_session"
    : "robot_local_session";
export const ACCESS_SECONDS = 12 * 60 * 60;
const state = globalThis as typeof globalThis & {
  robotRevokedSessions?: Set<string>;
  robotSigningGeneration?: string;
};
const revoked = (state.robotRevokedSessions ??= new Set<string>());
// A restarted web process must not resurrect cookies revoked in its predecessor.
const generation = (state.robotSigningGeneration ??=
  randomBytes(32).toString("base64url"));

export function localAccessRequired() {
  return Boolean(process.env.ROBOT_LOCAL_TOKEN);
}
export function sameSecret(a: unknown, b: string) {
  if (typeof a !== "string" || !b) return false;
  const left = Buffer.from(a);
  const right = Buffer.from(b);
  return left.length === right.length && timingSafeEqual(left, right);
}
export function safeLocalRequest(
  host: string | null,
  origin: string | null,
  site: string | null,
  mutation = false,
) {
  try {
    const target = new URL(`http://${host}`);
    if (!["localhost", "127.0.0.1", "[::1]"].includes(target.hostname))
      return false;
    if ((target.port || "80") !== (process.env.PORT || "3000")) return false;
    if (site === "cross-site") return false;
    if (origin && new URL(origin).origin !== target.origin) return false;
    return !mutation || Boolean(origin);
  } catch {
    return false;
  }
}
function sign(value: string) {
  return createHmac("sha256", process.env.ROBOT_LOCAL_TOKEN || "disabled")
    .update(`${generation}.${value}`)
    .digest("base64url");
}
export function issueAccess(
  nonce = randomBytes(24).toString("base64url"),
  now = Date.now(),
) {
  const value = `${nonce}.${Math.floor(now / 1000) + ACCESS_SECONDS}`;
  return `${value}.${sign(value)}`;
}
export function readAccess(cookie: string | undefined, now = Date.now()) {
  if (!localAccessRequired() || !cookie || cookie.length > 256) return null;
  const [nonce, expiry, signature, extra] = cookie.split(".");
  if (
    extra ||
    !/^[A-Za-z0-9_-]{32}$/.test(nonce || "") ||
    !/^\d{10,12}$/.test(expiry || "")
  )
    return null;
  if (!sameSecret(signature, sign(`${nonce}.${expiry}`)) || revoked.has(nonce))
    return null;
  const remaining = Number(expiry) * 1000 - now;
  return remaining > 0 && remaining <= ACCESS_SECONDS * 1000 + 1000
    ? { nonce, expiry: Number(expiry) * 1000 }
    : null;
}
export function revokeAccess(cookie: string | undefined) {
  const session = readAccess(cookie);
  if (session) revoked.add(session.nonce);
}
