"use client";

import { useCallback, useEffect, useState } from "react";
import { Check, Copy, Lock, Loader2, Pencil, Sparkles } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { SAMPLE_BRIEF } from "@/lib/sampleData";
import { useWorkspace } from "@/lib/workspaceContext";
import { ButtonToProgress, HoldToAgreeButton } from "@/components/MotionPrimitives";

type BriefContent = {
  goal?: string;
  deadline?: string;
  price?: string;
  done_tests?: string[];
  workflow_steps?: string[];
  [key: string]: unknown;
};

type BriefData = {
  id?: string;
  version: number;
  status?: string;
  is_agreed?: boolean;
  content?: BriefContent;
  goal?: string;
  deadline?: string;
  price?: string;
  done_tests?: string[];
  workflow_steps?: string[];
};

function getBriefFields(brief: BriefData | null): BriefContent {
  if (!brief) return {};
  return brief.content ?? brief;
}

interface BriefPaneProps {
  projectId?: string | null;
}

function tbc(value?: string | null): string {
  return value && value.trim() ? value : "To be confirmed";
}

export default function BriefPane({ projectId }: BriefPaneProps) {
  const { isSignedIn } = useWorkspace();
  const [brief, setBrief] = useState<BriefData | null>(() =>
    isSignedIn ? null : SAMPLE_BRIEF
  );
  const [allVersions, setAllVersions] = useState<BriefData[]>(() =>
    isSignedIn ? [] : [SAMPLE_BRIEF]
  );
  const [loading, setLoading] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);
  const [editing, setEditing] = useState(false);
  const [goalDraft, setGoalDraft] = useState("");
  const [deliverablesDraft, setDeliverablesDraft] = useState("");
  const [deadlineDraft, setDeadlineDraft] = useState("");
  const [priceDraft, setPriceDraft] = useState("");
  const [revisionsDraft, setRevisionsDraft] = useState("");
  const [doneTestsDraft, setDoneTestsDraft] = useState("");
  const [promiseDraft, setPromiseDraft] = useState("");
  const [promiseResult, setPromiseResult] = useState<{ flags: { phrase: string; reason: string }[] } | null>(null);
  const [checkingPromise, setCheckingPromise] = useState(false);

  const loadBrief = useCallback(async () => {
    if (!isSignedIn) {
      setBrief(SAMPLE_BRIEF);
      return;
    }
    if (!projectId) {
      setBrief(null);
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const list = await apiFetch<BriefData[]>(
        `/projects/${encodeURIComponent(projectId)}/briefs/`
      );
      const items = Array.isArray(list) ? list : [];
      setAllVersions(items);
      setBrief(items.length > 0 ? items[0] : null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load brief.");
    } finally {
      setLoading(false);
    }
  }, [isSignedIn, projectId]);

  useEffect(() => {
    loadBrief();
    const handleUpdated = () => loadBrief();
    window.addEventListener("briefready:project-updated", handleUpdated);
    return () => window.removeEventListener("briefready:project-updated", handleUpdated);
  }, [loadBrief]);

  async function handleGenerate() {
    if (!projectId || !isSignedIn) return;
    setGenerating(true);
    setError(null);
    try {
      const created = await apiFetch<BriefData>(
        `/projects/${encodeURIComponent(projectId)}/briefs/`,
        { method: "POST" }
      );
      setBrief(created);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to generate brief.");
    } finally {
      setGenerating(false);
    }
  }

  async function handleSaveEdit() {
    if (!projectId || !brief || brief.is_agreed || brief.status === "agreed") return;
    const currentContent = getBriefFields(brief);
    try {
      const updated = await apiFetch<BriefData>(
        `/projects/${encodeURIComponent(projectId)}/briefs/${encodeURIComponent(brief.id ?? "")}/`,
        {
          method: "PATCH",
          body: JSON.stringify({
            content: {
              ...currentContent,
              goal: goalDraft.trim(),
              deliverables: deliverablesDraft
                .split("\n")
                .map((s) => s.trim())
                .filter(Boolean),
              deadline: deadlineDraft.trim(),
              price: priceDraft.trim(),
              revisions: revisionsDraft.trim(),
              done_tests: doneTestsDraft
                .split("\n")
                .map((s) => s.trim())
                .filter(Boolean),
            },
          }),
        }
      );
      setBrief(updated);
      setEditing(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update brief.");
    }
  }

  async function handleMarkAgreed() {
    if (!projectId || !brief || brief.is_agreed || brief.status === "agreed") return;
    try {
      const updated = await apiFetch<BriefData>(
        `/projects/${encodeURIComponent(projectId)}/briefs/${encodeURIComponent(brief.id ?? "")}/agree/`,
        { method: "POST" }
      );
      setBrief(updated);
      window.dispatchEvent(
        new CustomEvent("briefready:project-updated", { detail: { projectId } })
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to mark brief agreed.");
    }
  }

  function handleCopy() {
    if (!brief) return;
    const f = getBriefFields(brief);
    const text = [
      `Brief v${brief.version} (${brief.is_agreed || brief.status === "agreed" ? "agreed" : "draft"})`,
      `Goal: ${tbc(f.goal)}`,
      `Deadline: ${tbc(f.deadline)}`,
      `Price: ${tbc(f.price)}`,
      `Done means:\n${(f.done_tests ?? []).map((t: string) => `- ${t}`).join("\n") || "- To be confirmed"}`,
    ].join("\n\n");
    navigator.clipboard?.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  }

  const isAgreed = Boolean(brief?.is_agreed || brief?.status === "agreed");
  const fields = getBriefFields(brief);

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <h3 className="text-sm font-semibold text-slate-800">
            {brief ? `Brief v${brief.version}` : "Project Brief"}
          </h3>
          {brief && (
            <span
              className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-[11px] font-semibold capitalize ${
                isAgreed
                  ? "bg-[#DFF2EA] text-[#1C1E26]"
                  : "bg-[#FEF4D8] text-[#1C1E26]"
              }`}
            >
              {isAgreed && <Lock className="h-3 w-3" />}
              {isAgreed ? "agreed" : (brief.status ?? "draft")}
            </span>
          )}
        </div>
        <div className="flex flex-wrap items-center gap-1.5">
          {isSignedIn && projectId && (
            <ButtonToProgress
              label={generating ? "Creating..." : "Create draft brief"}
              disabled={generating}
              onComplete={handleGenerate}
            />
          )}
          {brief && (
            <button
              type="button"
              onClick={handleCopy}
              className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50"
            >
              {copied ? <Check className="h-3 w-3 text-emerald-600" /> : <Copy className="h-3 w-3" />}
              {copied ? "Copied" : "Copy"}
            </button>
          )}
          {isSignedIn && brief && !isAgreed && (
            <>
              <button
                type="button"
                onClick={() => {
                  setGoalDraft(fields.goal || "");
                  setDeliverablesDraft(
                    Array.isArray(fields.deliverables) ? (fields.deliverables as string[]).join("\n") : ""
                  );
                  setDeadlineDraft(fields.deadline || "");
                  setPriceDraft(fields.price || "");
                  setRevisionsDraft(typeof fields.revisions === "string" ? fields.revisions : "");
                  setDoneTestsDraft((fields.done_tests ?? []).join("\n"));
                  setEditing((v) => !v);
                }}
                className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50"
              >
                <Pencil className="h-3 w-3" />
                Edit
              </button>
              <HoldToAgreeButton onConfirm={handleMarkAgreed} />
            </>
          )}
        </div>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
          {error}
        </div>
      )}

      {brief && !isAgreed && (!fields.deadline?.trim() || !fields.price?.trim() || fields.deadline.toLowerCase() === "to be confirmed" || fields.price.toLowerCase() === "to be confirmed") && (
        <div className="rounded-lg border border-[#E3DDD3] bg-[#FEF4D8] px-3 py-2 text-xs text-[#1C1E26]">
          <strong>Open points remaining:</strong> Confirm deadline and price before holding to agree.
        </div>
      )}

      {loading ? (
        <div className="flex items-center gap-2 py-6 text-xs text-slate-500">
          <Loader2 className="h-4 w-4 animate-spin" /> Loading brief...
        </div>
      ) : !brief ? (
        <div className="rounded-xl border border-dashed border-slate-200 p-4 text-center text-xs text-slate-500">
          {isSignedIn
            ? "No brief generated yet. Click Generate after analysing the request."
            : "Sign in to generate and agree on a brief."}
        </div>
      ) : editing ? (
        <div className="space-y-3 rounded-xl border border-slate-200 bg-white p-4">
          <div>
            <label className="text-xs font-medium text-slate-600">Goal</label>
            <textarea
              value={goalDraft}
              onChange={(e) => setGoalDraft(e.target.value)}
              rows={2}
              className="mt-1 w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm"
            />
          </div>
          <div>
            <label className="text-xs font-medium text-slate-600">Deliverables (one per line)</label>
            <textarea
              value={deliverablesDraft}
              onChange={(e) => setDeliverablesDraft(e.target.value)}
              rows={3}
              className="mt-1 w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm"
            />
          </div>
          <div className="grid grid-cols-3 gap-3">
            <div>
              <label className="text-xs font-medium text-slate-600">Deadline</label>
              <input
                type="text"
                value={deadlineDraft}
                onChange={(e) => setDeadlineDraft(e.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm"
              />
            </div>
            <div>
              <label className="text-xs font-medium text-slate-600">Price</label>
              <input
                type="text"
                value={priceDraft}
                onChange={(e) => setPriceDraft(e.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm"
              />
            </div>
            <div>
              <label className="text-xs font-medium text-slate-600">Revisions</label>
              <input
                type="text"
                value={revisionsDraft}
                onChange={(e) => setRevisionsDraft(e.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm"
              />
            </div>
          </div>
          <div>
            <label className="text-xs font-medium text-slate-600">Done means tests (one per line)</label>
            <textarea
              value={doneTestsDraft}
              onChange={(e) => setDoneTestsDraft(e.target.value)}
              rows={3}
              className="mt-1 w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm"
            />
          </div>
          <div className="flex gap-2">
            <button
              type="button"
              onClick={handleSaveEdit}
              className="rounded-lg bg-slate-900 px-3 py-1.5 text-xs font-medium text-white"
            >
              Save Changes
            </button>
            <button
              type="button"
              onClick={() => setEditing(false)}
              className="rounded-lg border border-slate-200 px-3 py-1.5 text-xs text-slate-600"
            >
              Cancel
            </button>
          </div>
        </div>
      ) : (
        <div className="relative space-y-4 rounded-xl border border-[#E3DDD3] bg-white p-4 text-sm">
          {isAgreed && (
            <div
              aria-label="Agreed stamp"
              className="pointer-events-none absolute right-3 top-3 -rotate-6 rounded-lg border-2 border-[#C24926] bg-white/90 px-2.5 py-1 text-center select-none"
            >
              <div className="rounded border border-[#C24926] px-2 py-0.5">
                <span className="block font-display text-sm uppercase tracking-wider text-[#C24926]">
                  Agreed
                </span>
                <span className="block text-[9px] font-semibold text-[#C24926]">
                  Locked
                </span>
              </div>
            </div>
          )}
          <div>
            <p className="text-xs font-medium uppercase tracking-wide text-slate-400">
              Goal
            </p>
            <p className="mt-0.5 text-slate-800">{tbc(fields.goal)}</p>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <p className="text-xs font-medium uppercase tracking-wide text-slate-400">
                Deadline
              </p>
              <p className="mt-0.5 font-medium text-amber-800">
                {tbc(fields.deadline)}
              </p>
            </div>
            <div>
              <p className="text-xs font-medium uppercase tracking-wide text-slate-400">
                Price
              </p>
              <p className="mt-0.5 font-medium text-amber-800">
                {tbc(fields.price)}
              </p>
            </div>
          </div>
          <div>
            <p className="text-xs font-medium uppercase tracking-wide text-slate-400">
              Done means
            </p>
            <ul className="mt-1 list-disc space-y-1 pl-4 text-slate-700">
              {(fields.done_tests ?? []).length > 0 ? (
                fields.done_tests!.map((test: string, idx: number) => <li key={idx}>{test}</li>)
              ) : (
                <li>To be confirmed</li>
              )}
            </ul>
          </div>
          {(fields.workflow_steps ?? []).length > 0 && (
            <div>
              <p className="text-xs font-medium uppercase tracking-wide text-slate-400">
                Workflow Diagram
              </p>
              <div className="mt-2 flex flex-col gap-1.5">
                {fields.workflow_steps!.map((step: string, idx: number) => (
                  <div key={idx} className="flex flex-col items-start">
                    <div className="flex w-full items-center gap-2 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-xs text-slate-800">
                      <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-slate-900 text-[10px] font-semibold text-white">
                        {idx + 1}
                      </span>
                      <span>{step}</span>
                    </div>
                    {idx < fields.workflow_steps!.length - 1 && (
                      <div className="ml-4 h-3 w-0.5 bg-slate-300" />
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}

          {allVersions.length > 0 && (
            <div className="border-t border-[#E3DDD3] pt-3">
              <div className="mb-2 flex items-center justify-between">
                <p className="font-display text-base text-[#1C1E26]">
                  Version history
                </p>
                <span className="text-[11px] text-[#525666]">
                  {allVersions.length} version{allVersions.length === 1 ? "" : "s"}
                </span>
              </div>
              <ul className="space-y-1.5">
                {allVersions.map((v) => {
                  const vAgreed = Boolean(v.is_agreed || v.status === "agreed");
                  const selected = brief?.version === v.version;
                  return (
                    <li key={v.id ?? v.version}>
                      <button
                        type="button"
                        onClick={() => setBrief(v)}
                        className={`flex w-full items-center justify-between rounded-lg border px-3 py-2 text-left text-xs transition-colors ${
                          selected
                            ? vAgreed
                              ? "border-[#C9C0B2] bg-[#DFF2EA] text-[#1C1E26]"
                              : "border-[#C24926] bg-[#F5F1EA] text-[#1C1E26]"
                            : "border-[#E3DDD3] bg-[#FAF8F4] text-[#525666] hover:bg-[#F5F1EA]"
                        }`}
                      >
                        <span className="font-semibold">
                          v{v.version} · {vAgreed ? "Agreed & locked" : "Draft"}
                        </span>
                        <span className="text-[10px]">
                          {selected ? "Viewing" : "Open"}
                        </span>
                      </button>
                    </li>
                  );
                })}
              </ul>
            </div>
          )}

          {isSignedIn && projectId && (
            <div className="border-t border-slate-200 pt-3">
              <p className="text-xs font-medium uppercase tracking-wide text-slate-400">
                Promise Checker
              </p>
              <div className="mt-2 space-y-2">
                <textarea
                  value={promiseDraft}
                  onChange={(e) => {
                    setPromiseDraft(e.target.value);
                    if (promiseResult) setPromiseResult(null);
                  }}
                  placeholder="Paste your draft reply to check for risky promises..."
                  rows={2}
                  className="w-full rounded-lg border border-slate-200 px-2.5 py-1.5 text-xs text-slate-800"
                />
                <button
                  type="button"
                  disabled={checkingPromise || !promiseDraft.trim()}
                  onClick={async () => {
                    setCheckingPromise(true);
                    setError(null);
                    setPromiseResult(null);
                    try {
                      const res = await apiFetch<{ flags: { phrase: string; reason: string }[] }>(
                        `/projects/${encodeURIComponent(projectId)}/promise-check/`,
                        { method: "POST", body: JSON.stringify({ draft_reply: promiseDraft.trim() }) }
                      );
                      setPromiseResult(res);
                    } catch (err) {
                      setPromiseResult(null);
                      setError(err instanceof Error ? err.message : "Promise check failed.");
                    } finally {
                      setCheckingPromise(false);
                    }
                  }}
                  className="rounded-lg border border-[#E3DDD3] bg-[#F5F1EA] px-2.5 py-1 text-xs font-medium text-[#1C1E26] hover:bg-[#E3DDD3]/50 disabled:opacity-40"
                >
                  {checkingPromise ? "Checking..." : "Check Promises"}
                </button>
                {promiseResult && (
                  <div className="rounded-lg border border-[#E3DDD3] bg-[#FEF4D8] p-2.5 text-xs text-[#1C1E26]">
                    {promiseResult.flags.length ? (
                      <ul className="list-disc space-y-1 pl-4">
                        {promiseResult.flags.map((f, i) => (
                          <li key={i}><strong>{f.phrase}</strong>: {f.reason}</li>
                        ))}
                      </ul>
                    ) : (
                      <p className="text-emerald-800">No risky promises detected against the brief.</p>
                    )}
                  </div>
                )}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
