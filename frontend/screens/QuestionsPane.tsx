"use client";

import { SAMPLE_QUESTIONS } from "@/lib/sampleData";

const PRIORITY_BADGE = {
  price_deadline: "bg-rose-100 text-rose-800",
  scope: "bg-amber-100 text-amber-800",
  style: "bg-sky-100 text-sky-800",
};

const PRIORITY_LABEL = {
  price_deadline: "Price / Deadline",
  scope: "Scope",
  style: "Style",
};

interface QuestionsPaneProps {
  projectId: string | undefined;
}

/**
 * Placeholder component — Owner: Shravani (frontend/screens/).
 * Uses sample data from API.md until wired to GET /projects/{id}/questions/.
 */
export default function QuestionsPane({ projectId: _projectId }: QuestionsPaneProps) {
  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-semibold text-slate-900">Questions for Client</h3>
        <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[11px] text-slate-500">
          Sample · Shravani
        </span>
      </div>

      <div className="space-y-2">
        {SAMPLE_QUESTIONS.map((q) => (
          <div
            key={q.id}
            className="rounded-xl border border-slate-200 bg-white p-3"
          >
            <span
              className={`inline-block rounded-full px-2 py-0.5 text-[11px] font-medium ${PRIORITY_BADGE[q.priority]}`}
            >
              {PRIORITY_LABEL[q.priority]}
            </span>
            <p className="mt-1.5 text-sm text-slate-900">{q.text}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
