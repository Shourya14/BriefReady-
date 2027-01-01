import type {
  ActionKey,
  ChangeItem,
  ChatMessage,
  PointItem,
  ProfileData,
  ProjectSummary,
  ProjectType,
  QuestionItem,
  StatusTask,
  TabKey,
} from "./types";

export const PROJECT_TYPES: { value: ProjectType; label: string }[] = [
  { value: "software", label: "Software" },
  { value: "hardware", label: "Hardware / Electronics" },
  { value: "mechanical", label: "Mechanical" },
  { value: "graphic_design", label: "Graphic design" },
  { value: "marketing", label: "Marketing" },
  { value: "content", label: "Content" },
  { value: "other", label: "Other" },
];

export const ACTION_MENU: { value: ActionKey; label: string; opensTab: TabKey }[] = [
  { value: "analyse_request", label: "Analyse request (default)", opensTab: "points" },
  { value: "ask_client", label: "Ask the client", opensTab: "questions" },
  { value: "fit_report", label: "Project fit report", opensTab: "fit" },
  { value: "create_brief", label: "Create brief", opensTab: "brief" },
  { value: "check_changes", label: "Check for changes", opensTab: "changes" },
  { value: "workflow_diagram", label: "Workflow diagram", opensTab: "brief" },
  { value: "status_update", label: "Status update", opensTab: "status" },
];

export const RIGHT_PANEL_TABS: { key: TabKey; label: string }[] = [
  { key: "request", label: "Request" },
  { key: "points", label: "Points" },
  { key: "questions", label: "Questions" },
  { key: "fit", label: "Fit" },
  { key: "brief", label: "Brief" },
  { key: "changes", label: "Changes" },
  { key: "status", label: "Status" },
];

export const SAMPLE_PROJECTS: ProjectSummary[] = [
  {
    id: "proj-001",
    name: "Cake Shop Logo",
    client_name: "Meera's Bakery",
    project_type: "graphic_design",
    completeness_score: 40,
    chats: [
      { id: "chat-001", title: "Initial client request" },
      { id: "chat-002", title: "Menu card follow-up" },
    ],
  },
  {
    id: "proj-002",
    name: "Bakery Website",
    client_name: "Sweet Crumb",
    project_type: "software",
    completeness_score: 65,
    chats: [{ id: "chat-003", title: "Scope review" }],
  },
];

export const SAMPLE_REQUEST_TEXT =
  "Design a simple, modern logo for my cake shop soon.";

export const SAMPLE_MESSAGES: ChatMessage[] = [
  {
    id: "msg-001",
    role: "user",
    content: "Design a simple, modern logo for my cake shop soon.",
    timestamp: "09:05 AM",
  },
  {
    id: "msg-002",
    role: "assistant",
    content:
      "Sample reply: I checked this message against the Graphic design checklist. 1 point is Confirmed, 2 are Unclear, and 3 are Missing. Open the Points tab to review each quote.",
    timestamp: "09:05 AM",
  },
];

export const SAMPLE_MESSAGES_BY_PROJECT: Record<string, ChatMessage[]> = {
  "proj-001": SAMPLE_MESSAGES,
  "proj-002": [
    {
      id: "msg-101",
      role: "user",
      content:
        "Build a 5-page website for Sweet Crumb bakery with an online cake order form, mobile-friendly design, ready before 25 January, budget ₹18,000.",
      timestamp: "10:15 AM",
    },
    {
      id: "msg-102",
      role: "assistant",
      content:
        "Sample reply: I checked this message against the Software checklist. 3 points are Confirmed, 2 are Unclear, and 1 is Missing. Open the Points tab to review each quote.",
      timestamp: "10:15 AM",
    },
  ],
};

export const SAMPLE_POINTS: PointItem[] = [
  {
    id: "pt-001",
    category: "Deliverable",
    label: "confirmed",
    text: "Logo for a cake shop",
    quote: "logo for my cake shop",
    flagged: false,
    edited_by: "ai",
  },
  {
    id: "pt-002",
    category: "Deadline",
    label: "unclear",
    text: "Deadline is vague ('soon')",
    quote: "soon",
    flagged: true,
    edited_by: "ai",
  },
  {
    id: "pt-003",
    category: "Style",
    label: "unclear",
    text: "Style terms need examples ('simple, modern')",
    quote: "simple, modern",
    flagged: true,
    edited_by: "ai",
  },
  {
    id: "pt-004",
    category: "Budget",
    label: "missing",
    text: "Budget not mentioned",
    quote: "",
    flagged: false,
    edited_by: "ai",
  },
  {
    id: "pt-005",
    category: "File formats",
    label: "missing",
    text: "Required formats (SVG, PNG, PDF) not mentioned",
    quote: "",
    flagged: false,
    edited_by: "ai",
  },
];

export const SAMPLE_QUESTIONS: QuestionItem[] = [
  {
    id: "q-001",
    text: "What is your budget range for this logo?",
    priority: "price_deadline",
    answer: "",
    status: "open",
  },
  {
    id: "q-002",
    text: "What exact date do you need the final logo delivered?",
    priority: "price_deadline",
    answer: "",
    status: "open",
  },
  {
    id: "q-003",
    text: "Which file formats do you need (SVG, PNG, print PDF)?",
    priority: "scope",
    answer: "",
    status: "open",
  },
  {
    id: "q-004",
    text: "Do you have preferred colours or sample logos you like?",
    priority: "style",
    answer: "",
    status: "open",
  },
];

export const SAMPLE_BRIEF = {
  version: 1,
  is_agreed: false,
  goal: "Create a simple, modern logo for Meera's cake shop.",
  deliverables: ["Cake shop logo (file formats: To be confirmed)"],
  out_of_scope: ["To be confirmed"],
  deadline: "To be confirmed",
  price: "To be confirmed",
  revisions: "To be confirmed",
  done_tests: ["Logo delivered in agreed formats and approved by client (proposal)"],
  open_points: ["Budget", "File formats", "Colour palette", "Deadline date"],
  workflow_steps: [
    "Clarify open points",
    "Concept sketches",
    "Client feedback",
    "Final delivery",
  ],
};

export const SAMPLE_CHANGES: ChangeItem[] = [
  {
    id: "chg-001",
    change_type: "added",
    summary: "Client asked to add a menu card in addition to the logo.",
    quote: "Can you also do a menu card?",
    estimated_hours: "4",
    estimated_charge: "4800",
    approval_status: "pending",
  },
];

export const SAMPLE_STATUS_TASKS: StatusTask[] = [
  { id: "t-001", title: "Clarify client requirements", status: "in_progress" },
  { id: "t-002", title: "Confirm colours & file formats", status: "waiting_for_client" },
  { id: "t-003", title: "First logo concepts", status: "not_started" },
];

export const SAMPLE_QUESTIONS_BY_PROJECT: Record<string, QuestionItem[]> = {
  "proj-001": SAMPLE_QUESTIONS,
  "proj-002": [
    {
      id: "q-101",
      text: "What exact date before 25 January do you want the website live?",
      priority: "price_deadline",
      answer: "",
      status: "open",
    },
    {
      id: "q-102",
      text: "Which 5 pages do you need, and who will provide the text and cake photos?",
      priority: "scope",
      answer: "",
      status: "open",
    },
    {
      id: "q-103",
      text: "Should the online cake order form send an email/WhatsApp request or take online payments?",
      priority: "scope",
      answer: "",
      status: "open",
    },
  ],
};

export const SAMPLE_BRIEF_BY_PROJECT: Record<string, typeof SAMPLE_BRIEF> = {
  "proj-001": SAMPLE_BRIEF,
  "proj-002": {
    version: 1,
    is_agreed: false,
    goal: "Build a 5-page website for Sweet Crumb bakery with an online cake order form.",
    deliverables: [
      "5-page responsive bakery website",
      "Online cake order form",
    ],
    out_of_scope: ["To be confirmed"],
    deadline: "Before 25 January (exact date to be confirmed)",
    price: "₹18,000",
    revisions: "To be confirmed",
    done_tests: [
      "All 5 pages and cake order form tested on mobile and desktop (proposal)",
    ],
    open_points: [
      "Exact launch date before 25 January",
      "5-page list and content owner",
      "Order form payment vs inquiry flow",
    ],
    workflow_steps: [
      "Confirm pages & order form fields",
      "Design mobile & desktop layout",
      "Build 5 pages & order form",
      "Launch before 25 January",
    ],
  },
};

export const SAMPLE_CHANGES_BY_PROJECT: Record<string, ChangeItem[]> = {
  "proj-001": SAMPLE_CHANGES,
  "proj-002": [],
};

export const SAMPLE_STATUS_TASKS_BY_PROJECT: Record<string, StatusTask[]> = {
  "proj-001": SAMPLE_STATUS_TASKS,
  "proj-002": [
    {
      id: "t-101",
      title: "Confirm 5-page sitemap & order form fields",
      status: "in_progress",
    },
    {
      id: "t-102",
      title: "Confirm exact January launch date",
      status: "waiting_for_client",
    },
  ],
};

export const SAMPLE_PROFILE: ProfileData = {
  display_name: "Priya Nair (sample)",
  skills: ["Logo design", "Brand identity", "Adobe Illustrator"],
  services: ["Graphic design", "Print collateral"],
  rate_type: "hourly",
  hourly_rate: "1200",
  min_project_price: "5000",
  currency: "INR",
  weekly_available_hours: 20,
  tools: ["Illustrator", "Figma"],
};
