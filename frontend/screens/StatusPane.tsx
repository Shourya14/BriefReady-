"use client";

import { SAMPLE_STATUS_TASKS } from "@/lib/sampleData";

const STATUS_STYLE = {
  not_started: "bg-slate-100 text-slate-700",
  in_progress: "bg-sky-100 text-sky-800",
  waiting_for_client: "bg-amber-100 text-amber-800",
  done: "bg-emerald-100 text-emerald-800",
};

const STATUS_LABEL = {
  not_started: "Not started",
  in_progress: "In progress",
  waiting_for_client: "Waiting for client",
  done: "Done",
};

/**
 * Placeholder component — Owner: Shravani (frontend/screens/).
 * Uses sample data from API.md until wired to GET /projects/{id}/status/.
 */
export default function StatusPane() {
  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-semibold text-slate-900">Project Status</h3>
        <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[11px] text-slate-500">
          Sample · Shravani
        </span>
      </div>

      <div className="space-y-2">
        {SAMPLE_STATUS_TASKS.map((task) => (
          <div
            key={task.id}
            className="flex items-center justify-between rounded-xl border border-slate-200 bg-white p-3"
          >
            <span className="text-sm text-slate-800">{task.title}</span>
            <span
              className={`rounded-full px-2 py-0.5 text-[11px] font-medium ${STATUS_STYLE[task.status]}`}
            >
              {STATUS_LABEL[task.status]}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}
