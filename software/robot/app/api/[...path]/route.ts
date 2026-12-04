import { NextRequest } from "next/server";
import {
  ACCESS_COOKIE,
  localAccessRequired,
  readAccess,
  safeLocalRequest,
} from "../../../lib/local-access";
export const runtime = "nodejs";
export const dynamic = "force-dynamic";

async function proxy(request: NextRequest) {
  const authenticatedMode =
    localAccessRequired() && request.nextUrl.pathname !== "/api/health";
  const cookie = request.cookies.get(ACCESS_COOKIE)?.value;
  if (authenticatedMode) {
    if (
      !safeLocalRequest(
        request.headers.get("host"),
        request.headers.get("origin"),
        request.headers.get("sec-fetch-site"),
        request.method !== "GET",
      )
    )
      return Response.json(
        { error: "Only same-origin requests on this PC are allowed." },
        { status: 403 },
      );
    if (!readAccess(cookie))
      return Response.json(
        { error: "Local pairing required." },
        { status: 401 },
      );
  }
  const origin = request.headers.get("origin");
  if (request.method !== "GET" && origin) {
    try {
      if (new URL(origin).host !== request.headers.get("host"))
        return Response.json(
          { error: "Cross-origin commands are not permitted." },
          { status: 403 },
        );
    } catch {
      return Response.json({ error: "Invalid origin." }, { status: 403 });
    }
  }
  if (
    request.method !== "GET" &&
    request.method !== "DELETE" &&
    !request.headers.get("content-type")?.startsWith("application/json")
  )
    return Response.json({ error: "Commands require JSON." }, { status: 415 });
  const port = process.env.CORE_PORT || "4100";
  if (!/^\d{1,5}$/.test(port))
    return Response.json({ error: "Invalid core port." }, { status: 503 });
  try {
    let payload: string | undefined;
    if (request.method !== "GET" && request.body) {
      const reader = request.body.getReader();
      const parts: Uint8Array[] = [];
      let size = 0;
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        size += value.byteLength;
        if (size > 65536) {
          await reader.cancel();
          return Response.json(
            { error: "Request too large." },
            { status: 413 },
          );
        }
        parts.push(value);
      }
      payload = Buffer.concat(parts).toString("utf8");
    }
    if (authenticatedMode && !readAccess(cookie))
      return Response.json(
        { error: "Local pairing expired or revoked." },
        { status: 401 },
      );
    const controller = new AbortController();
    const abort = () => controller.abort();
    request.signal.addEventListener("abort", abort, { once: true });
    // Revoke already-open streams as well as future requests.
    const expiry = authenticatedMode
      ? setInterval(() => {
          if (!readAccess(cookie)) controller.abort();
        }, 1000)
      : undefined;
    const cleanup = () => {
      clearInterval(expiry);
      request.signal.removeEventListener("abort", abort);
    };
    controller.signal.addEventListener("abort", cleanup, { once: true });
    let response: Response;
    try {
      response = await fetch(
        `http://127.0.0.1:${port}${request.nextUrl.pathname}`,
        {
          method: request.method,
          headers: {
            "Content-Type": "application/json",
            ...(authenticatedMode
              ? { "x-robot-local-token": process.env.ROBOT_LOCAL_TOKEN! }
              : {}),
          },
          body: payload,
          signal: controller.signal,
          cache: "no-store",
        },
      );
    } catch (error) {
      cleanup();
      throw error;
    }
    const reader = response.body?.getReader();
    const stream = reader
      ? new ReadableStream({
          async pull(destination) {
            try {
              const { done, value } = await reader.read();
              if (done) {
                cleanup();
                destination.close();
              } else destination.enqueue(value);
            } catch (error) {
              cleanup();
              destination.error(error);
            }
          },
          async cancel() {
            cleanup();
            controller.abort();
            await reader.cancel().catch(() => {});
          },
        })
      : null;
    if (!stream) cleanup();
    return new Response(stream, {
      status: response.status,
      headers: {
        "Content-Type":
          response.headers.get("content-type") || "application/json",
        "Cache-Control": "no-store",
        "X-Accel-Buffering": "no",
      },
    });
  } catch {
    return Response.json(
      { error: "Robot core is unavailable. Reconnect and try again." },
      { status: 503 },
    );
  }
}
export { proxy as GET, proxy as POST, proxy as PATCH, proxy as DELETE };
