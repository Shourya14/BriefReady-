"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  ArrowLeft,
  Download,
  FolderPlus,
  LogIn,
  LogOut,
  Menu,
  MessageSquarePlus,
  PanelRight,
  Plus,
  Search,
  Trash2,
  User,
  X,
} from "lucide-react";
import ChatPanel from "@/chat/ChatPanel";
import ProjectsBoard, {
  mapApiProjectsToBoard,
  mapSampleProjectsToBoard,
} from "@/components/ProjectsBoard";
import ProfilePanel from "@/profile/ProfilePanel";
import BriefPane from "@/screens/BriefPane";
import ChangesPane from "@/screens/ChangesPane";
import QuestionsPane from "@/screens/QuestionsPane";
import StatusPane from "@/screens/StatusPane";
import FitPane from "@/workspace/FitPane";
import PointsPane from "@/workspace/PointsPane";
import RequestPane from "@/workspace/RequestPane";
import {
  apiFetch,
  createProject,
  createProjectChat,
  createUnassignedChat,
  listProjectChats,
  listProjects,
  listUnassignedChats,
} from "@/lib/api";
import {
  PROJECT_TYPES,
  RIGHT_PANEL_TABS,
  SAMPLE_BRIEF_BY_PROJECT,
  SAMPLE_PROJECTS,
} from "@/lib/sampleData";
import { WORKSPACE_SAMPLE_BY_PROJECT } from "@/workspace/sampleData";
import { createClient, isSupabaseConfigured } from "@/lib/supabase/client";
import type { ApiChat, ApiProject, AuthUser, ProjectType, TabKey } from "@/lib/types";
import { WorkspaceProvider } from "@/lib/workspaceContext";

type ViewMode = "projects" | "workspace";

export default function AppShell() {
  const router = useRouter();

  // Auth state from GET /auth/me/
  const [authUser, setAuthUser] = useState<AuthUser | null>(null);
  const [authError, setAuthError] = useState<string | null>(null);
  const [authRetryTick, setAuthRetryTick] = useState(0);
  const [retryingAuth, setRetryingAuth] = useState(false);
  const [signingOut, setSigningOut] = useState(false);

  // Real sidebar state when signed in
  const [projects, setProjects] = useState<ApiProject[]>([]);
  const [chatsByProject, setChatsByProject] = useState<Record<string, ApiChat[]>>({});
  const [unassignedChats, setUnassignedChats] = useState<ApiChat[]>([]);
  const [loadingProjects, setLoadingProjects] = useState(false);
  const [loadingChatsFor, setLoadingChatsFor] = useState<string | null>(null);
  const [projectsError, setProjectsError] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);

  // Create forms / button locks
  const [showNewProjectForm, setShowNewProjectForm] = useState(false);
  const [newProjName, setNewProjName] = useState("");
  const [newProjClient, setNewProjClient] = useState("");
  const [newProjType, setNewProjType] = useState<ProjectType>("graphic_design");
  const [savingProject, setSavingProject] = useState(false);
  const [creatingChat, setCreatingChat] = useState(false);

  // Active selection & UI state
  const [viewMode, setViewMode] = useState<ViewMode>("projects");
  const [activeProjectId, setActiveProjectId] = useState<string | null>(SAMPLE_PROJECTS[0].id);
  const [activeChatId, setActiveChatId] = useState<string | null>(
    SAMPLE_PROJECTS[0].chats[0].id
  );
  const [activeTab, setActiveTab] = useState<TabKey>("points");
  const [projectType, setProjectType] = useState<ProjectType>(
    SAMPLE_PROJECTS[0].project_type
  );
  const [highlightedQuote, setHighlightedQuote] = useState("");
  const [search, setSearch] = useState("");
  const [showProfile, setShowProfile] = useState(false);

  // Mobile responsive drawers
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [mobilePanelOpen, setMobilePanelOpen] = useState(false);

  const isSignedIn = Boolean(authUser);

  const clearWorkspaceCache = useCallback(() => {
    setProjects([]);
    setChatsByProject({});
    setUnassignedChats([]);
    setProjectsError(null);
    setActionError(null);
    setShowNewProjectForm(false);
    setActiveProjectId(null);
    setActiveChatId(null);
    setHighlightedQuote("");
  }, []);

  const loadChatsForProject = useCallback(async (projectId: string) => {
    setLoadingChatsFor(projectId);
    try {
      const chats = await listProjectChats(projectId);
      setChatsByProject((prev) => ({ ...prev, [projectId]: chats }));
      setActiveChatId((current) => current ?? chats[0]?.id ?? null);
    } catch (err) {
      setActionError(
        err instanceof Error ? err.message : "Could not load project chats."
      );
    } finally {
      setLoadingChatsFor((prev) => (prev === projectId ? null : prev));
    }
  }, []);

  const loadSignedInSidebar = useCallback(async () => {
    setLoadingProjects(true);
    setProjectsError(null);
    try {
      const [loadedProjects, homeChats] = await Promise.all([
        listProjects(),
        listUnassignedChats(),
      ]);
      setProjects(loadedProjects);
      setUnassignedChats(homeChats);

      if (loadedProjects.length > 0) {
        const first = loadedProjects[0];
        setActiveProjectId(first.id);
        setProjectType(first.project_type);
        await loadChatsForProject(first.id);
      } else {
        setActiveProjectId(null);
        setActiveChatId(homeChats[0]?.id ?? null);
      }
    } catch (err) {
      setProjects([]);
      setUnassignedChats([]);
      setActiveProjectId(null);
      setActiveChatId(null);
      setProjectsError(
        err instanceof Error ? err.message : "Failed to load your projects."
      );
    } finally {
      setLoadingProjects(false);
    }
  }, [loadChatsForProject]);

  useEffect(() => {
    if (!isSupabaseConfigured()) return;
    const supabase = createClient();
    if (!supabase) return;

    let cancelled = false;

    async function loadSignedInUser() {
      try {
        const { data } = await supabase!.auth.getSession();
        if (!data.session) {
          if (!cancelled) {
            setAuthUser(null);
            setAuthError(null);
            clearWorkspaceCache();
            setActiveProjectId(SAMPLE_PROJECTS[0].id);
            setActiveChatId(SAMPLE_PROJECTS[0].chats[0].id);
            setProjectType(SAMPLE_PROJECTS[0].project_type);
          }
          return;
        }
        try {
          const me = await apiFetch<AuthUser>("/auth/me/");
          if (!cancelled) {
            setAuthUser((prev) => {
              if (prev && prev.id !== me.id) {
                clearWorkspaceCache();
              }
              return me;
            });
            setAuthError(null);
          }
        } catch (err) {
          if (!cancelled) {
            setAuthUser(null);
            clearWorkspaceCache();
            setAuthError(
              err instanceof Error ? err.message : "Could not verify signed-in user."
            );
          }
        }
      } finally {
        if (!cancelled) {
          setRetryingAuth(false);
        }
      }
    }

    loadSignedInUser();

    const { data: listener } = supabase.auth.onAuthStateChange((_event, session) => {
      if (!session) {
        setAuthUser(null);
        setAuthError(null);
        clearWorkspaceCache();
        setActiveProjectId(SAMPLE_PROJECTS[0].id);
        setActiveChatId(SAMPLE_PROJECTS[0].chats[0].id);
        setProjectType(SAMPLE_PROJECTS[0].project_type);
      } else {
        clearWorkspaceCache();
        loadSignedInUser();
      }
    });

    return () => {
      cancelled = true;
      listener.subscription.unsubscribe();
    };
  }, [clearWorkspaceCache, authRetryTick]);

  // Fetch real projects & chats whenever authUser becomes active or changes
  useEffect(() => {
    if (!authUser?.id) return;
    clearWorkspaceCache();
    loadSignedInSidebar();
  }, [authUser?.id, clearWorkspaceCache, loadSignedInSidebar]);

  async function handleSignOut() {
    const supabase = createClient();
    if (!supabase) return;
    setSigningOut(true);
    await supabase.auth.signOut();
    setAuthUser(null);
    clearWorkspaceCache();
    setSigningOut(false);
    router.push("/login");
  }

  async function handleSelectRealProject(project: ApiProject) {
    setActiveProjectId(project.id);
    setProjectType(project.project_type);
    setHighlightedQuote("");
    setShowProfile(false);
    setViewMode("workspace");
    setMobileMenuOpen(false);
    setActionError(null);

    const cached = chatsByProject[project.id];
    if (cached) {
      setActiveChatId(cached[0]?.id ?? null);
    } else {
      setActiveChatId(null);
      await loadChatsForProject(project.id);
    }
  }

  async function handleOpenProjectFromBoard(projectId: string) {
    if (isSignedIn) {
      const target = projects.find((p) => p.id === projectId);
      if (target) {
        await handleSelectRealProject(target);
      }
      return;
    }
    const sample = SAMPLE_PROJECTS.find((p) => p.id === projectId);
    if (sample) {
      setActiveProjectId(sample.id);
      setActiveChatId(sample.chats[0]?.id ?? null);
      setProjectType(sample.project_type);
      setHighlightedQuote("");
      setShowProfile(false);
      setViewMode("workspace");
      setMobileMenuOpen(false);
    }
  }

  async function handleCreateProject(e: React.FormEvent) {
    e.preventDefault();
    if (!isSignedIn || savingProject) return;
    const trimmedName = newProjName.trim();
    if (!trimmedName) {
      setActionError("Please enter a project name.");
      return;
    }

    setSavingProject(true);
    setActionError(null);
    try {
      const created = await createProject({
        name: trimmedName,
        client_name: newProjClient.trim(),
        project_type: newProjType,
      });
      setProjects((prev) => [created, ...prev]);
      setChatsByProject((prev) => ({ ...prev, [created.id]: [] }));
      setActiveProjectId(created.id);
      setActiveChatId(null);
      setHighlightedQuote("");
      setProjectType(created.project_type);
      setNewProjName("");
      setNewProjClient("");
      setShowNewProjectForm(false);
      setShowProfile(false);
      setViewMode("workspace");
      setMobileMenuOpen(false);
    } catch (err) {
      setActionError(
        err instanceof Error ? err.message : "Could not create project."
      );
    } finally {
      setSavingProject(false);
    }
  }

  async function handleNewChat(forceUnassigned = false) {
    if (!isSignedIn) {
      setShowProfile(false);
      setViewMode("workspace");
      setMobileMenuOpen(false);
      return;
    }
    if (creatingChat) return;
    setCreatingChat(true);
    setActionError(null);
    try {
      if (!forceUnassigned && activeProjectId) {
        const created = await createProjectChat(activeProjectId, "New chat");
        setChatsByProject((prev) => ({
          ...prev,
          [activeProjectId]: [created, ...(prev[activeProjectId] ?? [])],
        }));
        setActiveChatId(created.id);
      } else {
        const created = await createUnassignedChat("New chat");
        setUnassignedChats((prev) => [created, ...prev]);
        setActiveProjectId(null);
        setActiveChatId(created.id);
      }
      setShowProfile(false);
      setViewMode("workspace");
      setMobileMenuOpen(false);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : "Could not create chat.");
    } finally {
      setCreatingChat(false);
    }
  }

  const activeSampleProject = !isSignedIn
    ? SAMPLE_PROJECTS.find((p) => p.id === activeProjectId) ?? SAMPLE_PROJECTS[0]
    : null;

  const activeRealProject = isSignedIn
    ? projects.find((p) => p.id === activeProjectId) ?? null
    : null;

  const activeHeaderTitle = isSignedIn
    ? activeRealProject?.name ?? (activeChatId ? "Home chat" : "No project selected")
    : activeSampleProject?.name ?? "Cake Shop Logo";

  const activeCompleteness = isSignedIn
    ? activeRealProject?.completeness_score ?? 0
    : activeSampleProject?.completeness_score ?? 0;

  const activeTypeLabel =
    PROJECT_TYPES.find((t) => t.value === projectType)?.label ?? "Other";

  const searchLower = search.toLowerCase();
  const filteredSampleProjects = SAMPLE_PROJECTS.filter(
    (p) =>
      p.name.toLowerCase().includes(searchLower) ||
      p.client_name.toLowerCase().includes(searchLower)
  );
  const filteredRealProjects = projects.filter(
    (p) =>
      p.name.toLowerCase().includes(searchLower) ||
      p.client_name.toLowerCase().includes(searchLower)
  );
  const filteredUnassignedChats = unassignedChats.filter((c) =>
    c.title.toLowerCase().includes(searchLower)
  );

  const boardProjects = isSignedIn
    ? mapApiProjectsToBoard(filteredRealProjects)
    : mapSampleProjectsToBoard(filteredSampleProjects);

  function downloadJson(filename: string, payload: unknown) {
    const blob = new Blob([JSON.stringify(payload, null, 2)], {
      type: "application/json",
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);
  }

  const selectedSampleForExport =
    !isSignedIn && activeProjectId
      ? SAMPLE_PROJECTS.find((p) => p.id === activeProjectId) ?? null
      : null;

  async function handleExportProject() {
    setActionError(null);
    if (!isSignedIn) {
      if (!selectedSampleForExport) return;
      const pts =
        WORKSPACE_SAMPLE_BY_PROJECT[selectedSampleForExport.id]?.points ?? [];
      const br = SAMPLE_BRIEF_BY_PROJECT[selectedSampleForExport.id];
      const brs = br ? [br] : [];
      downloadJson(
        `${selectedSampleForExport.name
          .replace(/\s+/g, "-")
          .toLowerCase()}-sample-export.json`,
        { project: selectedSampleForExport, points: pts, briefs: brs }
      );
      return;
    }

    if (!activeRealProject?.id) return;
    try {
      const [pts, brs] = await Promise.all([
        apiFetch(
          `/projects/${encodeURIComponent(activeRealProject.id)}/points/`
        ),
        apiFetch(
          `/projects/${encodeURIComponent(activeRealProject.id)}/briefs/`
        ),
      ]);
      downloadJson(
        `${activeRealProject.name
          .replace(/\s+/g, "-")
          .toLowerCase()}-export.json`,
        { project: activeRealProject, points: pts, briefs: brs }
      );
    } catch (err) {
      setActionError(
        err instanceof Error ? err.message : "Could not export project."
      );
    }
  }

  function handleSelectQuote(quote: string) {
    setHighlightedQuote(quote);
    setActiveTab("request");
  }

  function openNewProjectModal() {
    setActionError(null);
    setShowNewProjectForm(true);
    setMobileMenuOpen(false);
  }

  function renderRightPanelContent() {
    if (
      isSignedIn &&
      !activeProjectId &&
      (activeTab === "request" || activeTab === "points" || activeTab === "fit")
    ) {
      return (
        <div className="flex h-full items-center justify-center p-6 text-center">
          <p className="text-sm text-on-surface-muted">Select a project</p>
        </div>
      );
    }

    const panelProjectId = activeProjectId ?? undefined;
    const panelKey = panelProjectId ?? "none";

    switch (activeTab) {
      case "request":
        return (
          <RequestPane
            key={panelKey}
            projectId={panelProjectId}
            highlightedQuote={highlightedQuote}
          />
        );
      case "points":
        return (
          <PointsPane
            key={panelKey}
            projectId={panelProjectId}
            onSelectQuote={handleSelectQuote}
          />
        );
      case "questions":
        return <QuestionsPane key={panelKey} projectId={panelProjectId} />;
      case "fit":
        return (
          <FitPane
            key={panelKey}
            projectId={panelProjectId}
            onOpenQuestions={() => setActiveTab("questions")}
          />
        );
      case "brief":
        return <BriefPane key={panelKey} projectId={panelProjectId} />;
      case "changes":
        return <ChangesPane key={panelKey} projectId={panelProjectId} />;
      case "status":
        return <StatusPane key={panelKey} projectId={panelProjectId} />;
    }
  }

  const sidebarContent = (
    <div className="flex h-full flex-col bg-frame-navy text-on-frame-navy">
      <div className="flex items-center justify-between border-b border-white/10 px-4 py-3">
        <button
          type="button"
          onClick={() => {
            setShowProfile(false);
            setViewMode("projects");
            setMobileMenuOpen(false);
          }}
          className="inline-flex items-center gap-1.5 text-xs font-medium text-white/80 transition hover:text-white"
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          All projects
        </button>
        <button
          type="button"
          onClick={() => setMobileMenuOpen(false)}
          className="rounded-lg p-1 text-white/70 hover:bg-white/10 lg:hidden"
          aria-label="Close sidebar"
        >
          <X className="h-5 w-5" />
        </button>
      </div>

      <div className="space-y-2 p-3">
        <div className="grid grid-cols-2 gap-2">
          <button
            type="button"
            disabled={isSignedIn && creatingChat}
            onClick={() => handleNewChat(false)}
            className="flex items-center justify-center gap-1.5 rounded-full bg-white/10 px-2.5 py-2 text-xs font-medium text-white transition hover:bg-white/15 disabled:cursor-not-allowed disabled:opacity-50"
          >
            <MessageSquarePlus className="h-3.5 w-3.5" />
            {creatingChat ? "Creating..." : "New chat"}
          </button>
          <button
            type="button"
            disabled={isSignedIn && savingProject}
            onClick={openNewProjectModal}
            className="flex items-center justify-center gap-1.5 rounded-full bg-primary px-2.5 py-2 text-xs font-semibold text-on-primary transition hover:bg-primary-hover disabled:cursor-not-allowed disabled:opacity-50"
          >
            <FolderPlus className="h-3.5 w-3.5" />
            New project
          </button>
        </div>

        {actionError && (
          <p className="rounded-lg bg-rose-950/70 px-2.5 py-1.5 text-[11px] text-rose-200">
            {actionError}
          </p>
        )}

        <div className="relative">
          <Search className="pointer-events-none absolute left-3 top-2.5 h-3.5 w-3.5 text-white/50" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search projects..."
            className="w-full rounded-full border border-white/15 bg-white/5 py-1.5 pl-8 pr-3 text-xs text-white placeholder:text-white/50 focus:border-white/40 focus:outline-none"
          />
        </div>
      </div>

      <nav className="flex-1 space-y-3 overflow-y-auto px-3 pb-4">
        {isSignedIn ? (
          <>
            {filteredUnassignedChats.length > 0 && (
              <div className="space-y-1">
                <p className="px-1 text-[11px] font-semibold uppercase tracking-wider text-white/50">
                  Home chats
                </p>
                {filteredUnassignedChats.map((chat) => (
                  <button
                    key={chat.id}
                    type="button"
                    onClick={() => {
                      setActiveProjectId(null);
                      setActiveChatId(chat.id);
                      setShowProfile(false);
                      setViewMode("workspace");
                      setMobileMenuOpen(false);
                    }}
                    className={`block w-full truncate rounded-lg px-2.5 py-1.5 text-left text-xs transition ${
                      activeProjectId === null && activeChatId === chat.id
                        ? "bg-white/15 font-medium text-white"
                        : "text-white/75 hover:bg-white/10"
                    }`}
                  >
                    {chat.title}
                  </button>
                ))}
              </div>
            )}

            <p className="px-1 text-[11px] font-semibold uppercase tracking-wider text-white/50">
              Projects
            </p>

            {loadingProjects && (
              <p className="px-1 text-xs text-white/60">Loading projects...</p>
            )}

            {!loadingProjects && projectsError && (
              <div className="space-y-2 rounded-xl border border-rose-900/60 bg-rose-950/40 p-2.5 text-xs text-rose-200">
                <p>{projectsError}</p>
                <button
                  type="button"
                  onClick={loadSignedInSidebar}
                  className="rounded-full bg-rose-900/70 px-2.5 py-1 text-[11px] font-medium text-white hover:bg-rose-800"
                >
                  Retry
                </button>
              </div>
            )}

            {!loadingProjects && !projectsError && filteredRealProjects.length === 0 && (
              <p className="px-1 text-xs text-white/60">
                {projects.length === 0
                  ? 'No projects yet. Click "New project" above to create one.'
                  : "No matching projects."}
              </p>
            )}

            {!loadingProjects &&
              !projectsError &&
              filteredRealProjects.map((project) => {
                const projectChats = chatsByProject[project.id] ?? [];
                return (
                  <div key={project.id} className="space-y-1">
                    <button
                      type="button"
                      onClick={() => handleSelectRealProject(project)}
                      className={`w-full rounded-xl px-2.5 py-2 text-left text-sm transition ${
                        project.id === activeProjectId
                          ? "bg-white/15 font-medium text-white"
                          : "text-white/75 hover:bg-white/10"
                      }`}
                    >
                      <div className="truncate">{project.name}</div>
                      {project.client_name && (
                        <div className="truncate text-[11px] text-white/55">
                          {project.client_name}
                        </div>
                      )}
                    </button>
                    {project.id === activeProjectId && (
                      <div className="ml-3 space-y-0.5 border-l border-white/15 pl-2">
                        {loadingChatsFor === project.id ? (
                          <p className="px-2 py-1 text-[11px] text-white/50">
                            Loading chats...
                          </p>
                        ) : projectChats.length === 0 ? (
                          <p className="px-2 py-1 text-[11px] text-white/50">
                            No chats yet
                          </p>
                        ) : (
                          projectChats.map((chat) => (
                            <button
                              key={chat.id}
                              type="button"
                              onClick={() => {
                                setActiveProjectId(project.id);
                                setActiveChatId(chat.id);
                                setShowProfile(false);
                                setViewMode("workspace");
                                setMobileMenuOpen(false);
                              }}
                              className={`block w-full truncate rounded-lg px-2 py-1 text-left text-xs transition ${
                                activeChatId === chat.id
                                  ? "bg-white/15 font-medium text-white"
                                  : "text-white/65 hover:bg-white/10 hover:text-white"
                              }`}
                            >
                              {chat.title}
                            </button>
                          ))
                        )}
                      </div>
                    )}
                  </div>
                );
              })}
          </>
        ) : (
          <>
            <p className="px-1 text-[11px] font-semibold uppercase tracking-wider text-white/50">
              Projects
            </p>
            {filteredSampleProjects.map((project) => (
              <div key={project.id} className="space-y-1">
                <button
                  type="button"
                  onClick={() => {
                    setActiveProjectId(project.id);
                    setActiveChatId(project.chats[0]?.id ?? null);
                    setProjectType(project.project_type);
                    setShowProfile(false);
                    setViewMode("workspace");
                    setMobileMenuOpen(false);
                  }}
                  className={`w-full rounded-xl px-2.5 py-2 text-left text-sm transition ${
                    project.id === activeProjectId
                      ? "bg-white/15 font-medium text-white"
                      : "text-white/75 hover:bg-white/10"
                  }`}
                >
                  <div>{project.name}</div>
                  <div className="text-[11px] text-white/55">{project.client_name}</div>
                </button>
                <div className="ml-3 space-y-0.5 border-l border-white/15 pl-2">
                  {project.chats.map((chat) => (
                    <button
                      key={chat.id}
                      type="button"
                      onClick={() => {
                        setActiveProjectId(project.id);
                        setActiveChatId(chat.id);
                        setShowProfile(false);
                        setViewMode("workspace");
                        setMobileMenuOpen(false);
                      }}
                      className={`block w-full truncate rounded-lg px-2 py-1 text-left text-xs transition ${
                        activeChatId === chat.id
                          ? "bg-white/15 font-medium text-white"
                          : "text-white/65 hover:bg-white/10 hover:text-white"
                      }`}
                    >
                      {chat.title}
                    </button>
                  ))}
                </div>
              </div>
            ))}
          </>
        )}
      </nav>

      <div className="space-y-1.5 border-t border-white/10 p-3">
        <button
          type="button"
          onClick={() => {
            setShowProfile((prev) => !prev);
            setMobileMenuOpen(false);
          }}
          className="flex w-full items-center gap-2 rounded-lg px-2.5 py-2 text-xs text-white/85 hover:bg-white/10"
        >
          <User className="h-4 w-4" />
          Profile
        </button>

        {authError && (
          <p className="rounded-lg bg-amber-950/60 px-2.5 py-1.5 text-[11px] text-amber-200">
            Auth check failed: {authError}
          </p>
        )}

        {authUser ? (
          <div className="space-y-1.5 rounded-xl bg-white/10 p-2.5">
            <div className="flex items-center gap-2">
              {authUser.avatar_url ? (
                <img
                  src={authUser.avatar_url}
                  alt={authUser.display_name}
                  className="h-7 w-7 rounded-full object-cover"
                />
              ) : (
                <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-primary text-xs font-semibold text-white">
                  {(authUser.display_name || authUser.email || "U")[0].toUpperCase()}
                </div>
              )}
              <div className="min-w-0">
                <p className="truncate text-xs font-medium text-white">
                  {authUser.display_name}
                </p>
                <p className="truncate text-[11px] text-white/60">{authUser.email}</p>
              </div>
            </div>
            <button
              type="button"
              onClick={handleSignOut}
              disabled={signingOut}
              className="flex w-full items-center justify-center gap-1.5 rounded-full border border-white/20 px-2 py-1.5 text-xs text-white hover:bg-white/10 disabled:opacity-50"
            >
              <LogOut className="h-3.5 w-3.5" />
              {signingOut ? "Signing out..." : "Sign out"}
            </button>
          </div>
        ) : (
          <Link
            href="/login"
            className="flex w-full items-center gap-2 rounded-lg px-2.5 py-2 text-xs text-white/85 hover:bg-white/10"
          >
            <LogIn className="h-4 w-4" />
            Sign in with Google
          </Link>
        )}
      </div>
    </div>
  );

  const rightPanelContent = (
    <div className="flex h-full flex-col bg-surface-card">
      <div className="flex items-center justify-between border-b border-outline px-3 py-2 lg:hidden">
        <span className="font-headline text-lg text-on-surface">
          {activeHeaderTitle}
        </span>
        <button
          type="button"
          onClick={() => setMobilePanelOpen(false)}
          className="rounded-lg p-1 text-on-surface-muted hover:bg-surface-panel"
          aria-label="Close panel"
        >
          <X className="h-5 w-5" />
        </button>
      </div>

      <div className="flex flex-wrap gap-1 border-b border-outline px-2 py-2">
        {RIGHT_PANEL_TABS.map((tab) => (
          <button
            key={tab.key}
            type="button"
            onClick={() => setActiveTab(tab.key)}
            className={`rounded-full px-2.5 py-1 text-xs font-medium transition ${
              activeTab === tab.key
                ? "bg-frame-navy text-on-frame-navy"
                : "text-on-surface-muted hover:bg-surface-panel hover:text-on-surface"
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      <div className="flex-1 overflow-y-auto p-4">{renderRightPanelContent()}</div>
    </div>
  );

  const isProjectsActive = !showProfile;

  return (
    <WorkspaceProvider
      value={{
        activeProjectId,
        activeChatId,
        isSignedIn,
        authUser,
      }}
    >
      <div className="flex h-screen flex-col overflow-hidden bg-surface text-on-surface">
        {/* Global Stitch Top Navigation Bar */}
        <header className="w-full shrink-0 border-b border-outline bg-surface">
          <div className="mx-auto flex max-w-[1440px] items-center justify-between gap-3 px-4 py-2.5 sm:px-6 lg:px-8">
            {/* Left: Mobile Menu (in workspace), Brand & Primary Nav */}
            <div className="flex items-center gap-4 sm:gap-8">
              {viewMode === "workspace" && !showProfile && (
                <button
                  type="button"
                  onClick={() => setMobileMenuOpen(true)}
                  className="rounded-lg p-1.5 text-on-surface-muted hover:bg-surface-panel lg:hidden"
                  aria-label="Open menu"
                >
                  <Menu className="h-5 w-5" />
                </button>
              )}

              <button
                type="button"
                onClick={() => {
                  setShowProfile(false);
                  setViewMode("projects");
                }}
                className="flex cursor-pointer items-center gap-2 rounded-sm focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-primary"
              >
                <span
                  className="inline-block h-2.5 w-2.5 rounded-full bg-primary"
                  aria-hidden="true"
                />
                <span className="font-headline text-2xl text-on-surface">
                  BriefReady
                </span>
              </button>

              <nav aria-label="Primary" className="flex items-center gap-4 sm:gap-6">
                <button
                  type="button"
                  onClick={() => {
                    setShowProfile(false);
                    setViewMode("projects");
                  }}
                  aria-current={isProjectsActive ? "page" : undefined}
                  className={`relative cursor-pointer py-1 text-sm font-semibold transition-colors ${
                    isProjectsActive
                      ? "text-on-surface"
                      : "text-on-surface-muted hover:text-on-surface"
                  }`}
                >
                  Projects
                  {isProjectsActive && (
                    <span
                      className="absolute -bottom-1 left-0 right-0 h-0.5 rounded-full bg-primary"
                      aria-hidden="true"
                    />
                  )}
                </button>

                <button
                  type="button"
                  onClick={() => setShowProfile(true)}
                  aria-current={showProfile ? "page" : undefined}
                  className={`relative cursor-pointer py-1 text-sm font-semibold transition-colors ${
                    showProfile
                      ? "text-on-surface"
                      : "text-on-surface-muted hover:text-on-surface"
                  }`}
                >
                  Profile
                  {showProfile && (
                    <span
                      className="absolute -bottom-1 left-0 right-0 h-0.5 rounded-full bg-primary"
                      aria-hidden="true"
                    />
                  )}
                </button>
              </nav>
            </div>

            {/* Right: Auth status + Primary New project CTA */}
            <div className="flex items-center gap-2 sm:gap-3">
              {authUser ? (
                <div className="flex items-center gap-2">
                  <div className="hidden items-center gap-2 rounded-full border border-outline bg-surface-card py-1 pl-1.5 pr-3 sm:flex">
                    {authUser.avatar_url ? (
                      <img
                        src={authUser.avatar_url}
                        alt={authUser.display_name}
                        className="h-6 w-6 rounded-full object-cover"
                      />
                    ) : (
                      <div className="flex h-6 w-6 items-center justify-center rounded-full bg-frame-navy text-[11px] font-semibold text-white">
                        {(authUser.display_name || authUser.email || "U")[0].toUpperCase()}
                      </div>
                    )}
                    <span className="max-w-[120px] truncate text-xs font-medium text-on-surface">
                      {authUser.display_name || authUser.email}
                    </span>
                  </div>
                  <button
                    type="button"
                    onClick={handleSignOut}
                    disabled={signingOut}
                    title="Sign out"
                    className="inline-flex items-center gap-1 rounded-full border border-outline bg-surface-card px-3 py-1.5 text-xs font-medium text-on-surface-muted transition hover:bg-surface-panel hover:text-on-surface disabled:opacity-50"
                  >
                    <LogOut className="h-3.5 w-3.5" />
                    <span className="hidden sm:inline">
                      {signingOut ? "Signing out..." : "Sign out"}
                    </span>
                  </button>
                </div>
              ) : (
                <Link
                  href="/login"
                  className="inline-flex items-center gap-1.5 rounded-full border border-outline bg-surface-card px-3 py-1.5 text-xs font-medium text-on-surface transition hover:bg-surface-panel"
                >
                  <LogIn className="h-3.5 w-3.5" />
                  <span className="hidden sm:inline">Sign in</span>
                </Link>
              )}

              <button
                type="button"
                disabled={isSignedIn && savingProject}
                onClick={openNewProjectModal}
                className="inline-flex cursor-pointer items-center justify-center gap-1.5 rounded-full bg-primary px-3.5 py-2 text-xs font-semibold text-on-primary transition hover:bg-primary-hover active:scale-[0.98] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary disabled:cursor-not-allowed disabled:opacity-50 sm:px-5 sm:text-sm"
              >
                <Plus className="h-4 w-4" aria-hidden="true" />
                <span className="sm:hidden">New</span>
                <span className="hidden sm:inline">New project</span>
              </button>
            </div>
          </div>
        </header>

        {authError && (
          <div
            role="alert"
            className="shrink-0 border-b border-outline bg-accent-butter px-4 py-2.5 sm:px-6 lg:px-8"
          >
            <div className="mx-auto flex max-w-[1440px] flex-wrap items-center justify-between gap-2 text-xs text-on-surface">
              <p className="min-w-0 flex-1">
                <strong>Sign-in check failed:</strong> {authError}
              </p>
              <div className="flex shrink-0 items-center gap-2">
                <button
                  type="button"
                  disabled={retryingAuth}
                  onClick={() => {
                    setRetryingAuth(true);
                    setAuthRetryTick((t) => t + 1);
                  }}
                  className="rounded-full bg-frame-navy px-3 py-1 text-xs font-semibold text-on-frame-navy transition hover:opacity-90 disabled:opacity-50"
                >
                  {retryingAuth ? "Retrying..." : "Retry"}
                </button>
                <button
                  type="button"
                  disabled={signingOut}
                  onClick={handleSignOut}
                  className="rounded-full border border-outline bg-surface-card px-3 py-1 text-xs font-medium text-on-surface transition hover:bg-surface-panel disabled:opacity-50"
                >
                  {signingOut ? "Signing out..." : "Sign out"}
                </button>
              </div>
            </div>
          </div>
        )}

        {/* Main Body: Profile | Projects Board | Workspace */}
        {showProfile ? (
          <div className="flex-1 overflow-y-auto bg-surface px-4 py-5 sm:px-6 lg:px-8 lg:py-8">
            <div className="mx-auto max-w-[1000px] rounded-3xl bg-frame-navy p-3 sm:p-5 lg:p-7">
              <div className="rounded-2xl border border-outline bg-surface p-5 sm:p-8">
                <ProfilePanel onClose={() => setShowProfile(false)} />
              </div>
            </div>
          </div>
        ) : viewMode === "projects" ? (
          <ProjectsBoard
            isSignedIn={isSignedIn}
            projects={boardProjects}
            unassignedChats={filteredUnassignedChats}
            loading={loadingProjects}
            error={projectsError}
            search={search}
            onSearchChange={setSearch}
            onOpenProject={handleOpenProjectFromBoard}
            onOpenHomeChat={(chatId) => {
              setActiveProjectId(null);
              setActiveChatId(chatId);
              setShowProfile(false);
              setViewMode("workspace");
            }}
            onNewProject={openNewProjectModal}
            onNewChat={() => handleNewChat(true)}
            onRetry={loadSignedInSidebar}
            creatingChat={creatingChat}
          />
        ) : (
          <div className="flex min-h-0 flex-1 bg-frame-navy p-2 sm:p-3 lg:p-4">
            <div className="flex min-h-0 flex-1 overflow-hidden rounded-2xl border border-outline bg-surface">
              {/* Desktop sidebar */}
              <aside className="hidden w-64 shrink-0 lg:block">{sidebarContent}</aside>

              {/* Mobile sidebar drawer */}
              {mobileMenuOpen && (
                <div className="fixed inset-0 z-40 flex lg:hidden">
                  <div className="w-72 max-w-[85vw]">{sidebarContent}</div>
                  <button
                    type="button"
                    aria-label="Dismiss sidebar"
                    className="flex-1 bg-black/40"
                    onClick={() => setMobileMenuOpen(false)}
                  />
                </div>
              )}

              {/* Main workspace area */}
              <div className="flex min-w-0 flex-1 flex-col">
                {/* Workspace sub-header */}
                <div className="flex h-13 shrink-0 items-center justify-between gap-2 border-b border-outline bg-surface px-3 sm:px-4">
                  <div className="flex min-w-0 items-center gap-2">
                    <button
                      type="button"
                      onClick={() => setViewMode("projects")}
                      className="inline-flex items-center gap-1 rounded-full border border-outline bg-surface-card px-2.5 py-1 text-xs font-medium text-on-surface-muted hover:bg-surface-panel hover:text-on-surface lg:hidden"
                    >
                      <ArrowLeft className="h-3.5 w-3.5" />
                      Projects
                    </button>
                    <h1 className="truncate font-headline text-xl text-on-surface sm:text-2xl">
                      {activeHeaderTitle}
                    </h1>
                    <span className="hidden rounded-full bg-surface-panel px-2.5 py-0.5 text-xs font-medium text-on-surface-muted sm:inline-block">
                      {activeTypeLabel}
                    </span>
                  </div>

                  <div className="flex shrink-0 items-center gap-2">
                    <span className="rounded-full bg-accent-mint px-2.5 py-1 text-xs font-semibold tabular-nums text-on-surface">
                      {activeCompleteness}% ready
                    </span>
                    <button
                      type="button"
                      title="Export project brief"
                      disabled={
                        isSignedIn
                          ? !activeRealProject?.id
                          : !selectedSampleForExport
                      }
                      onClick={handleExportProject}
                      className="flex items-center gap-1 rounded-full border border-outline bg-surface-card px-2 py-1.5 text-xs font-medium text-on-surface hover:bg-surface-panel disabled:cursor-not-allowed disabled:opacity-40 sm:px-2.5"
                    >
                      <Download className="h-3.5 w-3.5" />
                      <span className="hidden sm:inline">Export</span>
                    </button>
                    {isSignedIn && activeRealProject?.id && (
                      <button
                        type="button"
                        title="Delete project"
                        onClick={async () => {
                          if (
                            !window.confirm(
                              `Delete "${activeRealProject.name}" and all its files and data?`
                            )
                          )
                            return;
                          await apiFetch(
                            `/projects/${encodeURIComponent(activeRealProject.id)}/`,
                            {
                              method: "DELETE",
                              body: JSON.stringify({ confirm: true }),
                            }
                          );
                          setProjects((prev) =>
                            prev.filter((p) => p.id !== activeRealProject.id)
                          );
                          setActiveProjectId(null);
                          setActiveChatId(null);
                          setViewMode("projects");
                        }}
                        className="flex items-center gap-1 rounded-full border border-outline bg-accent-peach px-2 py-1.5 text-xs font-medium text-on-surface hover:opacity-90 sm:px-2.5"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                        <span className="hidden sm:inline">Delete</span>
                      </button>
                    )}
                    <button
                      type="button"
                      onClick={() => setMobilePanelOpen(true)}
                      className="flex items-center gap-1 rounded-full bg-frame-navy px-3 py-1.5 text-xs font-medium text-on-frame-navy lg:hidden"
                      aria-label="Open project panel"
                    >
                      <PanelRight className="h-3.5 w-3.5" />
                      Details
                    </button>
                  </div>
                </div>

                {/* Centre chat + Desktop right panel */}
                <div className="flex min-h-0 flex-1">
                  <main className="min-w-0 flex-1 bg-surface">
                    <ChatPanel
                      projectId={activeProjectId}
                      projectType={projectType}
                      onProjectTypeChange={setProjectType}
                      onActionSelect={(tab) => {
                        setActiveTab(tab);
                        if (typeof window !== "undefined" && window.innerWidth < 1024) {
                          setMobilePanelOpen(true);
                        }
                      }}
                    />
                  </main>

                  <aside className="hidden w-[380px] shrink-0 border-l border-outline xl:w-[420px] lg:block">
                    {rightPanelContent}
                  </aside>
                </div>
              </div>

              {/* Mobile full-screen right panel */}
              {mobilePanelOpen && (
                <div className="fixed inset-0 z-50 lg:hidden">{rightPanelContent}</div>
              )}
            </div>
          </div>
        )}

        {/* New Project Modal */}
        {showNewProjectForm && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
            <div className="w-full max-w-md rounded-2xl border border-outline bg-surface-card p-6 shadow-xl">
              <div className="mb-4 flex items-center justify-between">
                <h2 className="font-headline text-2xl text-on-surface">
                  New project
                </h2>
                <button
                  type="button"
                  onClick={() => setShowNewProjectForm(false)}
                  className="rounded-lg p-1 text-on-surface-muted hover:bg-surface-panel"
                  aria-label="Close modal"
                >
                  <X className="h-5 w-5" />
                </button>
              </div>

              {!isSignedIn ? (
                <div className="space-y-4">
                  <p className="text-sm text-on-surface-muted">
                    Sign in with Google to create and save your own projects.
                  </p>
                  <div className="flex justify-end gap-2">
                    <button
                      type="button"
                      onClick={() => setShowNewProjectForm(false)}
                      className="rounded-full border border-outline px-4 py-2 text-xs font-medium text-on-surface hover:bg-surface-panel"
                    >
                      Cancel
                    </button>
                    <Link
                      href="/login"
                      className="rounded-full bg-primary px-4 py-2 text-xs font-semibold text-on-primary hover:bg-primary-hover"
                    >
                      Sign in with Google
                    </Link>
                  </div>
                </div>
              ) : (
                <form onSubmit={handleCreateProject} className="space-y-3">
                  <div>
                    <label className="mb-1 block text-xs font-semibold text-on-surface">
                      Project name *
                    </label>
                    <input
                      type="text"
                      value={newProjName}
                      onChange={(e) => setNewProjName(e.target.value)}
                      placeholder="e.g. Cake Shop Logo"
                      disabled={savingProject}
                      autoFocus
                      className="w-full rounded-xl border border-outline bg-surface px-3 py-2 text-sm text-on-surface placeholder:text-on-surface-muted focus:border-primary focus:outline-none"
                    />
                  </div>
                  <div>
                    <label className="mb-1 block text-xs font-semibold text-on-surface">
                      Client name (optional)
                    </label>
                    <input
                      type="text"
                      value={newProjClient}
                      onChange={(e) => setNewProjClient(e.target.value)}
                      placeholder="e.g. Meera's Bakery"
                      disabled={savingProject}
                      className="w-full rounded-xl border border-outline bg-surface px-3 py-2 text-sm text-on-surface placeholder:text-on-surface-muted focus:border-primary focus:outline-none"
                    />
                  </div>
                  <div>
                    <label className="mb-1 block text-xs font-semibold text-on-surface">
                      Project type
                    </label>
                    <select
                      value={newProjType}
                      onChange={(e) => setNewProjType(e.target.value as ProjectType)}
                      disabled={savingProject}
                      className="w-full rounded-xl border border-outline bg-surface px-3 py-2 text-sm text-on-surface focus:border-primary focus:outline-none"
                    >
                      {PROJECT_TYPES.map((t) => (
                        <option key={t.value} value={t.value}>
                          {t.label}
                        </option>
                      ))}
                    </select>
                  </div>

                  {actionError && (
                    <p className="rounded-xl bg-accent-peach px-3 py-2 text-xs text-on-surface">
                      {actionError}
                    </p>
                  )}

                  <div className="flex justify-end gap-2 pt-2">
                    <button
                      type="button"
                      disabled={savingProject}
                      onClick={() => setShowNewProjectForm(false)}
                      className="rounded-full border border-outline px-4 py-2 text-xs font-medium text-on-surface hover:bg-surface-panel"
                    >
                      Cancel
                    </button>
                    <button
                      type="submit"
                      disabled={savingProject}
                      className="rounded-full bg-primary px-5 py-2 text-xs font-semibold text-on-primary hover:bg-primary-hover disabled:opacity-50"
                    >
                      {savingProject ? "Saving..." : "Save project"}
                    </button>
                  </div>
                </form>
              )}
            </div>
          </div>
        )}
      </div>
    </WorkspaceProvider>
  );
}
