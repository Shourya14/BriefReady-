"use client";

import { useCallback, useEffect, useState } from "react";
import { Check, Loader2, Sparkles, X } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { SAMPLE_CHANGES_BY_PROJECT } from "@/lib/sampleData";
import { useWorkspace } from "@/lib/workspaceContext";
import type { ChangeItem } from "@/lib/types";

interface ChangesPaneProps {
  projectId?: string | null;
}

type ChangeRecord = ChangeItem & {
  status?: string;
  approval_status?: string;
  description?: string;
  impact_summary?: string;
  quote?: string;
};

export default function ChangesPane({ projectId }: ChangesPaneProps) {
  const { isSignedIn } = useWorkspace();
  const [changes, setChanges] = useState<ChangeRecord[]>(() =>
    isSignedIn
      ? []
      : ((projectId ? SAMPLE_CHANGES_BY_PROJECT[projectId] ?? [] : []) as ChangeRecord[])
  );
  const [messageText, setMessageText] = useState("");
  const [loading, setLoading] = useState(false);
  const [checking, setChecking] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadChanges = useCallback(async () => {
    if (!isSignedIn) {
      setChanges(projectId ? SAMPLE_CHANGES_BY_PROJECT[projectId] ?? [] : []);
      return;
    }
    if (!projectId) {
      setChanges([]);
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const data = await apiFetch<ChangeRecord[]>(
        `/projects/${encodeURIComponent(projectId)}/changes/`
      );
      setChanges(Array.isArray(data) ? data : []);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load changes.");
    } finally {
      setLoading(false);
    }
  }, [isSignedIn, projectId]);

  useEffect(() => {
    loadChanges();
  }, [loadChanges]);

  async function handleCheckChanges(e: React.FormEvent) {
    e.preventDefault();
    if (!projectId || !isSignedIn || !messageText.trim()) return;
    setChecking(true);
    setError(null);
    try {
      await apiFetch(`/projects/${encodeURIComponent(projectId)}/changes/`, {
        method: "POST",
        body: JSON.stringify({ raw_text: messageText.trim() }),
      });
      setMessageText("");
      await loadChanges();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to check changes.");
    } finally {
      setChecking(false);
    }
  }

  async function handleDecision(changeId: string, decision: "approved" | "rejected") {
    if (!projectId || !isSignedIn) return;
    try {
      const updated =
        decision === "approved"
          ? await apiFetch<ChangeRecord>(
              `/projects/${encodeURIComponent(projectId)}/changes/${encodeURIComponent(changeId)}/approve/`,
              { method: "POST" }
            )
          : await apiFetch<ChangeRecord>(
              `/projects/${encodeURIComponent(projectId)}/changes/${encodeURIComponent(changeId)}/`,
              {
                method: "PATCH",
                body: JSON.stringify({ approval_status: "rejected" }),
              }
            );
      setChanges((prev) => prev.map((c) => (c.id === changeId ? updated : c)));
      window.dispatchEvent(
        new CustomEvent("briefready:project-updated", { detail: { projectId } })
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update change.");
    }
  }

  return (
    <div className="space-y-4">
      <h3 className="font-headline text-xl text-on-surface">
        Scope &amp; changes
      </h3>

      {isSignedIn && projectId && (
        <form onSubmit={handleCheckChanges} className="space-y-2">
          <textarea
            value={messageText}
            onChange={(e) => setMessageText(e.target.value)}
            placeholder="Paste a new client message (e.g. 'also add a menu card')..."
            rows={2}
            className="w-full rounded-xl border border-outline bg-surface px-3 py-2 text-xs text-on-surface placeholder:text-on-surface-muted focus:border-primary focus:outline-none"
          />
          <button
            type="submit"
            disabled={checking || !messageText.trim()}
            className="inline-flex items-center gap-1.5 rounded-full bg-primary px-3.5 py-1.5 text-xs font-semibold text-on-primary transition hover:bg-primary-hover disabled:opacity-50"
          >
            {checking ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Sparkles className="h-3.5 w-3.5" />}
            Check changes
          </button>
        </form>
      )}

      {error && (
        <div className="rounded-xl border border-outline bg-accent-peach px-3 py-2 text-xs text-on-surface">
          {error}
        </div>
      )}

      {loading ? (
        <div className="flex items-center gap-2 py-4 text-xs text-on-surface-muted">
          <Loader2 className="h-4 w-4 animate-spin" /> Loading changes...
        </div>
      ) : changes.length === 0 ? (
        <div className="rounded-2xl border border-dashed border-outline-strong bg-surface-panel/60 p-5 text-center text-xs text-on-surface-muted">
          No change requests yet.
        </div>
      ) : (
        <div className="space-y-3">
          {changes.map((c) => {
            const approval = c.approval_status ?? c.status ?? "pending";
            return (
            <div key={c.id} className="paper-card rounded-2xl border border-outline bg-surface-card p-3.5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="rounded-full bg-accent-butter px-2.5 py-0.5 text-[11px] font-semibold capitalize text-on-surface">
                  {c.change_type}
                </span>
                <span
                  className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold capitalize ${
                    approval === "approved"
                      ? "bg-accent-mint text-on-surface"
                      : approval === "rejected"
                      ? "bg-accent-peach text-on-surface"
                      : "bg-surface-panel text-on-surface-muted"
                  }`}
                >
                  {approval}
                </span>
              </div>
              <p className="mt-2 text-sm leading-relaxed text-on-surface">
                {c.summary ?? c.description}
              </p>
              {(c.quote ?? c.impact_summary) && (
                <p className="mt-1.5 rounded-lg bg-surface-panel/70 px-2.5 py-1.5 text-xs text-on-surface-muted">
                  {c.quote ? `Quote: "${c.quote}"` : `Impact: ${c.impact_summary}`}
                </p>
              )}
              {(c.estimated_hours || c.estimated_charge) && (
                <div className="mt-2 flex flex-wrap gap-3 text-xs text-on-surface-muted">
                  {c.estimated_hours && <span>Est. hours: {c.estimated_hours}</span>}
                  {c.estimated_charge && <span>Est. charge: {c.estimated_charge}</span>}
                </div>
              )}
              {isSignedIn && approval === "pending" && (
                <div className="mt-3 flex flex-wrap gap-2">
                  <button
                    type="button"
                    onClick={() => handleDecision(c.id, "approved")}
                    className="inline-flex items-center gap-1 rounded-full bg-primary px-3 py-1 text-xs font-semibold text-on-primary hover:bg-primary-hover"
                  >
                    <Check className="h-3 w-3" /> Approve
                  </button>
                  <button
                    type="button"
                    onClick={() => handleDecision(c.id, "rejected")}
                    className="inline-flex items-center gap-1 rounded-full border border-outline bg-surface-card px-3 py-1 text-xs font-medium text-on-surface hover:bg-surface-panel"
                  >
                    <X className="h-3 w-3" /> Reject
                  </button>
                </div>
              )}
            </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
