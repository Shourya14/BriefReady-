"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  Download,
  FolderPlus,
  LogIn,
  LogOut,
  Menu,
  MessageSquarePlus,
  PanelRight,
  Search,
  User,
  X,
} from "lucide-react";
import ChatPanel from "@/chat/ChatPanel";
import ProfilePanel from "@/profile/ProfilePanel";
import BriefPane from "@/screens/BriefPane";
import ChangesPane from "@/screens/ChangesPane";
import QuestionsPane from "@/screens/QuestionsPane";
import StatusPane from "@/screens/StatusPane";
import FitPane from "@/workspace/FitPane";
import PointsPane from "@/workspace/PointsPane";
import RequestPane from "@/workspace/RequestPane";
import { apiFetch } from "@/lib/api";
import { PROJECT_TYPES, RIGHT_PANEL_TABS, SAMPLE_PROJECTS } from "@/lib/sampleData";
import { createClient, isSupabaseConfigured } from "@/lib/supabase/client";
import type { AuthUser, ProjectType, TabKey } from "@/lib/types";

export default function AppShell() {
  const router = useRouter();
  const [activeProjectId, setActiveProjectId] = useState(SAMPLE_PROJECTS[0].id);
  const [activeTab, setActiveTab] = useState<TabKey>("points");
  const [projectType, setProjectType] = useState<ProjectType>(
    SAMPLE_PROJECTS[0].project_type
  );
  const [highlightedQuote, setHighlightedQuote] = useState("");
  const [search, setSearch] = useState("");
  const [showProfile, setShowProfile] = useState(false);

  // Auth state from GET /auth/me/
  const [authUser, setAuthUser] = useState<AuthUser | null>(null);
  const [authError, setAuthError] = useState<string | null>(null);
  const [signingOut, setSigningOut] = useState(false);

  // Mobile responsive drawers
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [mobilePanelOpen, setMobilePanelOpen] = useState(false);

  useEffect(() => {
    if (!isSupabaseConfigured()) return;
    const supabase = createClient();
    if (!supabase) return;

    let cancelled = false;

    async function loadSignedInUser() {
      const { data } = await supabase!.auth.getSession();
      if (!data.session) {
        if (!cancelled) setAuthUser(null);
        return;
      }
      try {
        const me = await apiFetch<AuthUser>("/auth/me/");
        if (!cancelled) {
          setAuthUser(me);
          setAuthError(null);
        }
      } catch (err) {
        if (!cancelled) {
          setAuthUser(null);
          setAuthError(
            err instanceof Error ? err.message : "Could not verify signed-in user."
          );
        }
      }
    }

    loadSignedInUser();

    const { data: listener } = supabase.auth.onAuthStateChange((_event, session) => {
      if (!session) {
        setAuthUser(null);
      } else {
        loadSignedInUser();
      }
    });

    return () => {
      cancelled = true;
      listener.subscription.unsubscribe();
    };
  }, []);

  async function handleSignOut() {
    const supabase = createClient();
    if (!supabase) return;
    setSigningOut(true);
    await supabase.auth.signOut();
    setAuthUser(null);
    setSigningOut(false);
    router.push("/login");
  }

  const activeProject =
    SAMPLE_PROJECTS.find((p) => p.id === activeProjectId) ?? SAMPLE_PROJECTS[0];

  const activeTypeLabel =
    PROJECT_TYPES.find((t) => t.value === projectType)?.label ?? "Other";

  const filteredProjects = SAMPLE_PROJECTS.filter((p) =>
    p.name.toLowerCase().includes(search.toLowerCase())
  );

  function handleSelectQuote(quote: string) {
    setHighlightedQuote(quote);
    setActiveTab("request");
  }

  function renderRightPanelContent() {
    switch (activeTab) {
      case "request":
        return <RequestPane highlightedQuote={highlightedQuote} />;
      case "points":
        return <PointsPane onSelectQuote={handleSelectQuote} />;
      case "questions":
        return <QuestionsPane />;
      case "fit":
        return <FitPane />;
      case "brief":
        return <BriefPane />;
      case "changes":
        return <ChangesPane />;
      case "status":
        return <StatusPane />;
    }
  }

  const sidebarContent = (
    <div className="flex h-full flex-col bg-slate-900 text-slate-100">
      <div className="flex items-center justify-between border-b border-slate-800 px-4 py-3">
        <div>
          <span className="text-base font-bold tracking-tight">BriefReady</span>
          <p className="text-[11px] text-slate-400">Skeleton · sample data</p>
        </div>
        <button
          type="button"
          onClick={() => setMobileMenuOpen(false)}
          className="rounded-lg p-1 text-slate-400 hover:bg-slate-800 lg:hidden"
          aria-label="Close sidebar"
        >
          <X className="h-5 w-5" />
        </button>
      </div>

      <div className="space-y-2 p-3">
        <div className="grid grid-cols-2 gap-2">
          <button
            type="button"
            className="flex items-center justify-center gap-1.5 rounded-lg bg-slate-800 px-2 py-2 text-xs font-medium hover:bg-slate-700"
          >
            <MessageSquarePlus className="h-3.5 w-3.5" />
            New chat
          </button>
          <button
            type="button"
            className="flex items-center justify-center gap-1.5 rounded-lg bg-[#d96b43] px-2 py-2 text-xs font-medium text-white hover:opacity-90"
          >
            <FolderPlus className="h-3.5 w-3.5" />
            New project
          </button>
        </div>

        <div className="relative">
          <Search className="pointer-events-none absolute left-2.5 top-2.5 h-3.5 w-3.5 text-slate-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search projects..."
            className="w-full rounded-lg border border-slate-700 bg-slate-800 py-1.5 pl-8 pr-2 text-xs text-slate-100 placeholder:text-slate-400 focus:border-slate-500 focus:outline-none"
          />
        </div>
      </div>

      <nav className="flex-1 space-y-3 overflow-y-auto px-3 pb-4">
        <p className="px-1 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
          Projects
        </p>
        {filteredProjects.map((project) => (
          <div key={project.id} className="space-y-1">
            <button
              type="button"
              onClick={() => {
                setActiveProjectId(project.id);
                setProjectType(project.project_type);
                setShowProfile(false);
                setMobileMenuOpen(false);
              }}
              className={`w-full rounded-lg px-2.5 py-2 text-left text-sm transition ${
                project.id === activeProjectId
                  ? "bg-slate-800 font-medium text-white"
                  : "text-slate-300 hover:bg-slate-800/60"
              }`}
            >
              <div>{project.name}</div>
              <div className="text-[11px] text-slate-400">{project.client_name}</div>
            </button>
            <div className="ml-3 space-y-0.5 border-l border-slate-800 pl-2">
              {project.chats.map((chat) => (
                <button
                  key={chat.id}
                  type="button"
                  onClick={() => {
                    setActiveProjectId(project.id);
                    setShowProfile(false);
                    setMobileMenuOpen(false);
                  }}
                  className="block w-full truncate rounded px-2 py-1 text-left text-xs text-slate-400 hover:bg-slate-800/50 hover:text-slate-200"
                >
                  {chat.title}
                </button>
              ))}
            </div>
          </div>
        ))}
      </nav>

      <div className="space-y-1 border-t border-slate-800 p-3">
        <button
          type="button"
          onClick={() => {
            setShowProfile((prev) => !prev);
            setMobileMenuOpen(false);
          }}
          className="flex w-full items-center gap-2 rounded-lg px-2.5 py-2 text-xs text-slate-200 hover:bg-slate-800"
        >
          <User className="h-4 w-4" />
          Profile (sample)
        </button>

        {authError && (
          <p className="rounded-lg bg-amber-950/60 px-2.5 py-1.5 text-[11px] text-amber-200">
            Auth check failed: {authError}
          </p>
        )}

        {authUser ? (
          <div className="space-y-1.5 rounded-lg bg-slate-800/70 p-2.5">
            <div className="flex items-center gap-2">
              {authUser.avatar_url ? (
                <img
                  src={authUser.avatar_url}
                  alt={authUser.display_name}
                  className="h-7 w-7 rounded-full object-cover"
                />
              ) : (
                <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-slate-700 text-xs font-semibold text-white">
                  {(authUser.display_name || authUser.email || "U")[0].toUpperCase()}
                </div>
              )}
              <div className="min-w-0">
                <p className="truncate text-xs font-medium text-white">
                  {authUser.display_name}
                </p>
                <p className="truncate text-[11px] text-slate-400">{authUser.email}</p>
              </div>
            </div>
            <button
              type="button"
              onClick={handleSignOut}
              disabled={signingOut}
              className="flex w-full items-center justify-center gap-1.5 rounded-md border border-slate-700 px-2 py-1.5 text-xs text-slate-200 hover:bg-slate-700 disabled:opacity-50"
            >
              <LogOut className="h-3.5 w-3.5" />
              {signingOut ? "Signing out..." : "Sign out"}
            </button>
          </div>
        ) : (
          <Link
            href="/login"
            className="flex w-full items-center gap-2 rounded-lg px-2.5 py-2 text-xs text-slate-300 hover:bg-slate-800"
          >
            <LogIn className="h-4 w-4" />
            Sign in with Google
          </Link>
        )}
      </div>
    </div>
  );

  const rightPanelContent = (
    <div className="flex h-full flex-col bg-white">
      <div className="flex items-center justify-between border-b border-slate-200 px-3 py-2 lg:hidden">
        <span className="text-sm font-semibold text-slate-900">
          {activeProject.name}
        </span>
        <button
          type="button"
          onClick={() => setMobilePanelOpen(false)}
          className="rounded-lg p-1 text-slate-500 hover:bg-slate-100"
          aria-label="Close panel"
        >
          <X className="h-5 w-5" />
        </button>
      </div>

      <div className="flex gap-1 overflow-x-auto border-b border-slate-200 px-2 py-2">
        {RIGHT_PANEL_TABS.map((tab) => (
          <button
            key={tab.key}
            type="button"
            onClick={() => setActiveTab(tab.key)}
            className={`shrink-0 rounded-lg px-2.5 py-1.5 text-xs font-medium transition ${
              activeTab === tab.key
                ? "bg-slate-900 text-white"
                : "text-slate-600 hover:bg-slate-100"
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      <div className="flex-1 overflow-y-auto p-4">{renderRightPanelContent()}</div>
    </div>
  );

  return (
    <div className="flex h-screen overflow-hidden bg-slate-50">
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

      {/* Main area */}
      <div className="flex min-w-0 flex-1 flex-col">
        {/* Top bar */}
        <header className="flex h-14 shrink-0 items-center justify-between gap-2 border-b border-slate-200 bg-white px-3 sm:px-4">
          <div className="flex min-w-0 items-center gap-2">
            <button
              type="button"
              onClick={() => setMobileMenuOpen(true)}
              className="rounded-lg p-1.5 text-slate-600 hover:bg-slate-100 lg:hidden"
              aria-label="Open menu"
            >
              <Menu className="h-5 w-5" />
            </button>
            <h1 className="truncate text-sm font-semibold text-slate-900 sm:text-base">
              {activeProject.name}
            </h1>
            <span className="hidden rounded-full bg-slate-100 px-2.5 py-0.5 text-xs text-slate-600 sm:inline-block">
              {activeTypeLabel}
            </span>
          </div>

          <div className="flex shrink-0 items-center gap-2">
            <span className="rounded-full bg-emerald-50 px-2.5 py-1 text-xs font-medium text-emerald-800">
              Completeness: {activeProject.completeness_score}%
            </span>
            <button
              type="button"
              title="Export (coming soon)"
              className="hidden items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 sm:flex"
            >
              <Download className="h-3.5 w-3.5" />
              Export
            </button>
            <button
              type="button"
              onClick={() => setMobilePanelOpen(true)}
              className="flex items-center gap-1 rounded-lg bg-slate-900 px-2.5 py-1.5 text-xs font-medium text-white lg:hidden"
              aria-label="Open project panel"
            >
              <PanelRight className="h-3.5 w-3.5" />
              Details
            </button>
          </div>
        </header>

        {/* Centre chat + Desktop right panel */}
        <div className="flex min-h-0 flex-1">
          <main className="min-w-0 flex-1">
            {showProfile ? (
              <div className="h-full overflow-y-auto p-4 sm:p-6">
                <div className="mx-auto max-w-2xl">
                  <ProfilePanel onClose={() => setShowProfile(false)} />
                </div>
              </div>
            ) : (
              <ChatPanel
                projectType={projectType}
                onProjectTypeChange={setProjectType}
                onActionSelect={(tab) => {
                  setActiveTab(tab);
                  if (typeof window !== "undefined" && window.innerWidth < 1024) {
                    setMobilePanelOpen(true);
                  }
                }}
              />
            )}
          </main>

          <aside className="hidden w-[380px] shrink-0 border-l border-slate-200 xl:w-[420px] lg:block">
            {rightPanelContent}
          </aside>
        </div>
      </div>

      {/* Mobile full-screen right panel */}
      {mobilePanelOpen && (
        <div className="fixed inset-0 z-50 lg:hidden">{rightPanelContent}</div>
      )}
    </div>
  );
}
