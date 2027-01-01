"use client";

import { useState } from "react";
import { Plus, User } from "lucide-react";
import type { TabKey } from "@/lib/types";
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

const CARD_TILTS = ["-rotate-1", "rotate-1", "-rotate-[0.75deg]", "rotate-[0.75deg]"];

export default function ProjectsDeskView({
  projects,
  isSignedIn,
  onOpenProject,
  onNewProject,
  onOpenProfile,
}: ProjectsDeskViewProps) {
  const [search, setSearch] = useState("");
  const [deskPreview, setDeskPreview] = useState<DeskProjectItem | null>(null);

  const q = search.trim().toLowerCase();
  const filtered = projects.filter(
    (p) =>
      p.name.toLowerCase().includes(q) ||
      (p.client_name ?? "").toLowerCase().includes(q)
  );

  return (
    <div className="min-h-screen bg-[#FAF8F4] text-[#1C1E26]">
      {/* Shared editorial header */}
      <header className="border-b border-[#E3DDD3] bg-[#FAF8F4]">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-4 py-4 sm:px-8">
          <div className="flex items-center gap-4">
            <span className="rounded-full bg-[#1C1E2F] px-3 py-1 text-xs font-semibold text-[#FAF8F4]">
              BriefReady
            </span>
            <nav className="flex items-center gap-4 text-xs font-semibold">
              <span className="border-b-2 border-[#C24926] pb-1 text-[#1C1E26]">
                Projects
              </span>
              <button
                type="button"
                onClick={onOpenProfile}
                className="pb-1 text-[#525666] hover:text-[#1C1E26]"
              >
                Profile
              </button>
            </nav>
          </div>

          <div className="flex flex-1 items-center justify-end gap-3">
            <SearchExpand value={search} onChange={setSearch} />
            <MagneticButton
              type="button"
              onClick={onNewProject}
              className="inline-flex h-11 shrink-0 items-center justify-center rounded-full bg-[#C24926] px-4 text-xs font-semibold text-white shadow-xs hover:bg-[#A93715]"
            >
              <Plus className="h-4 w-4" />
              New project
            </MagneticButton>
            <button
              type="button"
              onClick={onOpenProfile}
              aria-label="Open profile"
              className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full border border-[#E3DDD3] bg-white text-[#525666] hover:bg-[#F5F1EA] hover:text-[#1C1E26]"
            >
              <User className="h-4 w-4" />
            </button>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-4 py-8 sm:px-8 sm:py-12">
        <div className="mb-8 flex flex-wrap items-end justify-between gap-4">
          <div>
            <h1 className="font-display text-4xl font-normal tracking-tight text-[#1C1E26] sm:text-[44px]">
              Your projects
            </h1>
            <p className="mt-1 text-sm text-[#525666]">
              {isSignedIn
                ? "Select a client project to review requests, fit, and briefs."
                : "Previewing sample studio projects — sign in to save your own."}
            </p>
          </div>
        </div>

        {deskPreview && (
          <div className="mb-6 flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-[#E3DDD3] bg-[#F5F1EA] p-4">
            <div>
              <p className="text-xs font-semibold uppercase tracking-wide text-[#525666]">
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
          <div className="rounded-2xl border border-dashed border-[#C9C0B2] bg-[#F5F1EA]/60 p-10 text-center">
            <p className="font-display text-2xl text-[#1C1E26]">No projects found</p>
            <p className="mt-1 text-xs text-[#525666]">
              Try a different search or create a new project.
            </p>
          </div>
        ) : (
          <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
            {filtered.map((proj, idx) => {
              const score = proj.completeness_score ?? 0;
              const tilt = CARD_TILTS[idx % CARD_TILTS.length];
              return (
                <div
                  key={proj.id}
                  className={`relative rounded-2xl border border-[#E3DDD3] bg-white p-5 shadow-xs transition-transform duration-200 hover:rotate-0 hover:-translate-y-0.5 ${tilt}`}
                >
                  {/* Sibling card controls (not nested inside clickable area) */}
                  <div className="absolute right-4 top-4 z-10 flex items-center gap-1.5">
                    <LiquidHeartButton projectId={proj.id} projectName={proj.name} />
                    <OriginMenu
                      label={`Options for ${proj.name}`}
                      items={[
                        {
                          label: "Preview on desk",
                          onSelect: () => setDeskPreview(proj),
                        },
                        {
                          label: "Open workspace",
                          onSelect: () => onOpenProject(proj.id, "points"),
                        },
                        {
                          label: "View brief",
                          onSelect: () => onOpenProject(proj.id, "brief"),
                        },
                        {
                          label: "Fit report",
                          onSelect: () => onOpenProject(proj.id, "fit"),
                        },
                      ]}
                    />
                  </div>

                  {/* Clickable card area */}
                  <button
                    type="button"
                    onClick={() => onOpenProject(proj.id, "points")}
                    className="block w-full pr-20 text-left focus:outline-none"
                  >
                    <span className="inline-block rounded-full bg-[#F5F1EA] px-2.5 py-0.5 text-[11px] font-medium capitalize text-[#525666]">
                      {proj.project_type.replace("_", " ")}
                    </span>
                    <h2 className="mt-3 font-display text-2xl font-normal text-[#1C1E26]">
                      {proj.name}
                    </h2>
                    <p className="mt-0.5 text-xs text-[#525666]">
                      {proj.client_name || "Client not specified"}
                    </p>

                    <div className="mt-5 flex items-center justify-between border-t border-[#E3DDD3] pt-3">
                      <span className="rounded-full bg-[#DFF2EA] px-2.5 py-0.5 text-[11px] font-semibold text-[#1C1E26]">
                        {score}% complete
                      </span>
                      <span className="text-xs font-semibold text-[#C24926]">
                        Open →
                      </span>
                    </div>
                  </button>
                </div>
              );
            })}
          </div>
        )}
      </main>
    </div>
  );
}
