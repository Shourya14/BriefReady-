"use client";

import { createContext, useContext } from "react";
import type { AuthUser } from "./types";

export interface WorkspaceContextValue {
  activeProjectId: string | null;
  activeChatId: string | null;
  isSignedIn: boolean;
  authUser: AuthUser | null;
}

const WorkspaceContext = createContext<WorkspaceContextValue>({
  activeProjectId: null,
  activeChatId: null,
  isSignedIn: false,
  authUser: null,
});

export function WorkspaceProvider({
  value,
  children,
}: {
  value: WorkspaceContextValue;
  children: React.ReactNode;
}) {
  return (
    <WorkspaceContext.Provider value={value}>{children}</WorkspaceContext.Provider>
  );
}

/**
 * Hook for teammates' components (`chat/`, `workspace/`, `screens/`, `profile/`)
 * to read the currently selected project ID and chat ID.
 */
export function useWorkspace(): WorkspaceContextValue {
  return useContext(WorkspaceContext);
}
