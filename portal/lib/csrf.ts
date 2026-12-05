import { NextRequest, NextResponse } from "next/server";

export function rejectCrossOrigin(request: NextRequest): NextResponse | null {
  const origin = request.headers.get("origin");
  const host = request.headers.get("host");
  if (origin && host && new URL(origin).host !== host) {
    return NextResponse.json(
      { error: { type: "csrf_rejected", message: "Cross-origin requests are not allowed." } },
      { status: 403 },
    );
  }
  return null;
}
