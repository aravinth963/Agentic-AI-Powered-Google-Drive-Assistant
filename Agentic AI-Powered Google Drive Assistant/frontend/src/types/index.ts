export type NavTab =
  | "ask"
  | "documents"
  | "summaries"
  | "sessions"
  | "insights"
  | "activity"
  | "integrations";

export type FocusMode =
  | "Summarize reports"
  | "Extract key insights"
  | "Compare projects"
  | "Answer questions"
  | "Upload & Organize";

export interface AuthStatus {
  oauth_configured: boolean;
  connected: boolean;
  email: string | null;
  name: string | null;
  picture: string | null;
  readonly: boolean;
}

export interface DriveFile {
  id: string;
  name: string;
  mimeType: string;
  modifiedTime: string;
  size: number | null;
  webViewLink: string;
  parents?: string[];
  snippet?: string;
}

export interface AgentStep {
  phase: string;
  tool: string;
  status: "completed" | "needs_confirmation" | "error" | "cancelled";
  error?: string;
}

export interface StructuredSummary {
  title: string;
  overview: string;
  main_points: string[];
  important_information: string[];
  key_findings: string[];
  action_items: string[];
  conclusion: string;
  file_id: string;
  web_view_link: string;
}

export interface FileComparison {
  file_1: DriveFile;
  file_2: DriveFile;
  similarities: string[];
  differences: string[];
  key_takeaway: string;
}

export interface PendingConfirmation {
  confirmation_id: string;
  action_type: "delete_file" | "overwrite_upload";
  description: string;
  status: string;
  payload: Record<string, string>;
}

export interface StagedAttachment {
  upload_id: string;
  original_filename: string;
  mime_type: string;
  size_bytes: number;
}

export interface ChatMessage {
  message_id: string;
  chat_id: string;
  role: "user" | "assistant";
  content: string;
  created_at: string;
  metadata: {
    focus_mode?: string;
    attachment?: {
      upload_id: string;
      filename: string;
      mime_type: string;
      size_bytes: number;
    };
    steps?: AgentStep[];
    files?: DriveFile[];
    summaries?: StructuredSummary[];
    comparisons?: FileComparison[];
    confirmation?: PendingConfirmation | null;
    error?: string;
  };
}

export interface ChatSession {
  chat_id: string;
  title: string;
  focus_mode: string;
  category_tag: string;
  created_at: string;
  updated_at: string;
}

export interface ActivityEvent {
  event_id: string;
  badge: string;
  title: string;
  detail: string;
  created_at: string;
}

export interface SavedSummaryRecord {
  summary_id: string;
  file_id: string;
  title: string;
  web_view_link: string;
  summary: StructuredSummary;
  created_at: string;
}

export interface WorkspaceOverview {
  counts: {
    chats: number;
    summaries: number;
    activities: number;
  };
  chats: ChatSession[];
  summaries: SavedSummaryRecord[];
  activities: ActivityEvent[];
}
