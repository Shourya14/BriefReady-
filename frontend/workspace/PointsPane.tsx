"use client";

import { SAMPLE_POINTS } from "@/lib/sampleData";

interface PointsPaneProps {
  onSelectQuote?: (quote: string) => void;
}

const LABEL_STYLES = {
  confirmed: "bg-emerald-100 text-emerald-800 border-emerald-200",
  unclear: "bg-amber-100 text-amber-800 border-amber-200",
  missing: "bg-rose-100 text-rose-800 border-rose-200",
};

/**
 * Placeholder component — Owner: Shourya (frontend/workspace/).
 * Uses sample data from API.md until wired to GET /projects/{id}/points/.
 */
export default function PointsPane({ onSelectQuote }: PointsPaneProps) {
  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-semibold text-slate-900">Extracted Points</h3>
        <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[11px] text-slate-500">
          Sample · Shourya
        </span>
      </div>

      <p className="text-xs text-slate-500">
        Nothing is marked <strong>Confirmed</strong> without the client&apos;s own words
        behind it.
      </p>

      <div className="space-y-2">
        {SAMPLE_POINTS.map((point) => (
          <button
            key={point.id}
            type="button"
            onClick={() => point.quote && onSelectQuote?.(point.quote)}
            className="w-full rounded-xl border border-slate-200 bg-white p-3 text-left transition hover:border-slate-300 hover:bg-slate-50"
          >
            <div className="flex items-center justify-between gap-2">
              <span className="text-xs font-medium text-slate-500">{point.category}</span>
              <span
                className={`rounded-full border px-2 py-0.5 text-[11px] font-medium capitalize ${LABEL_STYLES[point.label]}`}
              >
                {point.label}
              </span>
            </div>
            <p className="mt-1 text-sm text-slate-900">{point.text}</p>
            {point.quote && (
              <p className="mt-1.5 rounded bg-slate-100 px-2 py-1 text-xs text-slate-600">
                Quote: &ldquo;{point.quote}&rdquo;
              </p>
            )}
          </button>
        ))}
      </div>
    </div>
  );
}
