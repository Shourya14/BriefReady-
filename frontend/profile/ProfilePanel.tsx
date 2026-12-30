"use client";

import { SAMPLE_PROFILE } from "@/lib/sampleData";

interface ProfilePanelProps {
  onClose?: () => void;
}

/**
 * Placeholder component — Owner: Shourya (frontend/profile/).
 * Uses sample data from API.md until wired to GET/PUT /profiles/me/.
 */
export default function ProfilePanel({ onClose }: ProfilePanelProps) {
  return (
    <div className="space-y-4 rounded-2xl border border-slate-200 bg-white p-5">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-base font-semibold text-slate-900">Freelancer Profile</h2>
          <p className="text-xs text-slate-500">
            Shared across all your projects for Fit checks.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[11px] text-slate-500">
            Sample · Shourya
          </span>
          {onClose && (
            <button
              type="button"
              onClick={onClose}
              className="rounded-lg border border-slate-200 px-2.5 py-1 text-xs text-slate-600 hover:bg-slate-50"
            >
              Close
            </button>
          )}
        </div>
      </div>

      <div className="grid gap-3 text-sm sm:grid-cols-2">
        <div className="rounded-xl bg-slate-50 p-3">
          <p className="text-xs text-slate-500">Name</p>
          <p className="font-medium text-slate-900">{SAMPLE_PROFILE.display_name}</p>
        </div>
        <div className="rounded-xl bg-slate-50 p-3">
          <p className="text-xs text-slate-500">Rate &amp; minimum</p>
          <p className="font-medium text-slate-900">
            {SAMPLE_PROFILE.currency} {SAMPLE_PROFILE.hourly_rate}/hr · min{" "}
            {SAMPLE_PROFILE.currency} {SAMPLE_PROFILE.min_project_price}
          </p>
        </div>
        <div className="rounded-xl bg-slate-50 p-3">
          <p className="text-xs text-slate-500">Skills</p>
          <p className="font-medium text-slate-900">
            {SAMPLE_PROFILE.skills.join(", ")}
          </p>
        </div>
        <div className="rounded-xl bg-slate-50 p-3">
          <p className="text-xs text-slate-500">Availability</p>
          <p className="font-medium text-slate-900">
            {SAMPLE_PROFILE.weekly_available_hours} hrs/week
          </p>
        </div>
      </div>

      <p className="text-xs text-slate-500">
        Placeholder only — form editing and profile text/PDF import will be added in{" "}
        <code>frontend/profile/</code>.
      </p>
    </div>
  );
}
