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
    <main className="flex min-h-screen items-center justify-center bg-slate-50 p-4">
      <div className="w-full max-w-md rounded-2xl border border-slate-200 bg-white p-8 shadow-sm">
        <div className="mb-6">
          <div className="inline-flex items-center gap-2 rounded-full bg-slate-900 px-3 py-1 text-xs font-semibold text-white">
            BriefReady
          </div>
          <h1 className="mt-4 text-2xl font-bold text-slate-900">Sign in to BriefReady</h1>
          <p className="mt-1 text-sm text-slate-600">
            Use your Google account via Supabase to keep your projects and briefs private.
          </p>
        </div>

        {!configured && (
          <div className="mb-4 rounded-xl border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900">
            <strong>Setup needed:</strong> Supabase keys are not set in{" "}
            <code className="rounded bg-amber-100 px-1">frontend/.env.local</code> yet. You can
            still explore the skeleton workspace with sample data.
          </div>
        )}

        {error && (
          <div className="mb-4 rounded-xl border border-red-200 bg-red-50 p-3 text-xs text-red-800">
            {error}
          </div>
        )}

        <button
          type="button"
          onClick={handleGoogleSignIn}
          disabled={loading || !configured}
          className="flex w-full items-center justify-center gap-2 rounded-xl bg-slate-900 px-4 py-3 text-sm font-medium text-white transition hover:bg-slate-800 disabled:cursor-not-allowed disabled:bg-slate-300"
        >
          {loading ? "Redirecting to Google..." : "Continue with Google"}
        </button>

        <div className="mt-5 text-center">
          <Link href="/" className="text-sm font-medium text-slate-600 hover:text-slate-900">
            Back to workspace skeleton
          </Link>
        </div>
      </div>
    </main>
  );
}
