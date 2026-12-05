import { NextRequest, NextResponse } from "next/server";
import {
  ACCESS_COOKIE,
  ACCESS_SECONDS,
  issueAccess,
  localAccessRequired,
  readAccess,
  revokeAccess,
  sameSecret,
} from "../../../lib/local-access";
import { requestAccess } from "../../../lib/request-access";
export const runtime = "nodejs";
export const dynamic = "force-dynamic";
const options = {
  httpOnly: true,
  sameSite: "strict" as const,
  path: "/",
  maxAge: ACCESS_SECONDS,
};
function allowed(request: NextRequest, mutation = false) {
  return requestAccess(request.headers, mutation);
}
function reply(value: object, status = 200) {
  return NextResponse.json(value, {
    status,
    headers: { "Cache-Control": "no-store" },
  });
}
export async function GET(request: NextRequest) {
  const required = localAccessRequired();
  if (!required) return reply({ required: false, authenticated: true });
  const access = allowed(request);
  if (!access)
    return reply(
      {
        error:
          "Use the paired local browser or your approved Tailscale account.",
      },
      403,
    );
  const session = readAccess(
    request.cookies.get(ACCESS_COOKIE)?.value,
    Date.now(),
    access.audience,
  );
  const response = reply({
    required,
    authenticated: !required || Boolean(session),
    mode: access.mode,
  });
  if (session)
    response.cookies.set(
      ACCESS_COOKIE,
      issueAccess(session.nonce, Date.now(), access.audience),
      { ...options, secure: access.secure },
    );
  return response;
}
export async function POST(request: NextRequest) {
  const access = allowed(request, true);
  if (!access) return reply({ error: "Unexpected request origin." }, 403);
  if (!request.headers.get("content-type")?.startsWith("application/json"))
    return reply({ error: "JSON required." }, 415);
  const reader = request.body?.getReader();
  const parts: Uint8Array[] = [];
  let size = 0;
  if (reader)
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      size += value.byteLength;
      if (size > 512) {
        await reader.cancel();
        return reply({ error: "Request too large." }, 413);
      }
      parts.push(value);
    }
  const body = Buffer.concat(parts).toString("utf8");
  let input: { token?: unknown; signIn?: unknown };
  try {
    input = JSON.parse(body);
    if (!input || typeof input !== "object" || Array.isArray(input))
      throw new Error();
  } catch {
    return reply({ error: "Invalid request." }, 400);
  }
  if (
    access.mode === "tailscale"
      ? input.signIn !== true
      : !sameSecret(input.token, process.env.ROBOT_LOCAL_TOKEN || "")
  )
    return reply({ error: "Open the locally paired robot shortcut." }, 403);
  const response = reply({
    required: true,
    authenticated: true,
    mode: access.mode,
  });
  response.cookies.set(
    ACCESS_COOKIE,
    issueAccess(undefined, Date.now(), access.audience),
    { ...options, secure: access.secure },
  );
  return response;
}
export async function DELETE(request: NextRequest) {
  const access = allowed(request, true);
  if (!access) return reply({ error: "Unexpected request origin." }, 403);
  const cookie = request.cookies.get(ACCESS_COOKIE)?.value;
  if (!readAccess(cookie, Date.now(), access.audience))
    return reply({ error: "Local pairing required." }, 401);
  revokeAccess(cookie, access.audience);
  try {
    await fetch(
      `http://127.0.0.1:${process.env.CORE_PORT || "4100"}/api/voice/revoke`,
      {
        method: "POST",
        headers: { "x-robot-local-token": process.env.ROBOT_LOCAL_TOKEN || "" },
        signal: AbortSignal.timeout(12000),
      },
    );
  } catch {
    /* The heartbeat watchdog closes any session if the core is unavailable. */
  }
  const response = reply({
    required: true,
    authenticated: false,
    mode: access.mode,
  });
  response.cookies.set(ACCESS_COOKIE, "", {
    ...options,
    maxAge: 0,
    secure: access.secure,
  });
  return response;
}
