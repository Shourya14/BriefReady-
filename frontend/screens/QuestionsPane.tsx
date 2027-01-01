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
  price: "bg-rose-50 text-rose-700 border-rose-200",
  deadline: "bg-amber-50 text-amber-800 border-amber-200",
  scope: "bg-blue-50 text-blue-700 border-blue-200",
  style: "bg-slate-100 text-slate-700 border-slate-200",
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
        <h3 className="text-sm font-semibold text-slate-800">
          Ranked Client Questions
        </h3>
        <div className="flex flex-wrap items-center gap-1.5">
          {isSignedIn && projectId && (
            <button
              type="button"
              onClick={handleGenerate}
              disabled={generating}
              className="inline-flex items-center gap-1 rounded-lg bg-slate-900 px-2.5 py-1 text-xs font-medium text-white hover:bg-slate-800 disabled:opacity-50"
            >
              {generating ? <Loader2 className="h-3 w-3 animate-spin" /> : <Sparkles className="h-3 w-3" />}
              Generate
            </button>
          )}
          <button
            type="button"
            onClick={handleCopyAll}
            disabled={questions.length === 0}
            className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-40"
          >
            {copied ? <Check className="h-3 w-3 text-emerald-600" /> : <Copy className="h-3 w-3" />}
            {copied ? "Copied" : "Copy"}
          </button>
          {isSignedIn && projectId && (
            <button
              type="button"
              onClick={handleDownloadPdf}
              disabled={questions.length === 0}
              className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-40"
            >
              <Download className="h-3 w-3" />
              PDF
            </button>
          )}
        </div>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
          {error}
        </div>
      )}

      {loading ? (
        <div className="flex items-center gap-2 py-6 text-xs text-slate-500">
          <Loader2 className="h-4 w-4 animate-spin" /> Loading questions...
        </div>
      ) : questions.length === 0 ? (
        <div className="rounded-xl border border-dashed border-slate-200 p-4 text-center text-xs text-slate-500">
          {isSignedIn
            ? "No questions yet. Analyse a client request or click Generate."
            : "Sign in to generate and answer questions."}
        </div>
      ) : (
        <div className="space-y-3">
          {questions.map((q) => {
            const cat = (q as QuestionItem & { category?: string }).category ?? "scope";
            return (
            <div
              key={q.id}
              className="rounded-xl border border-slate-200 bg-white p-3.5 shadow-xs"
            >
              <div className="flex items-center justify-between gap-2">
                <span
                  className={`rounded-full border px-2 py-0.5 text-[11px] font-medium capitalize ${
                    PRIORITY_COLORS[cat] ?? PRIORITY_COLORS.style
                  }`}
                >
                  #{q.priority} · {cat}
                </span>
                <div className="flex items-center gap-2">
                  <span className="text-[11px] capitalize text-slate-400">
                    {q.status}
                  </span>
                  {isSignedIn && (
                    <button
                      type="button"
                      onClick={() => {
                        setEditingId(q.id);
                        setEditDraft(q.text);
                      }}
                      className="text-slate-400 hover:text-slate-700"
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
                    className="w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm text-slate-800"
                  />
                  <div className="flex gap-2">
                    <button
                      type="button"
                      onClick={() => handleSaveEdit(q)}
                      disabled={savingId === q.id}
                      className="rounded-lg bg-slate-900 px-2.5 py-1 text-xs font-medium text-white"
                    >
                      Save
                    </button>
                    <button
                      type="button"
                      onClick={() => setEditingId(null)}
                      className="rounded-lg border border-slate-200 px-2.5 py-1 text-xs text-slate-600"
                    >
                      Cancel
                    </button>
                  </div>
                </div>
              ) : (
                <p className="mt-2 text-sm text-slate-800">{q.text}</p>
              )}

              {isSignedIn && (
                <div className="mt-2.5 flex gap-2">
                  <input
                    type="text"
                    placeholder="Paste client's answer..."
                    value={answerDrafts[q.id] ?? q.answer ?? ""}
                    onChange={(e) =>
                      setAnswerDrafts((prev) => ({ ...prev, [q.id]: e.target.value }))
                    }
                    className="flex-1 rounded-lg border border-slate-200 px-2.5 py-1 text-xs text-slate-700 placeholder:text-slate-400"
                  />
                  <button
                    type="button"
                    onClick={() => handleSaveAnswer(q)}
                    disabled={savingId === q.id}
                    className="rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-100"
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
