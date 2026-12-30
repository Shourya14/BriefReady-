"use client";

import { SAMPLE_CHANGES } from "@/lib/sampleData";

/**
 * Placeholder component — Owner: Shravani (frontend/screens/).
 * Uses sample data from API.md until wired to GET /projects/{id}/changes/.
 */
export default function ChangesPane() {
  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-semibold text-slate-900">Change Tracker</h3>
        <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[11px] text-slate-500">
          Sample · Shravani
        </span>
      </div>

      {SAMPLE_CHANGES.map((change) => (
        <div
          key={change.id}
          className="rounded-xl border border-slate-200 bg-white p-3 space-y-1.5"
        >
          <div className="flex items-center justify-between">
            <span className="rounded-full bg-amber-100 px-2 py-0.5 text-[11px] font-medium capitalize text-amber-800">
              {change.change_type}
            </span>
            <span className="text-[11px] capitalize text-slate-500">
              {change.approval_status}
            </span>
          </div>
          <p className="text-sm text-slate-900">{change.summary}</p>
          <p className="rounded bg-slate-100 px-2 py-1 text-xs text-slate-600">
            Quote: &ldquo;{change.quote}&rdquo;
          </p>
          <p className="text-xs text-slate-500">
            Est. {change.estimated_hours} hrs · INR {change.estimated_charge}
          </p>
        </div>
      ))}
    </div>
  );
}
