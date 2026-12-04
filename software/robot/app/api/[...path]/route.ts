import { NextRequest } from "next/server";
export const runtime = "nodejs";
export const dynamic = "force-dynamic";

async function proxy(request: NextRequest) {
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
    const response = await fetch(
      `http://127.0.0.1:${port}${request.nextUrl.pathname}`,
      {
        method: request.method,
        headers: { "Content-Type": "application/json" },
        body: request.method === "GET" ? undefined : await request.text(),
        signal: request.signal,
        cache: "no-store",
      },
    );
    return new Response(response.body, {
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
