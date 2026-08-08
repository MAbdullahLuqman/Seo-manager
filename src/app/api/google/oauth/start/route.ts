import { NextResponse } from "next/server";

export async function GET() {
  const apiBase = process.env.NEXT_PUBLIC_SEO_API_BASE ?? "http://localhost:8000";

  return NextResponse.redirect(`${apiBase}/api/auth/google/login`);
}
