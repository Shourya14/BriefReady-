"use client";

import { useState } from "react";
import { Mic, Paperclip, Send } from "lucide-react";
import { ACTION_MENU, PROJECT_TYPES, SAMPLE_MESSAGES } from "@/lib/sampleData";
import type { ActionKey, ProjectType, TabKey } from "@/lib/types";

interface ChatPanelProps {
  projectId: string | null;
  projectType: ProjectType;
  onProjectTypeChange: (value: ProjectType) => void;
  onActionSelect: (tab: TabKey) => void;
}

/**
 * Placeholder component — Owner: Shravani (frontend/chat/).
 * Uses sample data from API.md until wired to chat/AI endpoints.
 */
export default function ChatPanel({
  projectId: _projectId,
  projectType,
  onProjectTypeChange,
  onActionSelect,
}: ChatPanelProps) {
  const [draft, setDraft] = useState("");
  const [action, setAction] = useState<ActionKey>("analyse_request");

  function handleSend(e: React.FormEvent) {
    e.preventDefault();
    const chosen = ACTION_MENU.find((item) => item.value === action);
    if (chosen) {
      onActionSelect(chosen.opensTab);
    }
    setDraft("");
  }

  return (
    <div className="flex h-full flex-col">
      {/* Sample chat thread */}
      <div className="flex-1 space-y-4 overflow-y-auto p-4 sm:p-6">
        <div className="mx-auto max-w-2xl space-y-4">
          <div className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs text-slate-600">
            <strong>Notice:</strong> When AI analysis is connected, pasted text will be
            sent to Gemini. Remove passwords and ID numbers first.{" "}
            <span className="ml-1 rounded-full bg-white px-2 py-0.5 text-[11px] text-slate-500">
              Sample · Shravani
            </span>
          </div>

          {SAMPLE_MESSAGES.map((msg) => (
            <div
              key={msg.id}
              className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}
            >
              <div
                className={`max-w-[85%] rounded-2xl px-4 py-3 text-sm leading-relaxed ${
                  msg.role === "user"
                    ? "bg-slate-900 text-white"
                    : "border border-slate-200 bg-white text-slate-800"
                }`}
              >
                <p>{msg.content}</p>
                <p
                  className={`mt-1 text-[11px] ${
                    msg.role === "user" ? "text-slate-300" : "text-slate-400"
                  }`}
                >
                  {msg.timestamp}
                </p>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Message composer */}
      <form
        onSubmit={handleSend}
        className="border-t border-slate-200 bg-white p-3 sm:p-4"
      >
        <div className="mx-auto max-w-2xl space-y-2">
          <div className="flex flex-wrap items-center gap-2">
            <select
              aria-label="Project type"
              value={projectType}
              onChange={(e) => onProjectTypeChange(e.target.value as ProjectType)}
              className="rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs text-slate-700"
            >
              {PROJECT_TYPES.map((type) => (
                <option key={type.value} value={type.value}>
                  {type.label}
                </option>
              ))}
            </select>

            <select
              aria-label="Action menu"
              value={action}
              onChange={(e) => {
                const next = e.target.value as ActionKey;
                setAction(next);
                const item = ACTION_MENU.find((entry) => entry.value === next);
                if (item) onActionSelect(item.opensTab);
              }}
              className="rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs text-slate-700"
            >
              {ACTION_MENU.map((item) => (
                <option key={item.value} value={item.value}>
                  {item.label}
                </option>
              ))}
            </select>
          </div>

          <div className="flex items-end gap-2 rounded-2xl border border-slate-300 bg-white p-2 focus-within:border-slate-500">
            <button
              type="button"
              title="Attach PDF or text file (coming soon)"
              className="rounded-lg p-2 text-slate-500 hover:bg-slate-100 hover:text-slate-800"
            >
              <Paperclip className="h-4 w-4" />
            </button>

            <textarea
              rows={2}
              value={draft}
              onChange={(e) => setDraft(e.target.value)}
              placeholder="Paste a client message or ask a question..."
              className="max-h-32 flex-1 resize-none bg-transparent py-1.5 text-sm text-slate-900 placeholder:text-slate-400 focus:outline-none"
            />

            <button
              type="button"
              title="Voice input (coming soon)"
              className="rounded-lg p-2 text-slate-500 hover:bg-slate-100 hover:text-slate-800"
            >
              <Mic className="h-4 w-4" />
            </button>

            <button
              type="submit"
              title="Send (opens selected tab in skeleton)"
              className="rounded-xl bg-slate-900 p-2 text-white hover:bg-slate-800"
            >
              <Send className="h-4 w-4" />
            </button>
          </div>
        </div>
      </form>
    </div>
  );
}
