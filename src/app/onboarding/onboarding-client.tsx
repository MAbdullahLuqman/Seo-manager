"use client";

import { CheckCircle2, Circle, Loader2, LogIn, ShieldCheck } from "lucide-react";
import { useAuth } from "@/context/auth";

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

export function OnboardingClient() {
  const { user, loading, signInWithGoogle } = useAuth();
  const signedIn = Boolean(user);

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <header>
        <div className="flex items-center gap-2 text-sm font-semibold text-primary">
          <ShieldCheck className="size-4" />
          New workspace setup
        </div>
        <h1 className="mt-2 text-3xl font-semibold tracking-tight text-foreground">
          Connect your SEO data
        </h1>
        <p className="mt-2 max-w-2xl text-sm text-muted-foreground">
          Sign in with Google to create your workspace and store read-only Search Console and GA4
          access server-side.
        </p>
      </header>

      <div className="grid gap-2 sm:grid-cols-3">
        <Step label="Sign in" status={signedIn ? "done" : "active"} />
        <Step label="Create workspace" status={signedIn ? "done" : "todo"} />
        <Step label="Connect Google" status={signedIn ? "done" : "todo"} />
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
            onClick={signInWithGoogle}
            disabled={loading || signedIn}
            className="inline-flex h-10 items-center justify-center gap-2 rounded-xl bg-primary px-4 text-sm font-semibold text-primary-foreground transition-colors hover:bg-primary/90 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {loading ? <Loader2 className="size-4 animate-spin" /> : <LogIn className="size-4" />}
            {signedIn ? "Connected" : "Continue with Google"}
          </button>
        </div>
      </section>
    </div>
  );
}
