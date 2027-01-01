"use client";

import { useState } from "react";
import Link from "next/link";
import { createClient, isSupabaseConfigured } from "@/lib/supabase/client";

export default function LoginPage() {
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const configured = isSupabaseConfigured();

  async function handleGoogleSignIn() {
    setError(null);
    const supabase = createClient();
    if (!supabase) {
      setError("Supabase is not configured yet. Add keys to frontend/.env.local.");
      return;
    }

    setLoading(true);
    const { error: authError } = await supabase.auth.signInWithOAuth({
      provider: "google",
      options: {
        redirectTo: `${window.location.origin}/auth/callback`,
      },
    });
    if (authError) {
      setError(authError.message);
      setLoading(false);
    }
  }

  return (
    <main className="flex min-h-screen items-center justify-center bg-surface p-4 sm:p-8">
      <div className="w-full max-w-md rounded-3xl bg-frame-navy p-4 sm:p-6">
        <div className="rounded-2xl border border-outline bg-surface p-6 sm:p-8">
          <div className="mb-6">
            <div className="inline-flex items-center gap-2">
              <span className="inline-block h-2.5 w-2.5 rounded-full bg-primary" aria-hidden="true" />
              <span className="font-headline text-2xl text-on-surface">BriefReady</span>
            </div>
            <h1 className="mt-4 font-display text-3xl text-on-surface sm:text-4xl">
              Sign in to BriefReady
            </h1>
            <p className="mt-2 text-sm leading-relaxed text-on-surface-muted">
              Use your Google account via Supabase to keep your projects and briefs private.
            </p>
          </div>

          {!configured && (
            <div className="mb-4 rounded-xl border border-outline bg-accent-butter p-3.5 text-xs leading-relaxed text-on-surface">
              <strong>Setup needed:</strong> Supabase keys are not set in{" "}
              <code className="rounded bg-surface px-1.5 py-0.5 font-mono text-[11px]">
                frontend/.env.local
              </code>{" "}
              yet. You can still explore the workspace with sample data.
            </div>
          )}

          {error && (
            <div className="mb-4 rounded-xl border border-outline bg-accent-peach p-3.5 text-xs text-on-surface">
              {error}
            </div>
          )}

          <button
            type="button"
            onClick={handleGoogleSignIn}
            disabled={loading || !configured}
            className="flex w-full cursor-pointer items-center justify-center gap-2 rounded-full bg-primary px-5 py-3 text-sm font-semibold text-on-primary transition hover:bg-primary-hover focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary disabled:cursor-not-allowed disabled:opacity-50"
          >
            {loading ? "Redirecting to Google..." : "Continue with Google"}
          </button>

          <div className="mt-5 text-center">
            <Link
              href="/"
              className="text-sm font-medium text-on-surface-muted transition hover:text-on-surface"
            >
              Back to workspace
            </Link>
          </div>
        </div>
      </div>
    </main>
  );
}
