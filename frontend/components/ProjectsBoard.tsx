"use client";

import { useState } from "react";
import {
  ChevronRight,
  FolderOpen,
  FolderPlus,
  MessageSquarePlus,
  Search,
} from "lucide-react";
import { PROJECT_TYPES } from "@/lib/sampleData";
import type { ApiChat, ApiProject, ProjectSummary, ProjectType } from "@/lib/types";

export interface BoardProjectItem {
  id: string;
  name: string;
  client_name: string;
  project_type: ProjectType;
  completeness_score: number;
  status?: ApiProject["status"];
  updated_at?: string;
}

interface ProjectsBoardProps {
  isSignedIn: boolean;
  projects: BoardProjectItem[];
  unassignedChats: ApiChat[];
  loading: boolean;
  error: string | null;
  search: string;
  onSearchChange: (value: string) => void;
  onOpenProject: (projectId: string) => void;
  onOpenHomeChat: (chatId: string) => void;
  onNewProject: () => void;
  onNewChat: () => void;
  onRetry: () => void;
  creatingChat?: boolean;
}

const STATUS_META: Record<
  ApiProject["status"],
  { label: string; pillClass: string; dotClass: string }
> = {
  draft: {
    label: "Draft",
    pillClass: "bg-accent-butter text-on-surface",
    dotClass: "bg-accent-butter",
  },
  active: {
    label: "Active",
    pillClass: "bg-accent-blue text-on-surface",
    dotClass: "bg-accent-blue",
  },
  agreed: {
    label: "Agreed",
    pillClass: "bg-accent-mint text-on-surface",
    dotClass: "bg-accent-mint",
  },
  completed: {
    label: "Completed",
    pillClass: "bg-accent-mint text-on-surface",
    dotClass: "bg-accent-mint",
  },
  archived: {
    label: "Archived",
    pillClass: "bg-surface-panel text-on-surface-muted",
    dotClass: "bg-surface-panel",
  },
};

function getProjectTypeLabel(type: ProjectType): string {
  return PROJECT_TYPES.find((t) => t.value === type)?.label ?? "Other";
}

function formatUpdatedDate(iso?: string): string | null {
  if (!iso) return null;
  const parsed = new Date(iso);
  if (Number.isNaN(parsed.getTime())) return null;
  return parsed.toLocaleDateString(undefined, {
    month: "short",
    day: "numeric",
    year: "numeric",
  });
}

export function mapSampleProjectsToBoard(
  samples: ProjectSummary[]
): BoardProjectItem[] {
  return samples.map((p) => ({
    id: p.id,
    name: p.name,
    client_name: p.client_name,
    project_type: p.project_type,
    completeness_score: p.completeness_score,
  }));
}

export function mapApiProjectsToBoard(
  apiProjects: ApiProject[]
): BoardProjectItem[] {
  return apiProjects.map((p) => ({
    id: p.id,
    name: p.name,
    client_name: p.client_name,
    project_type: p.project_type,
    completeness_score: p.completeness_score ?? 0,
    status: p.status,
    updated_at: p.updated_at,
  }));
}

export default function ProjectsBoard({
  isSignedIn,
  projects,
  unassignedChats,
  loading,
  error,
  search,
  onSearchChange,
  onOpenProject,
  onOpenHomeChat,
  onNewProject,
  onNewChat,
  onRetry,
  creatingChat = false,
}: ProjectsBoardProps) {
  const [draggedProjectId, setDraggedProjectId] = useState<string | null>(null);
  const [isDropActive, setIsDropActive] = useState(false);

  const countLabel = isSignedIn
    ? `${projects.length} ${projects.length === 1 ? "project" : "projects"}`
    : `${projects.length} sample`;

  const useFannedDesktop = projects.length > 0 && projects.length <= 3;

  function handleCardKeyDown(
    e: React.KeyboardEvent<HTMLElement>,
    projectId: string
  ) {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      onOpenProject(projectId);
    }
  }

  function renderCardBody(project: BoardProjectItem, compactMobile = false) {
    const typeLabel = getProjectTypeLabel(project.project_type);
    const updatedLabel = formatUpdatedDate(project.updated_at);
    const statusInfo = project.status ? STATUS_META[project.status] : null;
    const score = Math.max(0, Math.min(100, project.completeness_score));

    return (
      <>
        <div className={compactMobile ? "mb-2" : "mb-5"}>
          <div className="mb-1.5 flex items-center justify-between gap-2">
            <span className="truncate text-xs font-semibold tracking-wide text-on-surface-muted">
              {project.client_name || "No client"}
            </span>
            {compactMobile ? (
              <ChevronRight
                className="h-4 w-4 shrink-0 text-on-surface-muted"
                aria-hidden="true"
              />
            ) : (
              <span
                className={`h-2 w-2 shrink-0 rounded-full border border-outline ${
                  statusInfo ? statusInfo.dotClass : "bg-accent-butter"
                }`}
                aria-hidden="true"
              />
            )}
          </div>

          <h2 className="font-headline text-2xl leading-tight text-on-surface">
            {project.name}
          </h2>
          <div className="mt-2 h-0.5 w-10 rounded-full bg-primary" />
          <p className="mt-3 text-xs leading-relaxed text-on-surface-muted">
            {typeLabel}
            {updatedLabel ? ` · Updated ${updatedLabel}` : ""}
          </p>
        </div>

        <div className="border-t border-outline pt-3">
          <div className="mb-2 flex items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              {statusInfo ? (
                <span
                  className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${statusInfo.pillClass}`}
                >
                  {statusInfo.label}
                </span>
              ) : (
                <span className="inline-flex items-center rounded-full bg-accent-butter px-2.5 py-0.5 text-[11px] font-semibold text-on-surface">
                  Sample
                </span>
              )}
              <span className="text-xs font-medium tabular-nums text-on-surface">
                {score}%
              </span>
            </div>
            {compactMobile && (
              <span className="text-xs font-semibold text-primary">
                Tap to open
              </span>
            )}
          </div>
          <div className="h-1.5 w-full overflow-hidden rounded-full bg-surface-panel">
            <div
              className="h-full rounded-full bg-primary transition-all"
              style={{ width: `${score}%` }}
            />
          </div>
        </div>
      </>
    );
  }

  return (
    <div className="flex-1 overflow-y-auto bg-surface px-4 py-5 sm:px-6 lg:px-8 lg:py-8">
      <div className="mx-auto max-w-[1200px]">
        <section
          aria-labelledby="projects-board-title"
          className="rounded-3xl bg-frame-navy p-3 sm:p-5 lg:p-7"
        >
          <div className="rounded-2xl border border-outline bg-surface p-5 sm:p-8 lg:p-10">
            {/* Header */}
            <div className="mb-6 flex flex-wrap items-end justify-between gap-4 border-b border-outline pb-5">
              <div>
                <h1
                  id="projects-board-title"
                  className="font-display text-3xl text-on-surface sm:text-4xl lg:text-[44px] lg:leading-[50px]"
                >
                  Your projects
                </h1>
                <p className="mt-1 text-sm text-on-surface-muted lg:hidden">
                  Tap a notebook card to open it.
                </p>
                <p className="mt-1 hidden text-sm text-on-surface-muted lg:block">
                  Drag a project card to the desk on the right, or click any card
                  to open it.
                </p>
              </div>

              <div className="flex flex-wrap items-center gap-2.5">
                <div className="relative">
                  <Search className="pointer-events-none absolute left-3 top-2.5 h-3.5 w-3.5 text-on-surface-muted" />
                  <input
                    type="text"
                    value={search}
                    onChange={(e) => onSearchChange(e.target.value)}
                    placeholder="Search projects..."
                    aria-label="Search projects"
                    className="w-44 rounded-full border border-outline bg-surface-card py-1.5 pl-8 pr-3 text-xs text-on-surface placeholder:text-on-surface-muted focus:border-primary focus:outline-none sm:w-56"
                  />
                </div>
                <span
                  role="status"
                  className="inline-flex items-center rounded-full bg-accent-peach px-3 py-1 text-xs font-semibold tabular-nums text-on-surface"
                >
                  {countLabel}
                </span>
              </div>
            </div>

            {/* Loading / Error / Empty */}
            {loading && (
              <div className="py-16 text-center text-sm text-on-surface-muted">
                Loading projects...
              </div>
            )}

            {!loading && error && (
              <div className="mx-auto max-w-md rounded-2xl border border-outline bg-accent-peach p-5 text-center">
                <p className="text-sm text-on-surface">{error}</p>
                <button
                  type="button"
                  onClick={onRetry}
                  className="mt-3 rounded-full bg-primary px-4 py-1.5 text-xs font-semibold text-on-primary hover:bg-primary-hover"
                >
                  Retry
                </button>
              </div>
            )}

            {!loading && !error && projects.length === 0 && (
              <div className="rounded-2xl border border-dashed border-outline-strong bg-surface-panel/60 p-8 text-center">
                <p className="font-headline text-2xl text-on-surface">
                  {search.trim()
                    ? "No matching projects"
                    : "No projects yet"}
                </p>
                <p className="mt-1 text-sm text-on-surface-muted">
                  {search.trim()
                    ? "Try a different search term or clear your filter."
                    : "Create your first project or start a quick home chat."}
                </p>
                <div className="mt-5 flex flex-wrap justify-center gap-3">
                  <button
                    type="button"
                    onClick={onNewProject}
                    className="inline-flex items-center gap-1.5 rounded-full bg-primary px-4 py-2 text-xs font-semibold text-on-primary hover:bg-primary-hover"
                  >
                    <FolderPlus className="h-3.5 w-3.5" />
                    New project
                  </button>
                  <button
                    type="button"
                    disabled={isSignedIn && creatingChat}
                    onClick={onNewChat}
                    className="inline-flex items-center gap-1.5 rounded-full border border-outline bg-surface-card px-4 py-2 text-xs font-semibold text-on-surface hover:bg-surface-panel disabled:opacity-50"
                  >
                    <MessageSquarePlus className="h-3.5 w-3.5" />
                    New chat
                  </button>
                </div>
              </div>
            )}

            {/* Mobile Cards (< lg) */}
            {!loading && !error && projects.length > 0 && (
              <div className="flex flex-col gap-4 lg:hidden">
                {projects.map((project) => (
                  <button
                    key={project.id}
                    type="button"
                    onClick={() => onOpenProject(project.id)}
                    className="paper-card block w-full cursor-pointer rounded-2xl border border-outline bg-surface-card p-4 text-left transition-transform active:scale-[0.99]"
                  >
                    {renderCardBody(project, true)}
                  </button>
                ))}
              </div>
            )}

            {/* Desktop Split Workspace (lg+) */}
            {!loading && !error && projects.length > 0 && (
              <div className="hidden lg:grid lg:grid-cols-12 lg:items-center lg:gap-8">
                <div className="lg:col-span-7">
                  {useFannedDesktop ? (
                    <div className="relative mx-auto flex min-h-[360px] w-full max-w-[560px] items-center justify-center py-4">
                      {projects.map((project, index) => {
                        const fanClassesByCount: Record<number, string[]> = {
                          1: ["left-1/2 top-6 z-20 -translate-x-1/2 origin-bottom rotate-0"],
                          2: [
                            "left-1/2 top-8 z-10 -translate-x-[88%] origin-bottom-left -rotate-4",
                            "left-1/2 top-4 z-20 -translate-x-[12%] origin-bottom-right rotate-3",
                          ],
                          3: [
                            "left-1/2 top-10 z-10 -translate-x-[112%] origin-bottom-left -rotate-6",
                            "left-1/2 top-4 z-20 -translate-x-1/2 origin-bottom -rotate-1",
                            "left-1/2 top-12 z-30 translate-x-[12%] origin-bottom-right rotate-6",
                          ],
                        };
                        const fanClasses =
                          fanClassesByCount[projects.length]?.[index] ?? "";

                        return (
                          <article
                            key={project.id}
                            role="button"
                            tabIndex={0}
                            draggable
                            onClick={() => onOpenProject(project.id)}
                            onKeyDown={(e) => handleCardKeyDown(e, project.id)}
                            onDragStart={(e) => {
                              setDraggedProjectId(project.id);
                              e.dataTransfer.setData("text/plain", project.id);
                              e.dataTransfer.effectAllowed = "move";
                            }}
                            onDragEnd={() => {
                              setDraggedProjectId(null);
                              setIsDropActive(false);
                            }}
                            className={`paper-card absolute w-60 cursor-pointer select-none rounded-2xl border border-outline bg-surface-card p-5 transition-transform duration-200 hover:z-40 hover:-translate-y-4 hover:rotate-0 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary ${fanClasses}`}
                          >
                            {renderCardBody(project, false)}
                          </article>
                        );
                      })}
                    </div>
                  ) : (
                    <div className="grid grid-cols-2 gap-4">
                      {projects.map((project) => (
                        <article
                          key={project.id}
                          role="button"
                          tabIndex={0}
                          draggable
                          onClick={() => onOpenProject(project.id)}
                          onKeyDown={(e) => handleCardKeyDown(e, project.id)}
                          onDragStart={(e) => {
                            setDraggedProjectId(project.id);
                            e.dataTransfer.setData("text/plain", project.id);
                            e.dataTransfer.effectAllowed = "move";
                          }}
                          onDragEnd={() => {
                            setDraggedProjectId(null);
                            setIsDropActive(false);
                          }}
                          className="paper-card cursor-pointer select-none rounded-2xl border border-outline bg-surface-card p-5 transition-transform duration-200 hover:-translate-y-1 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary"
                        >
                          {renderCardBody(project, false)}
                        </article>
                      ))}
                    </div>
                  )}
                </div>

                {/* Desktop Dropzone Desk */}
                <div className="lg:col-span-5">
                  <div
                    onDragOver={(e) => {
                      e.preventDefault();
                      e.dataTransfer.dropEffect = "move";
                      setIsDropActive(true);
                    }}
                    onDragLeave={() => setIsDropActive(false)}
                    onDrop={(e) => {
                      e.preventDefault();
                      setIsDropActive(false);
                      const droppedId =
                        e.dataTransfer.getData("text/plain") || draggedProjectId;
                      setDraggedProjectId(null);
                      if (droppedId) {
                        onOpenProject(droppedId);
                      }
                    }}
                    className={`flex min-h-[340px] flex-col items-center justify-center rounded-2xl border-2 border-dashed p-8 text-center transition-colors ${
                      isDropActive
                        ? "border-primary bg-accent-peach/50"
                        : "border-outline-strong bg-surface-panel/60"
                    }`}
                  >
                    <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-2xl bg-accent-peach text-primary">
                      <FolderOpen className="h-5 w-5" aria-hidden="true" />
                    </div>
                    <h2 className="font-headline text-2xl text-on-surface">
                      Drop a project here to open it
                    </h2>
                    <p className="mt-2 max-w-xs text-xs leading-relaxed text-on-surface-muted">
                      Drag any notebook card from the left, or click a card
                      directly to open it.
                    </p>
                  </div>
                </div>
              </div>
            )}

            {/* Home Chats / Quick Chat Bar */}
            <div className="mt-8 flex flex-wrap items-center justify-between gap-3 border-t border-outline pt-5">
              <div className="flex flex-wrap items-center gap-2">
                <span className="text-xs font-semibold uppercase tracking-wider text-on-surface-muted">
                  Home chats
                </span>
                {isSignedIn && unassignedChats.length > 0 ? (
                  unassignedChats.map((chat) => (
                    <button
                      key={chat.id}
                      type="button"
                      onClick={() => onOpenHomeChat(chat.id)}
                      className="rounded-full border border-outline bg-surface-card px-3 py-1 text-xs font-medium text-on-surface transition hover:border-primary hover:bg-surface-panel"
                    >
                      {chat.title}
                    </button>
                  ))
                ) : (
                  <span className="text-xs text-on-surface-muted">
                    Start a chat without picking a project first.
                  </span>
                )}
              </div>

              <button
                type="button"
                disabled={isSignedIn && creatingChat}
                onClick={onNewChat}
                className="inline-flex items-center gap-1.5 rounded-full border border-outline bg-surface-card px-3.5 py-1.5 text-xs font-semibold text-on-surface transition hover:bg-surface-panel disabled:opacity-50"
              >
                <MessageSquarePlus className="h-3.5 w-3.5 text-primary" />
                {creatingChat ? "Creating..." : "New chat"}
              </button>
            </div>
          </div>
        </section>
      </div>
    </div>
  );
}
