import { NextRequest, NextResponse } from "next/server";
import { ACCESS_COOKIE } from "../../../lib/local-access";
import { authorizeYogaRequest } from "../../../lib/yoga-access";
import { isYogaColour, yogaLighting } from "../../../lib/yoga-lighting";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";
const reply = (value: object, status = 200) =>
  NextResponse.json(value, {
    status,
    headers: {
      "Cache-Control": "no-store, private",
      Vary: "Cookie, Origin",
      "X-Content-Type-Options": "nosniff",
    },
  });
export async function GET(request: NextRequest) {
  const cookie = request.cookies.get(ACCESS_COOKIE)?.value;
  const access = authorizeYogaRequest(request.headers, cookie);
  if (!access.ok) return reply({ error: access.error }, access.status);
  try {
    return reply(yogaLighting.get(cookie!));
  } catch {
    return reply(
      { error: "This light test belongs to another paired page." },
      409,
    );
  }
}
export async function POST(request: NextRequest) {
  const cookie = request.cookies.get(ACCESS_COOKIE)?.value;
  const access = authorizeYogaRequest(request.headers, cookie, true);
  if (!access.ok) return reply({ error: access.error }, access.status);
  if (request.headers.get("content-type") !== "application/json")
    return reply({ error: "JSON required." }, 415);
  const reader = request.body?.getReader();
  if (!reader) return reply({ error: "Action required." }, 400);
  const chunks: Uint8Array[] = [];
  let size = 0;
  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    size += value.byteLength;
    if (size > 128) {
      await reader.cancel();
      return reply({ error: "Action too large." }, 413);
    }
    chunks.push(value);
  }
  let body;
  try {
    body = JSON.parse(Buffer.concat(chunks).toString("utf8"));
  } catch {
    return reply({ error: "Invalid action." }, 400);
  }
  if (
    !body ||
    !["start", "stop", "colour"].includes(body.action) ||
    (body.action === "colour" && !isYogaColour(body.colour))
  )
    return reply({ error: "Unknown action or colour." }, 400);
  try {
    return reply(
      body.action === "start"
        ? yogaLighting.start(cookie!)
        : body.action === "stop"
          ? yogaLighting.stop(cookie!)
          : await yogaLighting.colour(cookie!, body.colour),
    );
  } catch (error) {
    return reply(
      {
        error:
          error instanceof Error ? error.message : "Light test unavailable.",
      },
      409,
    );
  }
}
