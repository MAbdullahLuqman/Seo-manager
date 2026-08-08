import { NextResponse } from "next/server";
import { getBearerToken } from "@/lib/http";
import { getFirebaseAdminAuth, getFirebaseAdminDb } from "@/lib/firebase/admin";

export async function POST(request: Request) {
  const firebaseToken = getBearerToken(request);

  if (!firebaseToken) {
    return NextResponse.json({ error: "Missing Firebase ID token." }, { status: 401 });
  }

  try {
    const decoded = await getFirebaseAdminAuth().verifyIdToken(firebaseToken);
    const db = getFirebaseAdminDb();
    const now = new Date().toISOString();
    const orgId = `org_${decoded.uid}`;

    await Promise.all([
      db
        .collection("users")
        .doc(decoded.uid)
        .set(
          {
            createdAt: now,
            displayName: decoded["name"] ?? null,
            email: decoded.email ?? null,
            lastLoginAt: now,
            organizationId: orgId,
            photoURL: decoded["picture"] ?? null,
            role: "ADMIN",
            uid: decoded.uid,
            updatedAt: now,
          },
          { merge: true },
        ),
      db
        .collection("organizations")
        .doc(orgId)
        .set(
          {
            createdAt: now,
            name: decoded.email ? `${decoded.email.split("@")[0]}'s workspace` : "SEO Workspace",
            ownerUid: decoded.uid,
            updatedAt: now,
          },
          { merge: true },
        ),
    ]);

    return NextResponse.json({ organizationId: orgId, uid: decoded.uid });
  } catch (error) {
    return NextResponse.json(
      { error: error instanceof Error ? error.message : "Unable to create onboarding session." },
      { status: 500 },
    );
  }
}
