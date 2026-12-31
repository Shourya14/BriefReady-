export type ProjectType =
  | "software"
  | "hardware"
  | "mechanical"
  | "graphic_design"
  | "marketing"
  | "content"
  | "other";

export type TabKey =
  | "request"
  | "points"
  | "questions"
  | "fit"
  | "brief"
  | "changes"
  | "status";

export type ActionKey =
  | "analyse_request"
  | "ask_client"
  | "fit_report"
  | "create_brief"
  | "check_changes"
  | "workflow_diagram"
  | "status_update";

export interface ProjectSummary {
  id: string;
  name: string;
  client_name: string;
  project_type: ProjectType;
  completeness_score: number;
  chats: { id: string; title: string }[];
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  timestamp: string;
}

export interface PointItem {
  id: string;
  category: string;
  label: "confirmed" | "unclear" | "missing";
  text: string;
  quote: string;
  flagged: boolean;
  edited_by: "ai" | "user";
}

export interface QuestionItem {
  id: string;
  text: string;
  priority: "price_deadline" | "scope" | "style";
  answer: string;
  status: "open" | "answered" | "dismissed";
}

export interface ChangeItem {
  id: string;
  change_type: "added" | "changed" | "removed" | "conflict";
  summary: string;
  quote: string;
  estimated_hours: string;
  estimated_charge: string;
  approval_status: "pending" | "approved" | "rejected";
}

export interface StatusTask {
  id: string;
  title: string;
  status: "not_started" | "in_progress" | "waiting_for_client" | "done";
}

export interface AuthUser {
  id: string;
  supabase_user_id: string;
  email: string;
  display_name: string;
  avatar_url: string;
}

export interface ApiProject {
  id: string;
  name: string;
  client_name: string;
  project_type: ProjectType;
  status: "draft" | "active" | "agreed" | "completed" | "archived";
  completeness_score: number | null;
  created_at: string;
  updated_at: string;
}

export interface ApiChat {
  id: string;
  project_id: string | null;
  title: string;
  created_at: string;
  updated_at: string;
}

export interface ProfileData {
  display_name: string;
  skills: string[];
  services: string[];
  rate_type: "hourly" | "deliverable";
  hourly_rate: string;
  min_project_price: string;
  currency: string;
  weekly_available_hours: number;
  tools: string[];
}
