"use client";

import { useRouter } from "next/navigation";
import { LogIn } from "lucide-react";
import { useAuth } from "@/context/auth";

export function LoginClient() {
  const router = useRouter();
  const { loading, isAuthenticated, signInWithGoogle } = useAuth();

  async function handleSignIn() {
    await signInWithGoogle();
    router.push("/onboarding");
  }

  return (
    <div className="flex min-h-[70vh] items-center justify-center">
      <section className="w-full max-w-md rounded-2xl border border-border bg-card p-6 shadow-soft">
        <div className="flex size-11 items-center justify-center rounded-xl bg-accent text-accent-foreground">
          <LogIn className="size-5" />
        </div>
        <h1 className="mt-5 text-2xl font-semibold tracking-tight text-foreground">
          Sign in to Searchlight
        </h1>
        <p className="mt-2 text-sm text-muted-foreground">
          Use your Google account to access the dashboard and connect Search Console.
        </p>
        <button
          onClick={handleSignIn}
          disabled={loading || isAuthenticated}
          className="mt-6 inline-flex h-10 w-full items-center justify-center rounded-xl bg-primary px-4 text-sm font-semibold text-primary-foreground transition-colors hover:bg-primary/90 disabled:cursor-not-allowed disabled:opacity-60"
        >
          {isAuthenticated ? "Signed in" : "Continue with Google"}
        </button>
      </section>
    </div>
  );
}
