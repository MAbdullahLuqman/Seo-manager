"use client";

import { useMemo, useState } from "react";
import { CheckCircle2, Loader2, Search, ShieldCheck } from "lucide-react";
import { useAuth } from "@/context/auth";

export function SearchConsoleConnect() {
  const { user, loading, signInWithGoogle } = useAuth();
  const [status, setStatus] = useState<"idle" | "connecting" | "connected" | "error">("idle");
  const [message, setMessage] = useState<string>("");
  const connectedByCallback = useMemo(() => {
    if (typeof window === "undefined") {
      return false;
    }

    return new URLSearchParams(window.location.search).get("google_oauth") === "connected";
  }, []);

  async function handleLogin() {
    setStatus("connecting");
    setMessage("");
    try {
      await signInWithGoogle();
      setStatus("idle");
    } catch (error) {
      setStatus("error");
      setMessage(error instanceof Error ? error.message : "Google sign-in failed.");
    }
  }

  async function handleConnect() {
    setStatus("connecting");
    window.location.href = "/api/google/oauth/start";
  }

  return (
    <section className="rounded-2xl border border-border bg-card p-5 shadow-soft">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <Search className="size-4 text-primary" />
            <h2 className="text-base font-semibold text-foreground">Google Search Console</h2>
          </div>
          <p className="mt-1 text-sm text-muted-foreground">
            Grant read-only Search Console and GA4 access through the backend OAuth engine.
          </p>
        </div>
        {(status === "connected" || connectedByCallback) && (
          <span className="inline-flex items-center gap-1.5 rounded-full bg-success-soft px-2.5 py-1 text-xs font-semibold text-success">
            <CheckCircle2 className="size-3.5" />
            Connected
          </span>
        )}
      </div>

      <div className="mt-5 flex flex-wrap gap-2">
        {!user && (
          <button
            onClick={handleLogin}
            disabled={loading || status === "connecting"}
            className="inline-flex h-10 items-center justify-center gap-2 rounded-xl border border-border bg-background px-4 text-sm font-semibold text-foreground transition-colors hover:bg-secondary disabled:cursor-not-allowed disabled:opacity-60"
          >
            {status === "connecting" ? <Loader2 className="size-4 animate-spin" /> : null}
            Sign in with Google
          </button>
        )}
        <button
          onClick={handleConnect}
          disabled={status === "connecting"}
          className="inline-flex h-10 items-center justify-center gap-2 rounded-xl bg-primary px-4 text-sm font-semibold text-primary-foreground transition-colors hover:bg-primary/90 disabled:cursor-not-allowed disabled:opacity-60"
        >
          {status === "connecting" ? (
            <Loader2 className="size-4 animate-spin" />
          ) : (
            <ShieldCheck className="size-4" />
          )}
          Connect GSC
        </button>
      </div>

      {message && (
        <p
          className={`mt-4 text-sm ${status === "error" ? "text-destructive" : "text-muted-foreground"}`}
        >
          {message}
        </p>
      )}

      {connectedByCallback && (
        <p className="mt-4 text-sm text-muted-foreground">
          Google account connected. Property selection and ingestion start in the next phase.
        </p>
      )}
    </section>
  );
}
