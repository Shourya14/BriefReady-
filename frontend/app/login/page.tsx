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
    <main className="flex min-h-screen items-center justify-center bg-[#FAF8F4] p-4">
      <div className="w-full max-w-md rounded-2xl border border-[#E3DDD3] bg-white p-8 shadow-xs">
        <div className="mb-6">
          <div className="inline-flex items-center gap-2 rounded-full bg-[#1C1E2F] px-3 py-1 text-xs font-semibold text-[#FAF8F4]">
            BriefReady
          </div>
          <h1 className="mt-4 font-display text-3xl font-normal tracking-tight text-[#1C1E26]">
            Sign in to BriefReady
          </h1>
          <p className="mt-1 text-sm text-[#525666]">
            Use your Google account via Supabase to keep your projects and briefs private.
          </p>
        </div>

        {!configured && (
          <div className="mb-4 rounded-xl border border-[#E3DDD3] bg-[#FEF4D8] p-3 text-xs text-[#1C1E26]">
            <strong>Setup needed:</strong> Supabase keys are not set in{" "}
            <code className="rounded bg-white/70 px-1">frontend/.env.local</code> yet. You can
            still explore the workspace with sample data.
          </div>
        )}

        {error && (
          <div className="mb-4 rounded-xl border border-[#E3DDD3] bg-[#FDE8DF] p-3 text-xs text-[#1C1E26]">
            {error}
          </div>
        )}

        <button
          type="button"
          onClick={handleGoogleSignIn}
          disabled={loading || !configured}
          className="flex w-full items-center justify-center gap-2 rounded-xl bg-[#C24926] px-4 py-3 text-sm font-semibold text-white transition hover:bg-[#A93715] disabled:cursor-not-allowed disabled:opacity-40"
        >
          {loading ? "Redirecting to Google..." : "Continue with Google"}
        </button>

        <div className="mt-5 text-center">
          <Link href="/" className="text-sm font-medium text-[#525666] hover:text-[#1C1E26]">
            Back to workspace
          </Link>
        </div>
      </div>
    </main>
  );
}
