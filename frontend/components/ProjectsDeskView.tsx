"use client";

import { useState } from "react";
import Link from "next/link";
import { FilePlus2, HelpCircle, LogIn, Plus } from "lucide-react";
import type { TabKey } from "@/lib/types";
import FeatureTutorialModal from "./FeatureTutorialModal";
import {
  LiquidHeartButton,
  MagneticButton,
  OriginMenu,
  SearchExpand,
} from "./MotionPrimitives";

export interface DeskProjectItem {
  id: string;
  name: string;
  client_name?: string;
  project_type: string;
  completeness_score?: number | null;
  status?: string;
}

interface ProjectsDeskViewProps {
  projects: DeskProjectItem[];
  isSignedIn: boolean;
  onOpenProject: (projectId: string, initialTab?: TabKey) => void;
  onNewProject: () => void;
  onOpenProfile: () => void;
}

function getStatusBadge(status?: string, score?: number | null) {
  const s = (status || "").toLowerCase();
  if (s === "agreed" || (score ?? 0) >= 100) {
    return { label: "Agreed", bg: "bg-[#DFF2EA]" };
  }
  if (s === "active" || (score ?? 0) >= 50) {
    return { label: "In review", bg: "bg-[#E5ECFC]" };
  }
  return { label: "Draft", bg: "bg-[#FEF4D8]" };
}

const FAN_CLASSES = [
  "-rotate-2 sm:-rotate-3 sm:z-10",
  "rotate-0 sm:-ml-6 sm:z-20",
  "rotate-1 sm:rotate-2 sm:-ml-6 sm:z-30",
];

export default function ProjectsDeskView({
  projects,
  isSignedIn,
  onOpenProject,
  onNewProject,
  onOpenProfile,
}: ProjectsDeskViewProps) {
  const [search, setSearch] = useState("");
  const [deskPreview, setDeskPreview] = useState<DeskProjectItem | null>(null);
  const [draggedId, setDraggedId] = useState<string | null>(null);
  const [dropActive, setDropActive] = useState(false);
  const [showGuide, setShowGuide] = useState(false);

  const q = search.trim().toLowerCase();
  const filtered = projects.filter(
    (p) =>
      p.name.toLowerCase().includes(q) ||
      (p.client_name ?? "").toLowerCase().includes(q)
  );

  function handleDrop(e: React.DragEvent) {
    e.preventDefault();
    setDropActive(false);
    const id = e.dataTransfer.getData("text/plain") || draggedId;
    setDraggedId(null);
    if (id) {
      onOpenProject(id, "points");
    }
  }

  return (
    <div className="min-h-screen bg-[#FAF8F4] text-[#1C1E26]">
      {/* Top bar matching your_projects/screen.png */}
      <header className="border-b border-[#E3DDD3] bg-[#FAF8F4]">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-4 py-3.5 sm:px-8">
          <div className="flex items-center gap-6">
            <div className="flex items-center gap-2">
              <span className="h-2.5 w-2.5 rounded-full bg-[#C24926]" aria-hidden="true" />
              <span className="font-display text-2xl tracking-tight text-[#1C1E26]">
                BriefReady
              </span>
            </div>
            <nav className="flex items-center gap-5 text-sm font-medium">
              <span className="border-b-2 border-[#C24926] pb-1 text-[#1C1E26]">
                Projects
              </span>
              <button
                type="button"
                onClick={onOpenProfile}
                className="pb-1 text-[#525666] transition-colors hover:text-[#1C1E26]"
              >
                Profile
              </button>
            </nav>
          </div>

          <div className="flex flex-1 items-center justify-end gap-3">
            <SearchExpand value={search} onChange={setSearch} />
            <button
              type="button"
              onClick={() => setShowGuide(true)}
              className="inline-flex h-10 shrink-0 items-center justify-center gap-1.5 rounded-full border border-[#E3DDD3] bg-white px-3.5 text-xs font-semibold text-[#1C1E26] transition-colors hover:bg-[#F5F1EA]"
            >
              <HelpCircle className="h-3.5 w-3.5 text-[#C24926]" />
              Guide
            </button>
            {!isSignedIn && (
              <Link
                href="/login"
                className="inline-flex h-10 shrink-0 items-center justify-center gap-1.5 rounded-full border border-[#E3DDD3] bg-white px-4 text-xs font-semibold text-[#1C1E26] transition-colors hover:bg-[#F5F1EA]"
              >
                <LogIn className="h-3.5 w-3.5" />
                Sign in
              </Link>
            )}
            <MagneticButton
              type="button"
              onClick={onNewProject}
              className="inline-flex h-10 shrink-0 items-center justify-center rounded-full bg-[#C24926] px-5 text-xs font-semibold text-white shadow-xs hover:bg-[#A93715]"
            >
              <Plus className="h-4 w-4" />
              New project
            </MagneticButton>
          </div>
        </div>
      </header>

      {/* Deep navy frame wrapping warm editorial paper */}
      <main className="mx-auto max-w-6xl px-4 py-6 sm:px-8 sm:py-10">
        <div className="rounded-[28px] bg-[#1C1E2F] p-4 shadow-lg sm:p-7">
          <div className="rounded-[20px] bg-[#FAF8F4] px-5 py-7 sm:px-9 sm:py-9">
            <div className="flex flex-wrap items-start justify-between gap-3 border-b border-[#E3DDD3] pb-5">
              <div>
                <h1 className="font-display text-4xl font-normal tracking-tight text-[#1C1E26] sm:text-[44px] sm:leading-[50px]">
                  Your projects
                </h1>
                <p className="mt-1 text-sm text-[#525666]">
                  {isSignedIn
                    ? "Drag a project card to the desk on the right, or click any card to open its brief."
                    : "Drag a project card to the desk on the right, or click any card to preview sample data."}
                </p>
              </div>
              <span className="rounded-full bg-[#FDE8DF] px-3 py-1 text-xs font-semibold text-[#1C1E26]">
                {filtered.length} active
              </span>
            </div>

            {deskPreview && (
              <div className="mt-5 flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-[#E3DDD3] bg-[#F5F1EA] p-4">
                <div>
                  <p className="text-[11px] font-semibold uppercase tracking-wide text-[#525666]">
                    Desk Preview
                  </p>
                  <p className="font-display text-2xl text-[#1C1E26]">
                    {deskPreview.name}
                    {deskPreview.client_name ? ` · ${deskPreview.client_name}` : ""}
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={() => onOpenProject(deskPreview.id, "points")}
                    className="rounded-full bg-[#C24926] px-4 py-2 text-xs font-semibold text-white hover:bg-[#A93715]"
                  >
                    Open workspace
                  </button>
                  <button
                    type="button"
                    onClick={() => setDeskPreview(null)}
                    className="rounded-full border border-[#E3DDD3] bg-white px-3 py-2 text-xs font-medium text-[#525666]"
                  >
                    Close
                  </button>
                </div>
              </div>
            )}

            {filtered.length === 0 ? (
              <div className="mt-8 rounded-2xl border border-dashed border-[#C9C0B2] bg-[#F5F1EA]/60 p-10 text-center">
                <p className="font-display text-2xl text-[#1C1E26]">No projects found</p>
                <p className="mt-1 text-xs text-[#525666]">
                  Try a different search, create a new project, or explore a pre-filled example.
                </p>
                <button
                  type="button"
                  onClick={() =>
                    setDeskPreview({
                      id: "example-cake-shop",
                      name: "Cake shop logo (Example)",
                      client_name: "Mina's Bakery",
                      project_type: "graphic_design",
                      completeness_score: 20,
                      status: "draft",
                    })
                  }
                  className="mt-4 inline-flex items-center justify-center rounded-full border border-[#C24926] bg-white px-4 py-2 text-xs font-semibold text-[#C24926] transition-colors hover:bg-[#FDE8DF]"
                >
                  Try an example
                </button>
              </div>
            ) : (
              <div className="mt-8 grid items-center gap-8 lg:grid-cols-[1.45fr_1fr]">
                {/* Fanned project notebook cards */}
                <div className="flex flex-col gap-5 sm:flex-row sm:flex-wrap sm:items-center lg:flex-nowrap">
                  {filtered.slice(0, 3).map((proj, idx) => {
                    const score = Math.max(0, Math.min(100, proj.completeness_score ?? 0));
                    const badge = getStatusBadge(proj.status, score);
                    const fan = FAN_CLASSES[idx % FAN_CLASSES.length];
                    return (
                      <div
                        key={proj.id}
                        draggable
                        onDragStart={(e) => {
                          setDraggedId(proj.id);
                          e.dataTransfer.setData("text/plain", proj.id);
                        }}
                        onDragEnd={() => {
                          setDraggedId(null);
                          setDropActive(false);
                        }}
                        className={`relative w-full min-w-[205px] max-w-[255px] cursor-grab rounded-2xl border border-[#E3DDD3] bg-white p-5 shadow-md transition-transform duration-200 hover:z-40 hover:-translate-y-1 hover:rotate-0 active:cursor-grabbing ${fan}`}
                      >
                        {/* Sibling controls (not nested inside clickable area) */}
                        <div className="absolute right-3 top-3 z-10 flex items-center gap-1">
                          <LiquidHeartButton projectId={proj.id} projectName={proj.name} />
                          <OriginMenu
                            label={`Options for ${proj.name}`}
                            items={[
                              { label: "Preview on desk", onSelect: () => setDeskPreview(proj) },
                              { label: "Open workspace", onSelect: () => onOpenProject(proj.id, "points") },
                              { label: "View brief", onSelect: () => onOpenProject(proj.id, "brief") },
                              { label: "Fit report", onSelect: () => onOpenProject(proj.id, "fit") },
                            ]}
                          />
                        </div>

                        <button
                          type="button"
                          onClick={() => onOpenProject(proj.id, "points")}
                          className="block w-full text-left focus:outline-none"
                        >
                          <p className="truncate pr-16 text-[11px] font-medium text-[#525666]">
                            {proj.client_name || "Client project"}
                          </p>
                          <h2 className="mt-1 truncate font-display text-2xl font-normal text-[#1C1E26]">
                            {proj.name}
                          </h2>
                          <div className="mt-2 h-0.5 w-10 bg-[#C24926]" aria-hidden="true" />
                          <p className="mt-3 line-clamp-2 text-xs leading-relaxed text-[#525666]">
                            {proj.project_type.replace("_", " ")} workspace — review client quotes, fit report, and brief.
                          </p>

                          <div className="mt-5 flex items-center gap-2.5 border-t border-[#E3DDD3] pt-3">
                            <span
                              className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold text-[#1C1E26] ${badge.bg}`}
                            >
                              {badge.label}
                            </span>
                            <span className="text-xs font-semibold text-[#1C1E26]">
                              {score}%
                            </span>
                          </div>
                          <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-[#E3DDD3]">
                            <div
                              className="h-full bg-[#C24926]"
                              style={{
                                transform: `scaleX(${score / 100})`,
                                transformOrigin: "left center",
                              }}
                            />
                          </div>
                        </button>
                      </div>
                    );
                  })}
                </div>

                {/* Drop zone matching your_projects/screen.png */}
                <div
                  onDragOver={(e) => {
                    e.preventDefault();
                    setDropActive(true);
                  }}
                  onDragLeave={() => setDropActive(false)}
                  onDrop={handleDrop}
                  className={`flex min-h-[260px] flex-col items-center justify-center rounded-2xl border-2 border-dashed p-6 text-center transition-colors ${
                    dropActive
                      ? "border-[#C24926] bg-[#FDE8DF]/50"
                      : "border-[#C9C0B2] bg-[#F5F1EA]/70"
                  }`}
                >
                  <div className="flex h-11 w-11 items-center justify-center rounded-full bg-[#FDE8DF] text-[#C24926]">
                    <FilePlus2 className="h-5 w-5" />
                  </div>
                  <p className="mt-4 font-display text-2xl font-normal text-[#1C1E26]">
                    Drop a project here to open it
                  </p>
                  <p className="mt-1 max-w-[240px] text-xs leading-relaxed text-[#525666]">
                    Drag any notebook card from the left, or click a card directly to inspect its brief.
                  </p>
                </div>
              </div>
            )}

            {/* Additional projects beyond the top 3 fanned cards */}
            {filtered.length > 3 && (
              <div className="mt-8 grid gap-4 border-t border-[#E3DDD3] pt-6 sm:grid-cols-2 lg:grid-cols-3">
                {filtered.slice(3).map((proj) => {
                  const score = Math.max(0, Math.min(100, proj.completeness_score ?? 0));
                  const badge = getStatusBadge(proj.status, score);
                  return (
                    <div
                      key={proj.id}
                      draggable
                      onDragStart={(e) => {
                        setDraggedId(proj.id);
                        e.dataTransfer.setData("text/plain", proj.id);
                      }}
                      className="relative rounded-2xl border border-[#E3DDD3] bg-white p-4 shadow-xs"
                    >
                      <div className="absolute right-3 top-3 flex items-center gap-1">
                        <LiquidHeartButton projectId={proj.id} projectName={proj.name} />
                        <OriginMenu
                          label={`Options for ${proj.name}`}
                          items={[
                            { label: "Preview on desk", onSelect: () => setDeskPreview(proj) },
                            { label: "Open workspace", onSelect: () => onOpenProject(proj.id, "points") },
                            { label: "View brief", onSelect: () => onOpenProject(proj.id, "brief") },
                            { label: "Fit report", onSelect: () => onOpenProject(proj.id, "fit") },
                          ]}
                        />
                      </div>
                      <button
                        type="button"
                        onClick={() => onOpenProject(proj.id, "points")}
                        className="block w-full pr-16 text-left"
                      >
                        <p className="text-[11px] font-medium text-[#525666]">
                          {proj.client_name || "Client project"}
                        </p>
                        <h3 className="mt-0.5 font-display text-xl text-[#1C1E26]">
                          {proj.name}
                        </h3>
                        <div className="mt-3 flex items-center gap-2">
                          <span className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${badge.bg}`}>
                            {badge.label}
                          </span>
                          <span className="text-xs font-semibold">{score}%</span>
                        </div>
                      </button>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        </div>
      </main>
      <FeatureTutorialModal open={showGuide} onClose={() => setShowGuide(false)} />
    </div>
  );
}
