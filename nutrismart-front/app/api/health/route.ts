import { NextResponse } from "next/server";

export function GET(): NextResponse {
  return NextResponse.json(
    { estado: "ok" },
    { headers: { "Cache-Control": "no-store" } },
  );
}
