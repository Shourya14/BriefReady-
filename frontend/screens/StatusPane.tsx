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
      <div className="flex items-center justify-between gap-2">
        <h3 className="text-sm font-semibold text-slate-800">
          Task Status &amp; Client Update
        </h3>
        {isSignedIn && projectId && (
          <button
            type="button"
            onClick={handleDraftUpdate}
            disabled={drafting}
            className="inline-flex items-center gap-1 rounded-lg bg-slate-900 px-2.5 py-1 text-xs font-medium text-white hover:bg-slate-800 disabled:opacity-50"
          >
            {drafting ? <Loader2 className="h-3 w-3 animate-spin" /> : <Sparkles className="h-3 w-3" />}
            Draft Update
          </button>
        )}
      </div>

      {error && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
          {error}
        </div>
      )}

      {loading ? (
        <div className="flex items-center gap-2 py-4 text-xs text-slate-500">
          <Loader2 className="h-4 w-4 animate-spin" /> Loading status...
        </div>
      ) : items.length === 0 ? (
        <div className="rounded-xl border border-dashed border-slate-200 p-4 text-center text-xs text-slate-500">
          No status items yet.
        </div>
      ) : (
        <div className="space-y-2">
          {items.map((item) => (
            <div
              key={item.id}
              className="flex items-center justify-between rounded-xl border border-slate-200 bg-white px-3.5 py-2.5 text-sm"
            >
              <span className="text-slate-800">{item.title}</span>
              <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[11px] font-medium capitalize text-slate-600">
                {item.status.replace("_", " ")}
              </span>
            </div>
          ))}
        </div>
      )}

      {draft && (
        <div className="rounded-xl border border-slate-200 bg-slate-50 p-3.5">
          <div className="mb-1.5 flex items-center justify-between">
            <span className="text-xs font-medium text-slate-600">
              Client Update Draft
            </span>
            <button
              type="button"
              onClick={handleCopy}
              className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-2 py-0.5 text-xs text-slate-700 hover:bg-slate-100"
            >
              {copied ? <Check className="h-3 w-3 text-emerald-600" /> : <Copy className="h-3 w-3" />}
              {copied ? "Copied" : "Copy"}
            </button>
          </div>
          <p className="whitespace-pre-wrap text-xs text-slate-700">{draft}</p>
        </div>
      )}
    </div>
  );
}
