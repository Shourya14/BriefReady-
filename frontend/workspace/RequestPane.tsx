"use client";

import { SAMPLE_REQUEST_TEXT } from "@/lib/sampleData";

interface RequestPaneProps {
  highlightedQuote?: string;
}

/**
 * Placeholder component — Owner: Shourya (frontend/workspace/).
 * Uses sample data from API.md until wired to GET /projects/{id}/sources/.
 */
export default function RequestPane({ highlightedQuote = "" }: RequestPaneProps) {
  const renderText = () => {
    if (!highlightedQuote) return SAMPLE_REQUEST_TEXT;
    const idx = SAMPLE_REQUEST_TEXT.toLowerCase().indexOf(
      highlightedQuote.toLowerCase()
    );
    if (idx === -1) return SAMPLE_REQUEST_TEXT;

    const before = SAMPLE_REQUEST_TEXT.slice(0, idx);
    const match = SAMPLE_REQUEST_TEXT.slice(idx, idx + highlightedQuote.length);
    const after = SAMPLE_REQUEST_TEXT.slice(idx + highlightedQuote.length);

    return (
      <>
        {before}
        <mark className="rounded bg-amber-200 px-0.5 text-slate-900">{match}</mark>
        {after}
      </>
    );
  };

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-semibold text-slate-900">Original Request</h3>
        <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[11px] text-slate-500">
          Sample · Shourya
        </span>
      </div>

      <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
        <div className="mb-2 flex items-center justify-between text-xs text-slate-500">
          <span>Source: Paste (unchanged)</span>
          <span>31 Dec 2026</span>
        </div>
        <p className="text-sm leading-relaxed text-slate-800">{renderText()}</p>
      </div>

      <p className="text-xs text-slate-500">
        Tip: In the Points tab, click a point with a quote to highlight its exact words
        here. Original messages stay unchanged.
      </p>
    </div>
  );
}
