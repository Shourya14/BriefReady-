"use client";

/**
 * Placeholder component — Owner: Shourya (frontend/workspace/).
 * Uses sample data from API.md until wired to POST /projects/{id}/fit/.
 */
export default function FitPane() {
  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-semibold text-slate-900">Project Fit Report</h3>
        <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[11px] text-slate-500">
          Sample · Shourya
        </span>
      </div>

      <div className="grid gap-2">
        <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-3">
          <p className="text-xs font-semibold text-emerald-900">Skills</p>
          <p className="mt-0.5 text-sm text-emerald-800">
            Match — Logo design fits your profile.
          </p>
        </div>

        <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
          <p className="text-xs font-semibold text-slate-700">Budget</p>
          <p className="mt-0.5 text-sm text-slate-600">
            Cannot assess yet — budget is missing. Check Questions tab.
          </p>
        </div>

        <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
          <p className="text-xs font-semibold text-slate-700">Deadline</p>
          <p className="mt-0.5 text-sm text-slate-600">
            Cannot assess yet — &ldquo;soon&rdquo; has no date.
          </p>
        </div>
      </div>

      <div className="rounded-xl border border-amber-200 bg-amber-50 p-3">
        <p className="text-xs font-semibold text-amber-900">Suggestion</p>
        <p className="mt-0.5 text-sm font-medium text-amber-900">Ask first</p>
        <p className="mt-1 text-xs text-amber-800">
          Completeness score (40%) is kept separate from this fit decision.
        </p>
      </div>
    </div>
  );
}
