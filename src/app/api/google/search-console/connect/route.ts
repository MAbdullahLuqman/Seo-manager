import { NextResponse } from "next/server";
import { getBearerToken } from "@/lib/http";
import { getFirebaseAdminAuth, getFirebaseAdminDb } from "@/lib/firebase/admin";

interface ConnectRequestBody {
  accessToken?: unknown;
}

interface GoogleSitesResponse {
  siteEntry?: Array<{
    siteUrl?: string;
    permissionLevel?: string;
  }>;
}

interface GoogleApiErrorResponse {
  error?: {
    code?: number;
    message?: string;
    status?: string;
    details?: Array<{
      "@type"?: string;
      reason?: string;
      metadata?: {
        activationUrl?: string;
        serviceTitle?: string;
      };
    }>;
  };
}

export async function POST(request: Request) {
  const firebaseToken = getBearerToken(request);

  if (!firebaseToken) {
    return NextResponse.json({ error: "Missing Firebase ID token." }, { status: 401 });
  }

  const body = (await request.json()) as ConnectRequestBody;
  const accessToken = typeof body.accessToken === "string" ? body.accessToken : null;

  if (!accessToken) {
    return NextResponse.json({ error: "Missing Google access token." }, { status: 400 });
  }

  try {
    const decoded = await getFirebaseAdminAuth().verifyIdToken(firebaseToken);
    const sitesResponse = await fetch("https://www.googleapis.com/webmasters/v3/sites", {
      headers: {
        authorization: `Bearer ${accessToken}`,
      },
      cache: "no-store",
    });

    if (!sitesResponse.ok) {
      const googleError = (await sitesResponse
        .json()
        .catch(() => null)) as GoogleApiErrorResponse | null;
      const serviceDisabled = googleError?.error?.details?.find(
        (detail) => detail.reason === "SERVICE_DISABLED",
      );
      const activationUrl = serviceDisabled?.metadata?.activationUrl;

      return NextResponse.json(
        {
          error:
            googleError?.error?.status === "PERMISSION_DENIED"
              ? "Google Search Console API is disabled for this Google Cloud project."
              : "Search Console API request failed.",
          detail: googleError?.error?.message ?? "Google returned an error.",
          activationUrl,
        },
        { status: sitesResponse.status },
      );
    }

    const payload = (await sitesResponse.json()) as GoogleSitesResponse;
    const sites =
      payload.siteEntry?.map((site) => ({
        siteUrl: site.siteUrl ?? "",
        permissionLevel: site.permissionLevel ?? "unknown",
      })) ?? [];
    const connectedAt = new Date().toISOString();

    await getFirebaseAdminDb()
      .collection("users")
      .doc(decoded.uid)
      .collection("integrations")
      .doc("searchConsole")
      .set(
        {
          connectedAt,
          email: decoded.email ?? null,
          sites,
          scopes: ["https://www.googleapis.com/auth/webmasters.readonly"],
          status: "connected",
          updatedAt: connectedAt,
        },
        { merge: true },
      );

    return NextResponse.json({ sites, connectedAt });
  } catch (error) {
    return NextResponse.json(
      {
        error: error instanceof Error ? error.message : "Unable to connect Google Search Console.",
      },
      { status: 500 },
    );
  }
}
