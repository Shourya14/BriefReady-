"use client";

import { SAMPLE_BRIEF } from "@/lib/sampleData";

interface BriefPaneProps {
  projectId: string | undefined;
}

/**
 * Placeholder component — Owner: Shravani (frontend/screens/).
 * Uses sample data from API.md until wired to GET /projects/{id}/briefs/.
 */
export default function BriefPane({ projectId: _projectId }: BriefPaneProps) {
  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-semibold text-slate-900">
          Brief v{SAMPLE_BRIEF.version} (Draft)
        </h3>
        <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[11px] text-slate-500">
          Sample · Shravani
        </span>
      </div>

      <div className="space-y-3 text-sm">
        <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
          <p className="text-xs font-semibold text-slate-500">Goal</p>
          <p className="mt-0.5 text-slate-800">{SAMPLE_BRIEF.goal}</p>
        </div>

        <div className="grid grid-cols-2 gap-2">
          <div className="rounded-xl border border-slate-200 bg-white p-3">
            <p className="text-xs text-slate-500">Deadline</p>
            <p className="font-medium text-amber-800">{SAMPLE_BRIEF.deadline}</p>
          </div>
          <div className="rounded-xl border border-slate-200 bg-white p-3">
            <p className="text-xs text-slate-500">Price</p>
            <p className="font-medium text-amber-800">{SAMPLE_BRIEF.price}</p>
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-3">
          <p className="text-xs font-semibold text-slate-500">Done means (proposal)</p>
          <ul className="mt-1 list-disc space-y-1 pl-4 text-xs text-slate-700">
            {SAMPLE_BRIEF.done_tests.map((test) => (
              <li key={test}>{test}</li>
            ))}
          </ul>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-3">
          <p className="text-xs font-semibold text-slate-500">Workflow steps</p>
          <ol className="mt-1 list-decimal space-y-1 pl-4 text-xs text-slate-700">
            {SAMPLE_BRIEF.workflow_steps.map((step) => (
              <li key={step}>{step}</li>
            ))}
          </ol>
        </div>
      </div>
    </div>
  );
}
