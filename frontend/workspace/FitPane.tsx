"use client";

import { useCallback, useEffect, useState } from "react";
import {
  AlertCircle,
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  Clock,
  HelpCircle,
  Lightbulb,
  Loader2,
  RefreshCw,
} from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useWorkspace } from "@/lib/workspaceContext";
import {
  DEFAULT_WORKSPACE_PROJECT_ID,
  getWorkspaceSample,
  type FitReportSample,
} from "./sampleData";
import WorkspaceProjectSwitcher from "./WorkspaceProjectSwitcher";

export type FitViewState = "normal" | "loading" | "error" | "cannot_assess";

interface FitPaneProps {
  /** Optional project ID so each project shows strictly its own fit report and hours. */
  projectId?: string;
  /** Optional callback for jumping to the Questions tab when details are missing. */
  onOpenQuestions?: () => void;
  /** Optional prop for programmatically displaying loading/error/cannot-assess states. */
  viewState?: FitViewState;
  /** Optional retry handler when viewState is "error". */
  onRetry?: () => void;
}

const SUGGESTION_META: Record<
  FitReportSample["suggestion"],
  { label: string; style: string; description: string }
> = {
  accept: {
    label: "Accept",
    style: "border-outline bg-accent-mint text-on-surface",
    description: "Skills, budget, and deadline look healthy.",
  },
  ask_first: {
    label: "Ask first",
    style: "border-outline bg-accent-blue text-on-surface",
    description: "Clarify missing or risky points before accepting the project.",
  },
  consider_declining: {
    label: "Consider declining",
    style: "border-outline bg-accent-peach text-on-surface",
    description: "Major gaps or risks appear in this report.",
  },
};

function formatCurrency(amount: number, currency = "INR") {
  try {
    return new Intl.NumberFormat("en-IN", {
      style: "currency",
      currency,
      maximumFractionDigits: 0,
    }).format(amount);
  } catch {
    return `${currency} ${amount}`;
  }
}

function StatusBadge({ status, label }: { status: string; label: string }) {
  const styles: Record<string, string> = {
    match: "bg-accent-mint text-on-surface",
    ok: "bg-accent-mint text-on-surface",
    achievable: "bg-accent-mint text-on-surface",
    partial: "bg-accent-butter text-on-surface",
    tight: "bg-accent-butter text-on-surface",
    gap: "bg-accent-peach text-on-surface",
    underpriced: "bg-accent-peach text-on-surface",
    not_achievable: "bg-accent-peach text-on-surface",
    cannot_assess: "bg-accent-butter text-on-surface",
  };

  return (
    <span
      className={`shrink-0 rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${
        styles[status] ?? styles.cannot_assess
      }`}
    >
      {label}
    </span>
  );
}

/**
 * Project Fit Report UI — Owner: Shourya (frontend/workspace/).
 */
export default function FitPane({
  projectId,
  onOpenQuestions,
  viewState = "normal",
  onRetry,
}: FitPaneProps) {
  const { isSignedIn } = useWorkspace();
  const [sampleProjectId, setSampleProjectId] = useState(
    DEFAULT_WORKSPACE_PROJECT_ID
  );
  const effectiveProjectId = projectId ?? sampleProjectId;
  const bundle = isSignedIn ? undefined : getWorkspaceSample(effectiveProjectId);

  const [estimatedHours, setEstimatedHours] = useState<string>(
    bundle ? String(bundle.fit.default_estimated_hours) : "10"
  );
  const [liveFit, setLiveFit] = useState<FitReportSample | null>(null);
  const [liveLoading, setLiveLoading] = useState(false);
  const [liveError, setLiveError] = useState<string | null>(null);

  const fetchLiveFit = useCallback(
    async (hoursVal?: number) => {
      if (!isSignedIn || !projectId) return;
      setLiveLoading(true);
      setLiveError(null);
      try {
        const body =
          typeof hoursVal === "number" && !Number.isNaN(hoursVal) && hoursVal > 0
            ? { estimated_hours: hoursVal }
            : {};
        const data = await apiFetch<FitReportSample>(
          `/projects/${encodeURIComponent(projectId)}/fit/`,
          { method: "POST", body: JSON.stringify(body) }
        );
        setLiveFit(data);
      } catch (err) {
        setLiveError(
          err instanceof Error ? err.message : "Failed to load fit report."
        );
      } finally {
        setLiveLoading(false);
      }
    },
    [isSignedIn, projectId]
  );

  // Strictly reset hours whenever the active project changes.
  useEffect(() => {
    const nextBundle = getWorkspaceSample(effectiveProjectId);
    setEstimatedHours(
      nextBundle ? String(nextBundle.fit.default_estimated_hours) : "10"
    );
    setLiveFit(null);
    if (isSignedIn && projectId) {
      fetchLiveFit(10);
    }
  }, [effectiveProjectId, isSignedIn, projectId, fetchLiveFit]);

  if (isSignedIn && projectId) {
    if (liveLoading && !liveFit) {
      return (
        <div className="flex items-center gap-2 py-6 text-xs text-on-surface-muted">
          <Loader2 className="h-4 w-4 animate-spin" /> Running fit check...
        </div>
      );
    }
    if (liveError && !liveFit) {
      return (
        <div className="space-y-3 rounded-2xl border border-outline bg-accent-peach p-4 text-xs text-on-surface">
          <p>{liveError}</p>
          <button
            type="button"
            onClick={() => fetchLiveFit(Number(estimatedHours) || 10)}
            className="rounded-full bg-primary px-3.5 py-1.5 font-semibold text-on-primary hover:bg-primary-hover"
          >
            Retry
          </button>
        </div>
      );
    }
  }

  if (!bundle && !liveFit) {
    return (
      <div className="space-y-3">
        {!projectId && (
          <WorkspaceProjectSwitcher
            activeProjectId={effectiveProjectId}
            onChange={setSampleProjectId}
          />
        )}
        <div className="flex items-center justify-between">
          <h3 className="font-headline text-xl text-on-surface">Fit report</h3>
          <span className="rounded-full bg-surface-panel px-2.5 py-0.5 text-[11px] font-medium text-on-surface-muted">
            Sample data
          </span>
        </div>
        <div className="rounded-2xl border border-dashed border-outline-strong bg-surface-panel/60 p-4 text-xs text-on-surface-muted">
          No sample fit report is available for project ID{" "}
          <code className="rounded bg-surface px-1.5 py-0.5">
            {effectiveProjectId}
          </code>{" "}
          yet. Connect this screen to{" "}
          <code>POST /projects/{effectiveProjectId}/fit/</code> to load real
          results.
        </div>
      </div>
    );
  }

  const activeFit: FitReportSample =
    liveFit ??
    (viewState === "cannot_assess" ? bundle!.cannot_assess_fit : bundle!.fit);

  const sampleHours = activeFit.default_estimated_hours ?? 10;
  const parsedHours = Number(estimatedHours);
  const hoursDiffer =
    estimatedHours.trim() === "" ||
    Number.isNaN(parsedHours) ||
    parsedHours !== sampleHours;

  const suggestionInfo = SUGGESTION_META[activeFit.suggestion];
  const currency = activeFit.budget.currency ?? "INR";

  const skillsLabels: Record<FitReportSample["skills"]["status"], string> = {
    match: "Strong fit",
    partial: "Partial match",
    gap: "Skill gap",
    cannot_assess: "Cannot assess",
  };
  const budgetLabels: Record<FitReportSample["budget"]["status"], string> = {
    ok: "OK",
    underpriced: "Underpriced",
    cannot_assess: "Cannot assess",
  };
  const deadlineLabels: Record<FitReportSample["deadline"]["status"], string> = {
    achievable: "Achievable",
    tight: "Tight",
    not_achievable: "Not achievable",
    cannot_assess: "Cannot assess",
  };

  const hasCannotAssess =
    activeFit.skills.status === "cannot_assess" ||
    activeFit.budget.status === "cannot_assess" ||
    activeFit.deadline.status === "cannot_assess";

  return (
    <div className="space-y-4">
      {!projectId && (
        <WorkspaceProjectSwitcher
          activeProjectId={effectiveProjectId}
          onChange={setSampleProjectId}
        />
      )}

      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="min-w-0">
          <h3 className="font-headline text-xl text-on-surface">Fit report</h3>
          {bundle && !liveFit && (
            <p className="truncate text-[11px] text-on-surface-muted">
              {bundle.project_name} · {bundle.client_name}
            </p>
          )}
        </div>
        <div className="flex items-center gap-1.5">
          {!liveFit && (
            <span className="shrink-0 rounded-full bg-surface-panel px-2.5 py-0.5 text-[11px] font-medium text-on-surface-muted">
              Sample data
            </span>
          )}
          <span className="shrink-0 rounded-full bg-surface-panel px-2.5 py-0.5 text-[11px] font-semibold tabular-nums text-on-surface">
            {activeFit.completeness_score}% complete
          </span>
        </div>
      </div>

      {/* Loading state (prop-driven) */}
      {viewState === "loading" && (
        <div
          role="status"
          aria-live="polite"
          className="space-y-3 rounded-2xl border border-outline bg-surface-card p-4"
        >
          <div className="flex items-center gap-2 text-xs font-medium text-on-surface-muted">
            <Loader2 className="h-4 w-4 animate-spin" />
            Loading fit report...
          </div>
          <div className="space-y-2">
            <div className="h-14 animate-pulse rounded-xl bg-surface-panel" />
            <div className="h-14 animate-pulse rounded-xl bg-surface-panel" />
            <div className="h-14 animate-pulse rounded-xl bg-surface-panel" />
          </div>
        </div>
      )}

      {/* Error state (prop-driven) */}
      {viewState === "error" && (
        <div
          role="alert"
          className="space-y-3 rounded-2xl border border-outline bg-accent-peach p-4"
        >
          <div className="flex items-start gap-2">
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-primary" />
            <div>
              <p className="text-sm font-semibold text-on-surface">
                Could not load fit report
              </p>
              <p className="mt-0.5 text-xs text-on-surface-muted">
                The backend endpoint{" "}
                <code>POST /projects/{effectiveProjectId}/fit/</code> is
                unavailable.
              </p>
            </div>
          </div>
          {onRetry && (
            <button
              type="button"
              onClick={onRetry}
              className="inline-flex items-center gap-1.5 rounded-full border border-outline bg-surface-card px-3 py-1.5 text-xs font-semibold text-on-surface hover:bg-surface-panel"
            >
              <RefreshCw className="h-3.5 w-3.5" />
              Retry
            </button>
          )}
        </div>
      )}

      {/* Normal & Cannot assess views */}
      {(viewState === "normal" || viewState === "cannot_assess") && (
        <>
          {/* Estimated hours */}
          <div className="space-y-2 rounded-2xl border border-outline bg-surface-panel/70 p-3.5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <label
                htmlFor="fit-estimated-hours"
                className="text-xs font-semibold text-on-surface"
              >
                Estimated hours
              </label>
              <span className="text-[11px] text-on-surface-muted">
                Baseline: {sampleHours} hrs
              </span>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <input
                id="fit-estimated-hours"
                type="number"
                min="1"
                step="0.5"
                value={estimatedHours}
                onChange={(e) => setEstimatedHours(e.target.value)}
                className="w-24 rounded-xl border border-outline bg-surface-card px-3 py-1.5 text-sm text-on-surface focus:border-primary focus:outline-none"
              />
              {isSignedIn && projectId ? (
                <button
                  type="button"
                  onClick={() => fetchLiveFit(Number(estimatedHours) || 10)}
                  disabled={liveLoading}
                  className="rounded-full bg-primary px-3.5 py-1.5 text-xs font-semibold text-on-primary transition hover:bg-primary-hover disabled:opacity-50"
                >
                  {liveLoading ? "Checking..." : "Re-run fit"}
                </button>
              ) : (
                hoursDiffer && (
                  <button
                    type="button"
                    onClick={() => setEstimatedHours(String(sampleHours))}
                    className="rounded-full border border-outline bg-surface-card px-3 py-1.5 text-xs font-medium text-on-surface hover:bg-surface-panel"
                  >
                    Reset to {sampleHours} hrs
                  </button>
                )
              )}
            </div>

            <p
              className={`text-[11px] ${
                hoursDiffer
                  ? "rounded-lg bg-accent-butter px-2.5 py-1 font-medium text-on-surface"
                  : "text-on-surface-muted"
              }`}
            >
              {isSignedIn && projectId
                ? "Edit hours and click Re-run fit to recalculate budget and deadline."
                : `Amounts are for ${sampleHours} sample hours and do not update yet.`}
            </p>
          </div>

          {/* 3 Fit Cards (stacked cleanly in narrow panel & mobile) */}
          <div className="grid gap-3">
            {/* Skills */}
            <div className="paper-card rounded-2xl border border-outline bg-surface-card p-3.5">
              <div className="flex items-center justify-between gap-2">
                <div>
                  <p className="font-headline text-lg text-on-surface">Skills</p>
                  <div className="mt-1 h-0.5 w-6 rounded-full bg-primary" />
                </div>
                <StatusBadge
                  status={activeFit.skills.status}
                  label={skillsLabels[activeFit.skills.status]}
                />
              </div>
              <p className="mt-2.5 flex items-start gap-1.5 text-xs leading-relaxed text-on-surface-muted">
                {activeFit.skills.status === "match" ? (
                  <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-700" />
                ) : (
                  <HelpCircle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-on-surface-muted" />
                )}
                <span>{activeFit.skills.note}</span>
              </p>
            </div>

            {/* Budget */}
            <div className="paper-card rounded-2xl border border-outline bg-surface-card p-3.5">
              <div className="flex items-center justify-between gap-2">
                <div>
                  <p className="font-headline text-lg text-on-surface">Budget</p>
                  <div className="mt-1 h-0.5 w-6 rounded-full bg-primary" />
                </div>
                <StatusBadge
                  status={activeFit.budget.status}
                  label={budgetLabels[activeFit.budget.status]}
                />
              </div>

              {activeFit.budget.status === "cannot_assess" ? (
                <p className="mt-2.5 text-xs leading-relaxed text-on-surface-muted">
                  {activeFit.budget.note ??
                    "Cannot assess yet — budget is missing from the client's message."}
                </p>
              ) : (
                <div className="mt-2.5 space-y-1.5 text-xs text-on-surface">
                  <div className="flex justify-between">
                    <span className="text-on-surface-muted">Client budget</span>
                    <span className="font-semibold">
                      {activeFit.budget.client_budget != null
                        ? formatCurrency(activeFit.budget.client_budget, currency)
                        : "—"}
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-on-surface-muted">
                      Expected minimum ({sampleHours} hrs)
                    </span>
                    <span className="font-semibold">
                      {activeFit.budget.expected_min != null
                        ? formatCurrency(activeFit.budget.expected_min, currency)
                        : "—"}
                    </span>
                  </div>
                  {activeFit.budget.difference != null && (
                    <div className="flex justify-between border-t border-outline pt-1.5">
                      <span className="text-on-surface-muted">Difference</span>
                      <span
                        className={`font-semibold ${
                          activeFit.budget.difference < 0
                            ? "text-primary"
                            : "text-emerald-700"
                        }`}
                      >
                        {activeFit.budget.difference < 0 ? "-" : "+"}
                        {formatCurrency(
                          Math.abs(activeFit.budget.difference),
                          currency
                        )}
                      </span>
                    </div>
                  )}
                  {activeFit.budget.note && (
                    <p className="pt-1 text-[11px] text-on-surface-muted">
                      {activeFit.budget.note}
                    </p>
                  )}
                </div>
              )}
            </div>

            {/* Deadline */}
            <div className="paper-card rounded-2xl border border-outline bg-surface-card p-3.5">
              <div className="flex items-center justify-between gap-2">
                <div>
                  <p className="font-headline text-lg text-on-surface">Deadline</p>
                  <div className="mt-1 h-0.5 w-6 rounded-full bg-primary" />
                </div>
                <StatusBadge
                  status={activeFit.deadline.status}
                  label={deadlineLabels[activeFit.deadline.status]}
                />
              </div>

              {activeFit.deadline.status === "cannot_assess" ? (
                <p className="mt-2.5 flex items-start gap-1.5 text-xs leading-relaxed text-on-surface-muted">
                  <Clock className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                  <span>
                    {activeFit.deadline.note ??
                      "Cannot assess yet — exact delivery date is missing."}
                  </span>
                </p>
              ) : (
                <div className="mt-2.5 space-y-1.5 text-xs text-on-surface">
                  <div className="flex justify-between">
                    <span className="text-on-surface-muted">Due date</span>
                    <span className="font-semibold">
                      {activeFit.deadline.due_date ?? "To be confirmed"}
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-on-surface-muted">Available hours</span>
                    <span className="font-semibold">
                      {activeFit.deadline.available_hours != null
                        ? `${activeFit.deadline.available_hours} hrs/week`
                        : "—"}
                    </span>
                  </div>
                  {activeFit.deadline.note && (
                    <p className="pt-1 text-[11px] text-on-surface-muted">
                      {activeFit.deadline.note}
                    </p>
                  )}
                </div>
              )}
            </div>
          </div>

          {/* Risks */}
          {activeFit.risks.length > 0 && (
            <div className="rounded-2xl border border-outline bg-accent-butter/70 p-3.5">
              <p className="flex items-center gap-1.5 text-xs font-semibold text-on-surface">
                <AlertTriangle className="h-3.5 w-3.5 text-primary" />
                Risks
              </p>
              <ul className="mt-1.5 list-disc space-y-1 pl-4 text-xs leading-relaxed text-on-surface">
                {activeFit.risks.map((risk, idx) => (
                  <li key={`${effectiveProjectId}-risk-${idx}`}>{risk}</li>
                ))}
              </ul>
            </div>
          )}

          {/* Suggestion Banner (Stitch _5 style) */}
          <div className={`rounded-2xl border p-3.5 ${suggestionInfo.style}`}>
            <div className="flex items-start gap-2.5">
              <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-surface-card text-on-surface">
                <Lightbulb className="h-3.5 w-3.5" aria-hidden="true" />
              </div>
              <div className="min-w-0 flex-1">
                <p className="text-[11px] font-semibold uppercase tracking-wider text-on-surface-muted">
                  Suggestion · {suggestionInfo.label}
                </p>
                <p className="mt-1 text-xs leading-relaxed text-on-surface">
                  {suggestionInfo.description}
                </p>
                {hasCannotAssess && onOpenQuestions && (
                  <button
                    type="button"
                    onClick={onOpenQuestions}
                    className="mt-2.5 inline-flex items-center gap-1.5 rounded-full bg-primary px-3.5 py-1.5 text-xs font-semibold text-on-primary transition hover:bg-primary-hover"
                  >
                    Open Questions
                    <ArrowRight className="h-3.5 w-3.5" />
                  </button>
                )}
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
