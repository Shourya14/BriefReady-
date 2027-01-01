"use client";

import { useCallback, useEffect, useState } from "react";
import { Check, Copy, Download, Loader2, Pencil, Sparkles } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { createClient } from "@/lib/supabase/client";
import { SAMPLE_QUESTIONS_BY_PROJECT } from "@/lib/sampleData";
import { useWorkspace } from "@/lib/workspaceContext";
import type { QuestionItem } from "@/lib/types";

interface QuestionsPaneProps {
  projectId?: string | null;
}

const PRIORITY_COLORS: Record<string, string> = {
  price: "bg-accent-peach text-on-surface",
  price_deadline: "bg-accent-peach text-on-surface",
  deadline: "bg-accent-butter text-on-surface",
  scope: "bg-accent-blue text-on-surface",
  style: "bg-surface-panel text-on-surface-muted",
};

export default function QuestionsPane({ projectId }: QuestionsPaneProps) {
  const { isSignedIn } = useWorkspace();
  const [questions, setQuestions] = useState<QuestionItem[]>(() =>
    isSignedIn ? [] : (projectId ? SAMPLE_QUESTIONS_BY_PROJECT[projectId] ?? [] : [])
  );
  const [loading, setLoading] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editDraft, setEditDraft] = useState("");
  const [answerDrafts, setAnswerDrafts] = useState<Record<string, string>>({});
  const [savingId, setSavingId] = useState<string | null>(null);

  const loadQuestions = useCallback(async () => {
    if (!isSignedIn) {
      setQuestions(projectId ? SAMPLE_QUESTIONS_BY_PROJECT[projectId] ?? [] : []);
      return;
    }
    if (!projectId) {
      setQuestions([]);
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const data = await apiFetch<QuestionItem[]>(
        `/projects/${encodeURIComponent(projectId)}/questions/`
      );
      setQuestions(Array.isArray(data) ? data : []);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load questions.");
    } finally {
      setLoading(false);
    }
  }, [isSignedIn, projectId]);

  useEffect(() => {
    loadQuestions();
    const handleUpdated = () => loadQuestions();
    window.addEventListener("briefready:project-updated", handleUpdated);
    return () => window.removeEventListener("briefready:project-updated", handleUpdated);
  }, [loadQuestions]);

  async function handleGenerate() {
    if (!projectId || !isSignedIn) return;
    setGenerating(true);
    setError(null);
    try {
      await apiFetch(`/projects/${encodeURIComponent(projectId)}/questions/generate/`, {
        method: "POST",
      });
      await loadQuestions();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to generate questions.");
    } finally {
      setGenerating(false);
    }
  }

  async function handleSaveEdit(q: QuestionItem) {
    if (!projectId || !editDraft.trim()) return;
    setSavingId(q.id);
    try {
      const updated = await apiFetch<QuestionItem>(
        `/projects/${encodeURIComponent(projectId)}/questions/${encodeURIComponent(q.id)}/`,
        {
          method: "PATCH",
          body: JSON.stringify({ text: editDraft.trim() }),
        }
      );
      setQuestions((prev) => prev.map((item) => (item.id === q.id ? updated : item)));
      setEditingId(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save question.");
    } finally {
      setSavingId(null);
    }
  }

  async function handleSaveAnswer(q: QuestionItem) {
    if (!projectId) return;
    const answer = (answerDrafts[q.id] ?? q.answer ?? "").trim();
    if (!answer) return;
    setSavingId(q.id);
    try {
      const updated = await apiFetch<QuestionItem>(
        `/projects/${encodeURIComponent(projectId)}/questions/${encodeURIComponent(q.id)}/`,
        {
          method: "PATCH",
          body: JSON.stringify({ answer, status: "answered" }),
        }
      );
      setQuestions((prev) => prev.map((item) => (item.id === q.id ? updated : item)));
      window.dispatchEvent(
        new CustomEvent("briefready:project-updated", { detail: { projectId } })
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save answer.");
    } finally {
      setSavingId(null);
    }
  }

  function handleCopyAll() {
    const text = questions
      .map((q, i) => {
        const cat = (q as QuestionItem & { category?: string }).category ?? "scope";
        return `${i + 1}. [${cat}] ${q.text}${q.answer ? `\n   Answer: ${q.answer}` : ""}`;
      })
      .join("\n\n");
    navigator.clipboard?.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  }

  async function handleDownloadPdf() {
    if (!projectId) return;
    try {
      const base = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000/api/v1";
      const supabase = createClient();
      const session = supabase ? (await supabase.auth.getSession()).data.session : null;
      const res = await fetch(
        `${base}/projects/${encodeURIComponent(projectId)}/questions/export-pdf/`,
        {
          headers: session?.access_token
            ? { Authorization: `Bearer ${session.access_token}` }
            : {},
        }
      );
      if (!res.ok) throw new Error(`PDF export failed (${res.status})`);
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `questions-${projectId}.pdf`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to download PDF.");
    }
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="font-headline text-xl text-on-surface">
          Ranked questions
        </h3>
        <div className="flex flex-wrap items-center gap-1.5">
          {isSignedIn && projectId && (
            <button
              type="button"
              onClick={handleGenerate}
              disabled={generating}
              className="inline-flex items-center gap-1 rounded-full bg-frame-navy px-3 py-1 text-xs font-semibold text-on-frame-navy transition hover:opacity-90 disabled:opacity-50"
            >
              {generating ? <Loader2 className="h-3 w-3 animate-spin" /> : <Sparkles className="h-3 w-3" />}
              Generate
            </button>
          )}
          <button
            type="button"
            onClick={handleCopyAll}
            disabled={questions.length === 0}
            className="inline-flex items-center gap-1 rounded-full border border-outline bg-surface-card px-2.5 py-1 text-xs font-medium text-on-surface hover:bg-surface-panel disabled:opacity-40"
          >
            {copied ? <Check className="h-3 w-3 text-emerald-700" /> : <Copy className="h-3 w-3" />}
            {copied ? "Copied" : "Copy"}
          </button>
          {isSignedIn && projectId && (
            <button
              type="button"
              onClick={handleDownloadPdf}
              disabled={questions.length === 0}
              className="inline-flex items-center gap-1 rounded-full border border-outline bg-surface-card px-2.5 py-1 text-xs font-medium text-on-surface hover:bg-surface-panel disabled:opacity-40"
            >
              <Download className="h-3 w-3" />
              PDF
            </button>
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
          <Loader2 className="h-4 w-4 animate-spin" /> Loading questions...
        </div>
      ) : questions.length === 0 ? (
        <div className="rounded-2xl border border-dashed border-outline-strong bg-surface-panel/60 p-5 text-center text-xs text-on-surface-muted">
          {isSignedIn
            ? "No questions yet. Analyse a client request or click Generate."
            : "No sample questions for this project."}
        </div>
      ) : (
        <div className="space-y-3">
          {questions.map((q) => {
            const cat = (q as QuestionItem & { category?: string }).category ?? "scope";
            return (
            <div
              key={q.id}
              className="paper-card rounded-2xl border border-outline bg-surface-card p-3.5"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span
                  className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold capitalize ${
                    PRIORITY_COLORS[cat] ?? PRIORITY_COLORS[q.priority] ?? PRIORITY_COLORS.style
                  }`}
                >
                  {q.priority.replace("_", " ")} · {cat}
                </span>
                <div className="flex items-center gap-2">
                  <span className="text-[11px] capitalize text-on-surface-muted">
                    {q.status}
                  </span>
                  {isSignedIn && (
                    <button
                      type="button"
                      onClick={() => {
                        setEditingId(q.id);
                        setEditDraft(q.text);
                      }}
                      className="text-on-surface-muted hover:text-on-surface"
                      title="Edit question"
                    >
                      <Pencil className="h-3.5 w-3.5" />
                    </button>
                  )}
                </div>
              </div>

              {editingId === q.id ? (
                <div className="mt-2 space-y-2">
                  <textarea
                    value={editDraft}
                    onChange={(e) => setEditDraft(e.target.value)}
                    rows={2}
                    className="w-full rounded-xl border border-outline bg-surface px-3 py-2 text-sm text-on-surface focus:border-primary focus:outline-none"
                  />
                  <div className="flex gap-2">
                    <button
                      type="button"
                      onClick={() => handleSaveEdit(q)}
                      disabled={savingId === q.id}
                      className="rounded-full bg-primary px-3 py-1 text-xs font-semibold text-on-primary hover:bg-primary-hover"
                    >
                      Save
                    </button>
                    <button
                      type="button"
                      onClick={() => setEditingId(null)}
                      className="rounded-full border border-outline px-3 py-1 text-xs text-on-surface hover:bg-surface-panel"
                    >
                      Cancel
                    </button>
                  </div>
                </div>
              ) : (
                <p className="mt-2 text-sm leading-relaxed text-on-surface">{q.text}</p>
              )}

              {isSignedIn && (
                <div className="mt-2.5 flex flex-wrap gap-2">
                  <input
                    type="text"
                    placeholder="Paste client's answer..."
                    value={answerDrafts[q.id] ?? q.answer ?? ""}
                    onChange={(e) =>
                      setAnswerDrafts((prev) => ({ ...prev, [q.id]: e.target.value }))
                    }
                    className="min-w-0 flex-1 rounded-xl border border-outline bg-surface px-3 py-1.5 text-xs text-on-surface placeholder:text-on-surface-muted focus:border-primary focus:outline-none"
                  />
                  <button
                    type="button"
                    onClick={() => handleSaveAnswer(q)}
                    disabled={savingId === q.id}
                    className="shrink-0 rounded-full border border-outline bg-surface-panel px-3 py-1.5 text-xs font-semibold text-on-surface hover:bg-surface"
                  >
                    Save Answer
                  </button>
                </div>
              )}
            </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
