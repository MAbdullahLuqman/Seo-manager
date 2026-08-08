import { NextResponse } from "next/server";
import { getBearerToken } from "@/lib/http";
import { getFirebaseAdminAuth, getFirebaseAdminDb } from "@/lib/firebase/admin";

interface PropertyRequestBody {
  siteUrl?: unknown;
  permissionLevel?: unknown;
}

export async function POST(request: Request) {
  const firebaseToken = getBearerToken(request);

  if (!firebaseToken) {
    return NextResponse.json({ error: "Missing Firebase ID token." }, { status: 401 });
  }

  const body = (await request.json()) as PropertyRequestBody;
  const siteUrl = typeof body.siteUrl === "string" ? body.siteUrl : null;
  const permissionLevel =
    typeof body.permissionLevel === "string" ? body.permissionLevel : "unknown";

  if (!siteUrl) {
    return NextResponse.json({ error: "Missing Search Console property." }, { status: 400 });
  }

  try {
    const decoded = await getFirebaseAdminAuth().verifyIdToken(firebaseToken);
    const now = new Date().toISOString();

    await getFirebaseAdminDb()
      .collection("users")
      .doc(decoded.uid)
      .collection("integrations")
      .doc("searchConsole")
      .set(
        {
          selectedProperty: {
            permissionLevel,
            siteUrl,
          },
          status: "property_selected",
          updatedAt: now,
        },
        { merge: true },
      );

    return NextResponse.json({ selectedProperty: { siteUrl, permissionLevel }, updatedAt: now });
  } catch (error) {
    return NextResponse.json(
      { error: error instanceof Error ? error.message : "Unable to save Search Console property." },
      { status: 500 },
    );
  }
}
