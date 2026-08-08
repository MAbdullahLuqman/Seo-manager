"use client";

import { useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import { CheckCircle2, Circle, Loader2, LogIn, Search, ShieldCheck, Sparkles } from "lucide-react";
import { GoogleAuthProvider, signInWithPopup } from "firebase/auth";
import { useAuth } from "@/context/auth";
import { createSearchConsoleProvider, firebaseAuth } from "@/lib/firebase/client";

interface SearchConsoleSite {
  siteUrl: string;
  permissionLevel: string;
}

interface ConnectResponse {
  sites: SearchConsoleSite[];
  connectedAt: string;
}

interface ApiErrorResponse {
  error?: string;
  detail?: string;
  activationUrl?: string;
}

type StepStatus = "todo" | "active" | "done";

function Step({ label, status }: { label: string; status: StepStatus }) {
  const Icon = status === "done" ? CheckCircle2 : Circle;

  return (
    <div
      className={`flex items-center gap-2 rounded-xl border px-3 py-2 text-sm ${
        status === "active"
          ? "border-primary bg-accent text-accent-foreground"
          : "border-border bg-card text-muted-foreground"
      }`}
    >
      <Icon className={`size-4 ${status === "done" ? "text-success" : ""}`} />
      {label}
    </div>
  );
}

async function parseApiError(response: Response): Promise<ApiErrorResponse> {
  return (
    ((await response.json().catch(() => null)) as ApiErrorResponse | null) ?? {
      error: await response.text(),
    }
  );
}

export function OnboardingClient() {
  const router = useRouter();
  const { user, loading, signInWithGoogle } = useAuth();
  const [sites, setSites] = useState<SearchConsoleSite[]>([]);
  const [selectedSite, setSelectedSite] = useState<SearchConsoleSite | null>(null);
  const [busy, setBusy] = useState<"login" | "workspace" | "gsc" | "property" | null>(null);
  const [message, setMessage] = useState("");
  const [activationUrl, setActivationUrl] = useState<string | null>(null);
  const [workspaceReady, setWorkspaceReady] = useState(false);

  const steps = useMemo(
    () =>
      [
        { label: "Sign in", status: user ? "done" : "active" },
        {
          label: "Create workspace",
          status: !user ? "todo" : workspaceReady ? "done" : "active",
        },
        {
          label: "Connect GSC",
          status: sites.length ? "done" : workspaceReady ? "active" : "todo",
        },
        {
          label: "Choose property",
          status: selectedSite ? "done" : sites.length ? "active" : "todo",
        },
      ] satisfies Array<{ label: string; status: StepStatus }>,
    [selectedSite, sites.length, user, workspaceReady],
  );

  useEffect(() => {
    if (!user || workspaceReady || busy === "workspace") return;

    let cancelled = false;
    setBusy("workspace");
    setMessage("");

    user
      .getIdToken()
      .then((token) =>
        fetch("/api/onboarding/session", {
          method: "POST",
          headers: {
            authorization: `Bearer ${token}`,
          },
        }),
      )
      .then(async (response) => {
        if (!response.ok) {
          const payload = await parseApiError(response);
          throw new Error(payload.error ?? "Unable to create workspace.");
        }
        if (!cancelled) setWorkspaceReady(true);
      })
      .catch((error) => {
        if (!cancelled)
          setMessage(error instanceof Error ? error.message : "Workspace setup failed.");
      })
      .finally(() => {
        if (!cancelled) setBusy(null);
      });

    return () => {
      cancelled = true;
    };
  }, [busy, user, workspaceReady]);

  async function handleSignIn() {
    setBusy("login");
    setMessage("");
    try {
      await signInWithGoogle();
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Google sign-in failed.");
    } finally {
      setBusy(null);
    }
  }

  async function handleConnectGsc() {
    setBusy("gsc");
    setMessage("");
    setActivationUrl(null);

    try {
      const result = await signInWithPopup(firebaseAuth, createSearchConsoleProvider());
      const credential = GoogleAuthProvider.credentialFromResult(result);
      const accessToken = credential?.accessToken;

      if (!accessToken) {
        throw new Error("Google did not return a Search Console access token.");
      }

      const idToken = await result.user.getIdToken();
      const response = await fetch("/api/google/search-console/connect", {
        method: "POST",
        headers: {
          authorization: `Bearer ${idToken}`,
          "content-type": "application/json",
        },
        body: JSON.stringify({ accessToken }),
      });

      if (!response.ok) {
        const payload = await parseApiError(response);
        setActivationUrl(payload.activationUrl ?? null);
        throw new Error(payload.error ?? "Search Console connection failed.");
      }

      const payload = (await response.json()) as ConnectResponse;
      setSites(payload.sites);
      setMessage(
        payload.sites.length
          ? "Search Console connected. Choose the property for this workspace."
          : "Connected, but this Google account has no verified Search Console properties.",
      );
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Search Console connection failed.");
    } finally {
      setBusy(null);
    }
  }

  async function handleSelectProperty(site: SearchConsoleSite) {
    if (!firebaseAuth.currentUser) return;

    setBusy("property");
    setMessage("");

    try {
      const idToken = await firebaseAuth.currentUser.getIdToken();
      const response = await fetch("/api/google/search-console/property", {
        method: "POST",
        headers: {
          authorization: `Bearer ${idToken}`,
          "content-type": "application/json",
        },
        body: JSON.stringify(site),
      });

      if (!response.ok) {
        const payload = await parseApiError(response);
        throw new Error(payload.error ?? "Unable to save selected property.");
      }

      setSelectedSite(site);
      setMessage("Property saved. Your dashboard is ready for imports.");
      router.push("/");
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Unable to save selected property.");
    } finally {
      setBusy(null);
    }
  }

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <header>
        <div className="flex items-center gap-2 text-sm font-semibold text-primary">
          <Sparkles className="size-4" />
          New workspace setup
        </div>
        <h1 className="mt-2 text-3xl font-semibold tracking-tight text-foreground">
          Connect your SEO data
        </h1>
        <p className="mt-2 max-w-2xl text-sm text-muted-foreground">
          Sign in, grant read-only Search Console access, and choose the property this dashboard
          should track.
        </p>
      </header>

      <div className="grid gap-2 sm:grid-cols-4">
        {steps.map((step) => (
          <Step key={step.label} label={step.label} status={step.status} />
        ))}
      </div>

      <section className="rounded-2xl border border-border bg-card p-5 shadow-soft">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <h2 className="text-base font-semibold text-foreground">Account</h2>
            <p className="mt-1 text-sm text-muted-foreground">
              {user?.email ??
                "Use the Google account that owns or can access your Search Console property."}
            </p>
          </div>
          <button
            onClick={handleSignIn}
            disabled={loading || Boolean(user) || busy === "login"}
            className="inline-flex h-10 items-center justify-center gap-2 rounded-xl bg-primary px-4 text-sm font-semibold text-primary-foreground transition-colors hover:bg-primary/90 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {busy === "login" ? (
              <Loader2 className="size-4 animate-spin" />
            ) : (
              <LogIn className="size-4" />
            )}
            {user ? "Signed in" : "Continue with Google"}
          </button>
        </div>
      </section>

      <section className="rounded-2xl border border-border bg-card p-5 shadow-soft">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <h2 className="text-base font-semibold text-foreground">Search Console</h2>
            <p className="mt-1 text-sm text-muted-foreground">
              This asks Google for read-only Search Console access and lists verified properties.
            </p>
          </div>
          <button
            onClick={handleConnectGsc}
            disabled={!workspaceReady || busy === "gsc"}
            className="inline-flex h-10 items-center justify-center gap-2 rounded-xl bg-primary px-4 text-sm font-semibold text-primary-foreground transition-colors hover:bg-primary/90 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {busy === "gsc" ? (
              <Loader2 className="size-4 animate-spin" />
            ) : (
              <ShieldCheck className="size-4" />
            )}
            Connect GSC
          </button>
        </div>

        {activationUrl && (
          <a
            href={activationUrl}
            target="_blank"
            rel="noreferrer"
            className="mt-4 inline-flex h-9 items-center justify-center rounded-xl bg-secondary px-3 text-sm font-semibold text-foreground transition-colors hover:bg-secondary/80"
          >
            Enable Search Console API
          </a>
        )}
      </section>

      {sites.length > 0 && (
        <section className="rounded-2xl border border-border bg-card p-5 shadow-soft">
          <div className="flex items-center gap-2">
            <Search className="size-4 text-primary" />
            <h2 className="text-base font-semibold text-foreground">Choose property</h2>
          </div>
          <div className="mt-4 overflow-hidden rounded-xl border border-border">
            {sites.map((site) => (
              <button
                key={site.siteUrl}
                onClick={() => handleSelectProperty(site)}
                disabled={busy === "property"}
                className="flex w-full flex-wrap items-center justify-between gap-2 border-b border-border px-3 py-3 text-left text-sm transition-colors last:border-0 hover:bg-secondary disabled:cursor-not-allowed disabled:opacity-60"
              >
                <span className="font-medium text-foreground">{site.siteUrl}</span>
                <span className="rounded-lg bg-secondary px-2 py-1 font-mono text-xs text-muted-foreground">
                  {site.permissionLevel}
                </span>
              </button>
            ))}
          </div>
        </section>
      )}

      {message && (
        <div className="rounded-2xl border border-border bg-secondary/60 p-4 text-sm text-muted-foreground">
          {message}
        </div>
      )}
    </div>
  );
}
