import { NextRequest } from "next/server";

async function proxy(request: NextRequest, context: {params: Promise<{path: string[]}>}) {
  const {path} = await context.params;
  if (path.some(part => !/^[a-zA-Z0-9_-]+$/.test(part))) {
    return Response.json({detail: "Invalid path"}, {status: 400});
  }
  const origin = process.env.API_INTERNAL_URL ?? "http://127.0.0.1:8100";
  const headers = new Headers();
  for (const name of ["authorization", "content-type"]) {
    const value = request.headers.get(name);
    if (value) headers.set(name, value);
  }
  const hasBody = !["GET", "HEAD"].includes(request.method);
  const body = hasBody ? await request.text() : undefined;
  if (body && body.length > 120000) return Response.json({detail: "Request too large"}, {status: 413});
  try {
    const target = await fetch(`${origin}/${path.join("/")}${request.nextUrl.search}`, {
      method: request.method, headers, body, cache: "no-store",
      signal: AbortSignal.timeout(25000), redirect: "error",
    });
    return new Response(target.body, {status: target.status, headers: {
      "Content-Type": target.headers.get("content-type") ?? "application/json",
      "Cache-Control": "no-store",
      ...(target.headers.has("Retry-After") ? {"Retry-After": target.headers.get("Retry-After")!} : {}),
    }});
  } catch {
    return Response.json({detail: "The API is unavailable. Try again shortly."}, {status: 502});
  }
}

export {proxy as GET, proxy as POST, proxy as PATCH, proxy as PUT};
