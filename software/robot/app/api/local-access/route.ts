import { NextRequest, NextResponse } from "next/server";
import {
  ACCESS_COOKIE,
  ACCESS_SECONDS,
  issueAccess,
  localAccessRequired,
  readAccess,
  revokeAccess,
  safeLocalRequest,
  sameSecret,
} from "../../../lib/local-access";
export const runtime = "nodejs";
export const dynamic = "force-dynamic";
const options = {
  httpOnly: true,
  sameSite: "strict" as const,
  path: "/",
  maxAge: ACCESS_SECONDS,
};
function allowed(request: NextRequest, mutation = false) {
  return safeLocalRequest(
    request.headers.get("host"),
    request.headers.get("origin"),
    request.headers.get("sec-fetch-site"),
    mutation,
  );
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
  if (!allowed(request)) return reply({ error: "Local access only." }, 403);
  const session = readAccess(request.cookies.get(ACCESS_COOKIE)?.value);
  const response = reply({
    required,
    authenticated: !required || Boolean(session),
  });
  if (session)
    response.cookies.set(ACCESS_COOKIE, issueAccess(session.nonce), options);
  return response;
}
export async function POST(request: NextRequest) {
  if (!allowed(request, true))
    return reply({ error: "Unexpected request origin." }, 403);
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
  let token: unknown;
  try {
    token = JSON.parse(body).token;
  } catch {
    return reply({ error: "Invalid request." }, 400);
  }
  if (!sameSecret(token, process.env.ROBOT_LOCAL_TOKEN || ""))
    return reply({ error: "Open the locally paired robot shortcut." }, 403);
  const response = reply({ required: true, authenticated: true });
  response.cookies.set(ACCESS_COOKIE, issueAccess(), options);
  return response;
}
export async function DELETE(request: NextRequest) {
  if (!allowed(request, true))
    return reply({ error: "Unexpected request origin." }, 403);
  const cookie = request.cookies.get(ACCESS_COOKIE)?.value;
  if (!readAccess(cookie))
    return reply({ error: "Local pairing required." }, 401);
  revokeAccess(cookie);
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
  const response = reply({ required: true, authenticated: false });
  response.cookies.set(ACCESS_COOKIE, "", { ...options, maxAge: 0 });
  return response;
}
