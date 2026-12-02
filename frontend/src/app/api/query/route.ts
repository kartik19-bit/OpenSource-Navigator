import { NextRequest, NextResponse } from "next/server";

export const maxDuration = 60;
export const dynamic = "force-dynamic";

const BACKEND_URL = (process.env.BACKEND_URL || "http://localhost:8000").replace(/\/+$/, "");

export async function POST(request: NextRequest) {
  try {
    const body = await request.json();
    const { query, repo_name = null, top_k = 6, stream = true, chat_history = [] } = body;

    if (!query || typeof query !== "string" || !query.trim()) {
      return NextResponse.json(
        { error: "Query cannot be empty." },
        { status: 400 }
      );
    }

    if (stream) {
      // Forward to FastAPI streaming endpoint
      const upstream = await fetch(`${BACKEND_URL}/api/v1/query/stream`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ query: query.trim(), repo_name, top_k, chat_history }),
      });

      if (!upstream.ok) {
        const errText = await upstream.text();
        return NextResponse.json(
          { error: `Backend error (${upstream.status}): ${errText || upstream.statusText}` },
          { status: upstream.status }
        );
      }

      // Stream the SSE chunks directly through to the browser
      return new Response(upstream.body, {
        headers: {
          "Content-Type": "text/event-stream",
          "Cache-Control": "no-cache",
          "Connection": "keep-alive",
          "X-Accel-Buffering": "no",
        },
      });
    }

    // Fallback: non-streaming POST
    const start = performance.now();
    const res = await fetch(`${BACKEND_URL}/api/v1/query`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ query: query.trim(), repo_name, top_k }),
    });

    const elapsed = ((performance.now() - start) / 1000).toFixed(2);
    if (!res.ok) {
      const errText = await res.text();
      return NextResponse.json(
        { error: `Backend error (${res.status}): ${errText || res.statusText}` },
        { status: res.status }
      );
    }

    const data = await res.json();
    return NextResponse.json({
      ...data,
      latencySeconds: parseFloat(elapsed),
    });
  } catch (error: any) {
    console.error("API Proxy Error:", error);
    return NextResponse.json(
      {
        error: "Failed to connect to backend server. Make sure FastAPI/Docker is running at " + BACKEND_URL,
        details: error?.message || String(error),
      },
      { status: 502 }
    );
  }
}
