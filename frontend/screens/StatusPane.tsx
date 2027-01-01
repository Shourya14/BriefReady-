"use client";

import { useCallback, useEffect, useState } from "react";
import { Check, Copy, Loader2, Sparkles } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { SAMPLE_STATUS_TASKS_BY_PROJECT } from "@/lib/sampleData";
import { useWorkspace } from "@/lib/workspaceContext";

interface StatusPaneProps {
  projectId?: string | null;
}

interface StatusItem {
  id: string;
  title: string;
  status: string;
}

export default function StatusPane({ projectId }: StatusPaneProps) {
  const { isSignedIn } = useWorkspace();
  const [items, setItems] = useState<StatusItem[]>(() =>
    isSignedIn ? [] : (projectId ? SAMPLE_STATUS_TASKS_BY_PROJECT[projectId] ?? [] : [])
  );
  const [draft, setDraft] = useState("");
  const [loading, setLoading] = useState(false);
  const [drafting, setDrafting] = useState(false);
  const [copied, setCopied] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadStatus = useCallback(async () => {
    if (!isSignedIn) {
      setItems(projectId ? SAMPLE_STATUS_TASKS_BY_PROJECT[projectId] ?? [] : []);
      return;
    }
    if (!projectId) {
      setItems([]);
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const data = await apiFetch<{
        tasks?: StatusItem[];
        items?: StatusItem[];
        draft_message?: string;
        update_draft?: string;
      }>(`/projects/${encodeURIComponent(projectId)}/status/`);
      const list = data?.tasks ?? data?.items;
      if (Array.isArray(list)) setItems(list);
      const msg = data?.draft_message ?? data?.update_draft;
      if (typeof msg === "string") setDraft(msg);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load status.");
    } finally {
      setLoading(false);
    }
  }, [isSignedIn, projectId]);

  useEffect(() => {
    loadStatus();
  }, [loadStatus]);

  async function handleDraftUpdate() {
    if (!projectId || !isSignedIn) return;
    setDrafting(true);
    setError(null);
    try {
      const data = await apiFetch<{ draft_message?: string; update_draft?: string; draft?: string }>(
        `/projects/${encodeURIComponent(projectId)}/status-draft/`,
        { method: "POST" }
      );
      setDraft(data.draft_message ?? data.update_draft ?? data.draft ?? "");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to draft update.");
    } finally {
      setDrafting(false);
    }
  }

  function handleCopy() {
    if (!draft) return;
    navigator.clipboard?.writeText(draft);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="font-headline text-xl text-on-surface">
          Task status &amp; updates
        </h3>
        {isSignedIn && projectId && (
          <button
            type="button"
            onClick={handleDraftUpdate}
            disabled={drafting}
            className="inline-flex items-center gap-1 rounded-full bg-frame-navy px-3 py-1 text-xs font-semibold text-on-frame-navy transition hover:opacity-90 disabled:opacity-50"
          >
            {drafting ? <Loader2 className="h-3 w-3 animate-spin" /> : <Sparkles className="h-3 w-3" />}
            Draft update
          </button>
        )}
      </div>

      {error && (
        <div className="rounded-xl border border-outline bg-accent-peach px-3 py-2 text-xs text-on-surface">
          {error}
        </div>
      )}

      {loading ? (
        <div className="flex items-center gap-2 py-4 text-xs text-on-surface-muted">
          <Loader2 className="h-4 w-4 animate-spin" /> Loading status...
        </div>
      ) : items.length === 0 ? (
        <div className="rounded-2xl border border-dashed border-outline-strong bg-surface-panel/60 p-5 text-center text-xs text-on-surface-muted">
          No status items yet.
        </div>
      ) : (
        <div className="space-y-2.5">
          {items.map((item) => {
            const statusPill =
              item.status === "done"
                ? "bg-accent-mint text-on-surface"
                : item.status === "waiting_for_client"
                ? "bg-accent-butter text-on-surface"
                : item.status === "in_progress"
                ? "bg-accent-blue text-on-surface"
                : "bg-surface-panel text-on-surface-muted";
            return (
              <div
                key={item.id}
                className="paper-card flex flex-wrap items-center justify-between gap-2 rounded-2xl border border-outline bg-surface-card px-3.5 py-2.5 text-sm"
              >
                <span className="min-w-0 flex-1 text-on-surface">{item.title}</span>
                <span
                  className={`shrink-0 rounded-full px-2.5 py-0.5 text-[11px] font-semibold capitalize ${statusPill}`}
                >
                  {item.status.replace(/_/g, " ")}
                </span>
              </div>
            );
          })}
        </div>
      )}

      {draft && (
        <div className="rounded-2xl border border-outline bg-surface-panel/70 p-3.5">
          <div className="mb-2 flex items-center justify-between gap-2">
            <span className="text-xs font-semibold text-on-surface">
              Client update draft
            </span>
            <button
              type="button"
              onClick={handleCopy}
              className="inline-flex items-center gap-1 rounded-full border border-outline bg-surface-card px-2.5 py-0.5 text-xs font-medium text-on-surface hover:bg-surface-panel"
            >
              {copied ? <Check className="h-3 w-3 text-emerald-700" /> : <Copy className="h-3 w-3" />}
              {copied ? "Copied" : "Copy"}
            </button>
          </div>
          <p className="whitespace-pre-wrap text-xs leading-relaxed text-on-surface">
            {draft}
          </p>
        </div>
      )}
    </div>
  );
}
