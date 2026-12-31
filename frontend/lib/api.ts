import { createClient } from "./supabase/client";
import type { ApiChat, ApiProject, ProjectType } from "./types";

const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000/api/v1";

/**
 * Helper for calling the Django REST backend.
 * Automatically attaches the signed-in user's Supabase access token.
 */
export async function apiFetch<T>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const supabase = createClient();
  let token: string | undefined;

  if (supabase) {
    const { data } = await supabase.auth.getSession();
    token = data.session?.access_token;
  }

  const headers = new Headers(options.headers);
  if (!headers.has("Content-Type") && !(options.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (!res.ok) {
    const body = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(body.detail ?? `Request failed (${res.status})`);
  }

  if (res.status === 204) {
    return undefined as T;
  }

  return res.json() as Promise<T>;
}

export function listProjects(): Promise<ApiProject[]> {
  return apiFetch<ApiProject[]>("/projects/");
}

export function createProject(payload: {
  name: string;
  client_name: string;
  project_type: ProjectType;
}): Promise<ApiProject> {
  return apiFetch<ApiProject>("/projects/", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function listProjectChats(projectId: string): Promise<ApiChat[]> {
  return apiFetch<ApiChat[]>(`/projects/${projectId}/chats/`);
}

export function createProjectChat(
  projectId: string,
  title = "New chat"
): Promise<ApiChat> {
  return apiFetch<ApiChat>(`/projects/${projectId}/chats/`, {
    method: "POST",
    body: JSON.stringify({ title }),
  });
}

export function listUnassignedChats(): Promise<ApiChat[]> {
  return apiFetch<ApiChat[]>("/chats/");
}

export function createUnassignedChat(title = "New chat"): Promise<ApiChat> {
  return apiFetch<ApiChat>("/chats/", {
    method: "POST",
    body: JSON.stringify({ title }),
  });
}
