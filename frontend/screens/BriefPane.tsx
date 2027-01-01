"use client";

import { useCallback, useEffect, useState } from "react";
import { Check, Copy, Loader2, Lock, Pencil, ShieldAlert, Sparkles } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { SAMPLE_BRIEF_BY_PROJECT } from "@/lib/sampleData";
import { useWorkspace } from "@/lib/workspaceContext";

type BriefContent = {
  goal?: string;
  deliverables?: string[];
  out_of_scope?: string[];
  materials?: string[];
  deadline?: string;
  price?: string;
  revisions?: string;
  done_tests?: string[];
  open_points?: string[];
  workflow_steps?: string[];
  [key: string]: unknown;
};

type BriefData = {
  id?: string;
  version: number;
  status?: string;
  is_agreed?: boolean;
  agreed_at?: string | null;
  content?: BriefContent;
  goal?: string;
  deliverables?: string[];
  out_of_scope?: string[];
  materials?: string[];
  deadline?: string;
  price?: string;
  revisions?: string;
  done_tests?: string[];
  open_points?: string[];
  workflow_steps?: string[];
};

type PromiseFlag = {
  phrase?: string;
  reason?: string;
};

type PromiseCheckResult = {
  safe?: boolean;
  flagged_promises?: string[];
  warnings?: string[];
  flags?: PromiseFlag[];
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

function isTbc(value?: string | null): boolean {
  return !value || !value.trim() || value.trim().toLowerCase() === "to be confirmed";
}

function formatAgreedDate(iso?: string | null): string | null {
  if (!iso) return null;
  const parsed = new Date(iso);
  if (Number.isNaN(parsed.getTime())) return null;
  return parsed.toLocaleDateString(undefined, {
    month: "short",
    day: "numeric",
    year: "numeric",
  });
}

function renderTbcBadge(value?: string | null, variant: "butter" | "peach" = "butter") {
  if (!isTbc(value)) {
    return <span className="text-sm text-on-surface">{value}</span>;
  }
  const bg = variant === "peach" ? "bg-accent-peach" : "bg-accent-butter";
  return (
    <span
      className={`inline-flex items-center rounded-full ${bg} px-2.5 py-0.5 text-xs font-semibold text-on-surface`}
    >
      To be confirmed
    </span>
  );
}

export default function BriefPane({ projectId }: BriefPaneProps) {
  const { isSignedIn } = useWorkspace();
  const [briefs, setBriefs] = useState<BriefData[]>(() => {
    if (isSignedIn) return [];
    const sample = projectId ? SAMPLE_BRIEF_BY_PROJECT[projectId] : undefined;
    return sample ? [sample] : [];
  });
  const [selectedVersion, setSelectedVersion] = useState<number | null>(null);
  const [loading, setLoading] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);
  const [editing, setEditing] = useState(false);
  const [goalDraft, setGoalDraft] = useState("");
  const [deadlineDraft, setDeadlineDraft] = useState("");
  const [priceDraft, setPriceDraft] = useState("");
  const [outOfScopeDraft, setOutOfScopeDraft] = useState("");
  const [materialsDraft, setMaterialsDraft] = useState("");
  const [promiseDraft, setPromiseDraft] = useState("");
  const [promiseResult, setPromiseResult] = useState<PromiseCheckResult | null>(null);
  const [checkingPromise, setCheckingPromise] = useState(false);

  const loadBrief = useCallback(async () => {
    if (!isSignedIn) {
      const sample = projectId ? SAMPLE_BRIEF_BY_PROJECT[projectId] : undefined;
      setBriefs(sample ? [sample] : []);
      setSelectedVersion(sample?.version ?? null);
      return;
    }
    if (!projectId) {
      setBriefs([]);
      setSelectedVersion(null);
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const list = await apiFetch<BriefData[]>(
        `/projects/${encodeURIComponent(projectId)}/briefs/`
      );
      const normalized = Array.isArray(list) ? list : [];
      setBriefs(normalized);
      setSelectedVersion(normalized[0]?.version ?? null);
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

  const brief =
    briefs.find((b) => b.version === selectedVersion) ?? briefs[0] ?? null;

  async function handleGenerate() {
    if (!projectId || !isSignedIn) return;
    setGenerating(true);
    setError(null);
    try {
      const created = await apiFetch<BriefData>(
        `/projects/${encodeURIComponent(projectId)}/briefs/`,
        { method: "POST" }
      );
      setBriefs((prev) => [created, ...prev]);
      setSelectedVersion(created.version);
      setEditing(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to generate brief.");
    } finally {
      setGenerating(false);
    }
  }

  async function handleSaveEdit() {
    if (!projectId || !brief || brief.is_agreed || brief.status === "agreed") return;
    const currentContent = getBriefFields(brief);
    const outOfScopeItems = outOfScopeDraft
      .split("\n")
      .map((s) => s.trim())
      .filter(Boolean);
    const materialItems = materialsDraft
      .split("\n")
      .map((s) => s.trim())
      .filter(Boolean);

    try {
      const updated = await apiFetch<BriefData>(
        `/projects/${encodeURIComponent(projectId)}/briefs/${encodeURIComponent(brief.id ?? "")}/`,
        {
          method: "PATCH",
          body: JSON.stringify({
            content: {
              ...currentContent,
              goal: goalDraft.trim(),
              deadline: deadlineDraft.trim(),
              price: priceDraft.trim(),
              out_of_scope:
                outOfScopeItems.length > 0 ? outOfScopeItems : currentContent.out_of_scope,
              materials:
                materialItems.length > 0 ? materialItems : currentContent.materials,
            },
          }),
        }
      );
      setBriefs((prev) =>
        prev.map((b) => (b.id === updated.id ? updated : b))
      );
      setEditing(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update brief.");
    }
  }

  async function handleMarkAgreed() {
    if (!projectId || !brief || brief.status === "agreed" || brief.is_agreed) return;
    const confirmed = window.confirm(
      "Confirm the client has approved this brief? Once marked agreed, this version is locked."
    );
    if (!confirmed) return;
    try {
      const updated = await apiFetch<BriefData>(
        `/projects/${encodeURIComponent(projectId)}/briefs/${encodeURIComponent(brief.id ?? "")}/agree/`,
        { method: "POST" }
      );
      setBriefs((prev) =>
        prev.map((b) => (b.id === updated.id ? updated : b))
      );
      setEditing(false);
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
      `Deliverables:\n${(f.deliverables ?? []).map((d: string) => `- ${d}`).join("\n") || "- To be confirmed"}`,
      `Out of scope:\n${(f.out_of_scope ?? []).map((o: string) => `- ${o}`).join("\n") || "- To be confirmed"}`,
      `Materials:\n${(f.materials ?? []).map((m: string) => `- ${m}`).join("\n") || "- To be confirmed"}`,
      `Deadline: ${tbc(f.deadline)}`,
      `Price: ${tbc(f.price)}`,
      `Revisions: ${tbc(f.revisions)}`,
      `Done means:\n${(f.done_tests ?? []).map((t: string) => `- ${t}`).join("\n") || "- To be confirmed"}`,
    ].join("\n\n");
    navigator.clipboard?.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  }

  const isAgreed = Boolean(brief?.is_agreed || brief?.status === "agreed");
  const fields = getBriefFields(brief);
  const agreedDateLabel = formatAgreedDate(brief?.agreed_at);

  const promiseItems: string[] = [
    ...(promiseResult?.flagged_promises ?? []),
    ...(promiseResult?.warnings ?? []),
    ...(promiseResult?.flags ?? []).map((f) =>
      f.phrase && f.reason
        ? `"${f.phrase}" — ${f.reason}`
        : f.reason || f.phrase || ""
    ),
  ].filter(Boolean);

  return (
    <div className="space-y-4">
      {/* Header & Actions */}
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2">
          <h3 className="font-headline text-xl text-on-surface">
            {brief ? `Project Brief` : "Project Brief"}
          </h3>
          {brief && (
            <span
              className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${
                isAgreed
                  ? "bg-accent-mint text-on-surface"
                  : "bg-accent-butter text-on-surface"
              }`}
            >
              {isAgreed && <Lock className="h-3 w-3" />}
              {isAgreed ? `Agreed · v${brief.version}` : `Draft · v${brief.version}`}
            </span>
          )}
        </div>

        <div className="flex flex-wrap items-center gap-1.5">
          {isSignedIn && projectId && (
            <button
              type="button"
              onClick={handleGenerate}
              disabled={generating}
              className="inline-flex items-center gap-1 rounded-full bg-frame-navy px-3 py-1 text-xs font-semibold text-on-frame-navy transition hover:opacity-90 disabled:opacity-50"
            >
              {generating ? (
                <Loader2 className="h-3 w-3 animate-spin" />
              ) : (
                <Sparkles className="h-3 w-3" />
              )}
              Generate
            </button>
          )}
          {brief && (
            <button
              type="button"
              onClick={handleCopy}
              className="inline-flex items-center gap-1 rounded-full border border-outline bg-surface-card px-2.5 py-1 text-xs font-medium text-on-surface transition hover:bg-surface-panel"
            >
              {copied ? (
                <Check className="h-3 w-3 text-emerald-700" />
              ) : (
                <Copy className="h-3 w-3" />
              )}
              {copied ? "Copied" : "Copy"}
            </button>
          )}
          {isSignedIn && brief && !isAgreed && (
            <>
              <button
                type="button"
                onClick={() => {
                  setGoalDraft(fields.goal || "");
                  setDeadlineDraft(fields.deadline || "");
                  setPriceDraft(fields.price || "");
                  setOutOfScopeDraft((fields.out_of_scope ?? []).join("\n"));
                  setMaterialsDraft((fields.materials ?? []).join("\n"));
                  setEditing((v) => !v);
                }}
                className="inline-flex items-center gap-1 rounded-full border border-outline bg-surface-card px-2.5 py-1 text-xs font-medium text-on-surface transition hover:bg-surface-panel"
              >
                <Pencil className="h-3 w-3" />
                Edit
              </button>
              <button
                type="button"
                onClick={handleMarkAgreed}
                className="inline-flex items-center gap-1 rounded-full bg-primary px-3 py-1 text-xs font-semibold text-on-primary transition hover:bg-primary-hover"
              >
                <Lock className="h-3 w-3" />
                Mark agreed
              </button>
            </>
          )}
          {isSignedIn && brief && isAgreed && (
            <span className="inline-flex items-center gap-1 rounded-full border border-outline bg-surface-panel px-2.5 py-1 text-[11px] font-medium text-on-surface-muted">
              <Lock className="h-3 w-3" />
              Editing locked
            </span>
          )}
        </div>
      </div>

      {error && (
        <div className="rounded-xl border border-outline bg-accent-peach px-3 py-2 text-xs text-on-surface">
          {error}
        </div>
      )}

      {loading ? (
        <div className="flex items-center gap-2 py-6 text-xs text-on-surface-muted">
          <Loader2 className="h-4 w-4 animate-spin" /> Loading brief...
        </div>
      ) : !brief ? (
        <div className="rounded-2xl border border-dashed border-outline-strong bg-surface-panel/60 p-5 text-center text-xs text-on-surface-muted">
          {isSignedIn
            ? "No brief generated yet. Click Generate after analysing the request."
            : "Sign in to generate and agree on a brief."}
        </div>
      ) : editing ? (
        <div className="space-y-3 rounded-2xl border border-outline bg-surface-card p-4">
          <div>
            <label className="text-xs font-semibold text-on-surface">Goal</label>
            <textarea
              value={goalDraft}
              onChange={(e) => setGoalDraft(e.target.value)}
              rows={2}
              className="mt-1 w-full rounded-xl border border-outline bg-surface px-3 py-2 text-sm text-on-surface focus:border-primary focus:outline-none"
            />
          </div>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div>
              <label className="text-xs font-semibold text-on-surface">Deadline</label>
              <input
                type="text"
                value={deadlineDraft}
                onChange={(e) => setDeadlineDraft(e.target.value)}
                className="mt-1 w-full rounded-xl border border-outline bg-surface px-3 py-2 text-sm text-on-surface focus:border-primary focus:outline-none"
              />
            </div>
            <div>
              <label className="text-xs font-semibold text-on-surface">Price</label>
              <input
                type="text"
                value={priceDraft}
                onChange={(e) => setPriceDraft(e.target.value)}
                className="mt-1 w-full rounded-xl border border-outline bg-surface px-3 py-2 text-sm text-on-surface focus:border-primary focus:outline-none"
              />
            </div>
          </div>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div>
              <label className="text-xs font-semibold text-on-surface">
                Out of scope (one per line)
              </label>
              <textarea
                value={outOfScopeDraft}
                onChange={(e) => setOutOfScopeDraft(e.target.value)}
                rows={2}
                className="mt-1 w-full rounded-xl border border-outline bg-surface px-3 py-2 text-xs text-on-surface focus:border-primary focus:outline-none"
              />
            </div>
            <div>
              <label className="text-xs font-semibold text-on-surface">
                Materials (one per line)
              </label>
              <textarea
                value={materialsDraft}
                onChange={(e) => setMaterialsDraft(e.target.value)}
                rows={2}
                className="mt-1 w-full rounded-xl border border-outline bg-surface px-3 py-2 text-xs text-on-surface focus:border-primary focus:outline-none"
              />
            </div>
          </div>
          <div className="flex gap-2 pt-1">
            <button
              type="button"
              onClick={handleSaveEdit}
              className="rounded-full bg-primary px-4 py-1.5 text-xs font-semibold text-on-primary hover:bg-primary-hover"
            >
              Save changes
            </button>
            <button
              type="button"
              onClick={() => setEditing(false)}
              className="rounded-full border border-outline px-4 py-1.5 text-xs font-medium text-on-surface hover:bg-surface-panel"
            >
              Cancel
            </button>
          </div>
        </div>
      ) : (
        <div className="space-y-4">
          {/* Main Brief Paper Document */}
          <div className="paper-card relative rounded-2xl border border-outline bg-surface-card p-4 sm:p-5">
            {/* Document Header + Agreed Stamp */}
            <div className="flex items-start justify-between gap-3 border-b border-outline pb-3">
              <div>
                <p className="text-[11px] font-semibold uppercase tracking-wider text-on-surface-muted">
                  Project Brief · v{brief.version}
                </p>
                <div className="mt-1.5 h-0.5 w-10 rounded-full bg-primary" />
              </div>

              {isAgreed && (
                <div
                  aria-label="Agreed stamp"
                  className="-rotate-3 rounded-lg border-2 border-primary/80 bg-surface px-2.5 py-1 text-center"
                >
                  <p className="text-xs font-bold tracking-widest text-primary">
                    AGREED
                  </p>
                  <p className="text-[10px] font-medium text-primary/90">
                    {agreedDateLabel ? `${agreedDateLabel} · Locked` : "Locked"}
                  </p>
                </div>
              )}
            </div>

            {/* Brief Rows */}
            <div className="divide-y divide-outline text-sm">
              <div className="py-3">
                <p className="text-xs font-semibold uppercase tracking-wider text-on-surface-muted">
                  Goal
                </p>
                <div className="mt-1">{renderTbcBadge(fields.goal)}</div>
              </div>

              <div className="py-3">
                <p className="text-xs font-semibold uppercase tracking-wider text-on-surface-muted">
                  Deliverables
                </p>
                {(fields.deliverables ?? []).length > 0 ? (
                  <ul className="mt-1.5 list-disc space-y-1 pl-4 text-xs leading-relaxed text-on-surface">
                    {fields.deliverables!.map((item, idx) => (
                      <li key={idx}>{item}</li>
                    ))}
                  </ul>
                ) : (
                  <div className="mt-1.5">{renderTbcBadge(null)}</div>
                )}
              </div>

              <div className="grid grid-cols-1 gap-3 py-3 sm:grid-cols-2">
                <div>
                  <p className="text-xs font-semibold uppercase tracking-wider text-on-surface-muted">
                    Deadline
                  </p>
                  <div className="mt-1">
                    {renderTbcBadge(fields.deadline, "butter")}
                  </div>
                </div>
                <div>
                  <p className="text-xs font-semibold uppercase tracking-wider text-on-surface-muted">
                    Price
                  </p>
                  <div className="mt-1">
                    {renderTbcBadge(fields.price, "peach")}
                  </div>
                </div>
              </div>

              <div className="py-3">
                <p className="text-xs font-semibold uppercase tracking-wider text-on-surface-muted">
                  Revisions
                </p>
                <div className="mt-1">
                  {renderTbcBadge(fields.revisions, "butter")}
                </div>
              </div>

              <div className="grid grid-cols-1 gap-3 py-3 sm:grid-cols-2">
                <div>
                  <p className="text-xs font-semibold uppercase tracking-wider text-on-surface-muted">
                    Out of scope
                  </p>
                  {(fields.out_of_scope ?? []).length > 0 &&
                  !isTbc(fields.out_of_scope![0]) ? (
                    <ul className="mt-1.5 list-disc space-y-1 pl-4 text-xs text-on-surface">
                      {fields.out_of_scope!.map((item, idx) => (
                        <li key={idx}>{item}</li>
                      ))}
                    </ul>
                  ) : (
                    <div className="mt-1.5">{renderTbcBadge(null)}</div>
                  )}
                </div>

                <div>
                  <p className="text-xs font-semibold uppercase tracking-wider text-on-surface-muted">
                    Materials
                  </p>
                  {(fields.materials ?? []).length > 0 &&
                  !isTbc(fields.materials![0]) ? (
                    <ul className="mt-1.5 list-disc space-y-1 pl-4 text-xs text-on-surface">
                      {fields.materials!.map((item, idx) => (
                        <li key={idx}>{item}</li>
                      ))}
                    </ul>
                  ) : (
                    <div className="mt-1.5">{renderTbcBadge(null)}</div>
                  )}
                </div>
              </div>

              {(fields.open_points ?? []).length > 0 && (
                <div className="py-3">
                  <p className="text-xs font-semibold uppercase tracking-wider text-on-surface-muted">
                    Open points
                  </p>
                  <ul className="mt-1.5 list-disc space-y-1 pl-4 text-xs text-on-surface">
                    {fields.open_points!.map((pt, idx) => (
                      <li key={idx}>{pt}</li>
                    ))}
                  </ul>
                </div>
              )}

              {/* "Done means" tests */}
              <div className="py-3">
                <div className="flex items-center justify-between gap-2">
                  <p className="text-xs font-semibold uppercase tracking-wider text-on-surface-muted">
                    &ldquo;Done means&rdquo; tests
                  </p>
                  <span
                    className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                      isAgreed
                        ? "bg-accent-mint text-on-surface"
                        : "bg-accent-blue text-on-surface"
                    }`}
                  >
                    {isAgreed ? "Confirmed" : "Proposals"}
                  </span>
                </div>
                <div className="mt-2 space-y-2">
                  {(fields.done_tests ?? []).length > 0 ? (
                    fields.done_tests!.map((test: string, idx: number) => (
                      <div
                        key={idx}
                        className="flex items-start gap-2 rounded-xl border border-outline bg-surface-panel/70 px-3 py-2 text-xs text-on-surface"
                      >
                        <span
                          className={`mt-0.5 inline-flex h-4 w-4 shrink-0 items-center justify-center rounded border ${
                            isAgreed
                              ? "border-primary bg-primary/10 text-primary"
                              : "border-outline-strong bg-surface-card"
                          }`}
                          aria-hidden="true"
                        >
                          {isAgreed && <Check className="h-2.5 w-2.5" />}
                        </span>
                        <span className="leading-relaxed">{test}</span>
                      </div>
                    ))
                  ) : (
                    <div>{renderTbcBadge(null)}</div>
                  )}
                </div>
              </div>

              {/* Workflow steps */}
              {(fields.workflow_steps ?? []).length > 0 && (
                <div className="py-3">
                  <p className="text-xs font-semibold uppercase tracking-wider text-on-surface-muted">
                    Workflow steps
                  </p>
                  <div className="mt-2 flex flex-col gap-1">
                    {fields.workflow_steps!.map((step: string, idx: number) => (
                      <div key={idx} className="flex flex-col items-start">
                        <div className="flex w-full items-center gap-2 rounded-xl border border-outline bg-surface px-3 py-2 text-xs text-on-surface">
                          <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-frame-navy text-[10px] font-semibold text-on-frame-navy">
                            {idx + 1}
                          </span>
                          <span>{step}</span>
                        </div>
                        {idx < fields.workflow_steps!.length - 1 && (
                          <div className="ml-5 h-2.5 w-0.5 bg-outline-strong" />
                        )}
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>

          {/* Lock / Status Callout */}
          {isAgreed ? (
            <div className="rounded-2xl border border-outline bg-surface-panel p-3.5 text-xs text-on-surface">
              <p className="flex items-center gap-1.5 font-semibold">
                <Lock className="h-3.5 w-3.5 text-on-surface-muted" />
                Document locked
              </p>
              <p className="mt-1 leading-relaxed text-on-surface-muted">
                Agreed briefs cannot be edited directly. Use the Changes tab if
                the client requests new scope.
              </p>
            </div>
          ) : (
            <div className="rounded-2xl border border-outline bg-accent-butter/70 p-3.5 text-xs text-on-surface">
              <p className="font-semibold">Ready to lock?</p>
              <p className="mt-1 leading-relaxed text-on-surface-muted">
                Confirm any &ldquo;To be confirmed&rdquo; fields before marking
                this brief as agreed.
              </p>
            </div>
          )}

          {/* Version History (real API versions only) */}
          {briefs.length > 0 && (
            <div className="rounded-2xl border border-outline bg-surface-card p-3.5">
              <div className="flex items-center justify-between gap-2">
                <p className="font-headline text-lg text-on-surface">
                  Version history
                </p>
                <span className="text-[11px] font-medium text-on-surface-muted">
                  {briefs.length} {briefs.length === 1 ? "version" : "versions"}
                </span>
              </div>
              <div className="mt-2 space-y-1.5">
                {briefs.map((item) => {
                  const itemAgreed = Boolean(
                    item.is_agreed || item.status === "agreed"
                  );
                  const itemAgreedDate = formatAgreedDate(item.agreed_at);
                  const isSelected = item.version === brief.version;
                  return (
                    <button
                      key={item.id ?? item.version}
                      type="button"
                      onClick={() => setSelectedVersion(item.version)}
                      className={`flex w-full items-center justify-between gap-2 rounded-xl border px-3 py-2 text-left text-xs transition ${
                        isSelected
                          ? "border-primary bg-surface"
                          : "border-outline bg-surface-card hover:bg-surface-panel/60"
                      }`}
                    >
                      <span className="font-semibold text-on-surface">
                        v{item.version} · {itemAgreed ? "Agreed & locked" : "Draft"}
                      </span>
                      {itemAgreed && itemAgreedDate && (
                        <span className="text-[11px] text-on-surface-muted">
                          {itemAgreedDate}
                        </span>
                      )}
                    </button>
                  );
                })}
              </div>
            </div>
          )}

          {/* Promise Checker */}
          {isSignedIn && projectId && (
            <div className="rounded-2xl border border-outline bg-surface-card p-3.5">
              <p className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-on-surface-muted">
                <ShieldAlert className="h-3.5 w-3.5 text-primary" />
                Promise Checker
              </p>
              <div className="mt-2 space-y-2">
                <textarea
                  value={promiseDraft}
                  onChange={(e) => setPromiseDraft(e.target.value)}
                  placeholder="Paste your draft reply to check for risky promises..."
                  rows={2}
                  className="w-full rounded-xl border border-outline bg-surface px-3 py-2 text-xs text-on-surface placeholder:text-on-surface-muted focus:border-primary focus:outline-none"
                />
                <button
                  type="button"
                  disabled={checkingPromise || !promiseDraft.trim()}
                  onClick={async () => {
                    setCheckingPromise(true);
                    try {
                      const res = await apiFetch<PromiseCheckResult>(
                        `/projects/${encodeURIComponent(projectId)}/promise-check/`,
                        {
                          method: "POST",
                          body: JSON.stringify({
                            draft_reply: promiseDraft.trim(),
                          }),
                        }
                      );
                      setPromiseResult(res);
                    } catch (err) {
                      setError(
                        err instanceof Error ? err.message : "Promise check failed."
                      );
                    } finally {
                      setCheckingPromise(false);
                    }
                  }}
                  className="rounded-full border border-outline bg-surface-panel px-3.5 py-1.5 text-xs font-semibold text-on-surface transition hover:bg-surface disabled:opacity-40"
                >
                  {checkingPromise ? "Checking..." : "Check promises"}
                </button>
                {promiseResult && (
                  <div
                    className={`rounded-xl border border-outline p-2.5 text-xs ${
                      promiseItems.length > 0
                        ? "bg-accent-peach text-on-surface"
                        : "bg-accent-mint text-on-surface"
                    }`}
                  >
                    {promiseItems.length > 0 ? (
                      <ul className="list-disc space-y-1 pl-4">
                        {promiseItems.map((w, i) => (
                          <li key={i}>{w}</li>
                        ))}
                      </ul>
                    ) : (
                      <p>No risky promises detected against the brief.</p>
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
