import {
  AuthStatus,
  ChatMessage,
  ChatSession,
  DriveFile,
  StagedAttachment,
  WorkspaceOverview,
} from "../types";

const SESSION_KEY = "drive_ai_session_id";

export function getSessionId(): string {
  const params = new URLSearchParams(window.location.search);
  const urlSession = params.get("session");
  if (urlSession) {
    localStorage.setItem(SESSION_KEY, urlSession);
  }
  let existing = localStorage.getItem(SESSION_KEY);
  if (!existing) {
    existing = crypto.randomUUID();
    localStorage.setItem(SESSION_KEY, existing);
  }
  return existing;
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers || {});
  headers.set("X-Session-ID", getSessionId());
  if (!(init.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const resp = await fetch(path, { ...init, headers });
  if (!resp.ok) {
    let detail = `Request failed (${resp.status})`;
    try {
      const err = await resp.json();
      if (err.detail) detail = err.detail;
    } catch {
      // ignore json parse failure
    }
    throw new Error(detail);
  }
  return resp.json() as Promise<T>;
}

export const api = {
  getAuthStatus: () => request<AuthStatus>("/api/auth/status"),
  getGoogleLoginUrl: () =>
    request<{ authorization_url: string }>("/api/auth/google/login"),
  disconnectGoogle: () =>
    request<{ disconnected: boolean }>("/api/auth/disconnect", {
      method: "POST",
    }),

  getWorkspaceOverview: () =>
    request<WorkspaceOverview>("/api/workspace/overview"),

  listChats: () => request<{ chats: ChatSession[] }>("/api/chats"),
  createChat: (title = "New Drive Conversation", focus_mode = "Summarize reports") =>
    request<{ chat: ChatSession }>("/api/chats", {
      method: "POST",
      body: JSON.stringify({ title, focus_mode }),
    }),
  getChatMessages: (chatId: string) =>
    request<{ chat: ChatSession; messages: ChatMessage[] }>(
      `/api/chats/${chatId}/messages`
    ),
  deleteChat: (chatId: string) =>
    request<{ deleted: boolean }>(`/api/chats/${chatId}`, { method: "DELETE" }),

  sendMessage: (
    chatId: string,
    payload: {
      message: string;
      focus_mode: string;
      staged_upload_id?: string | null;
      target_folder_id?: string | null;
    }
  ) =>
    request<{ reply: ChatMessage; chat: ChatSession }>(
      `/api/chats/${chatId}/message`,
      {
        method: "POST",
        body: JSON.stringify(payload),
      }
    ),

  confirmAction: (confirmationId: string, approve: boolean) =>
    request<{ reply: ChatMessage }>("/api/chats/confirm", {
      method: "POST",
      body: JSON.stringify({ confirmation_id: confirmationId, approve }),
    }),

  listDriveFiles: (params?: { query?: string; file_type?: string; folder_id?: string }) => {
    const qs = new URLSearchParams();
    if (params?.query) qs.set("query", params.query);
    if (params?.file_type) qs.set("file_type", params.file_type);
    if (params?.folder_id) qs.set("folder_id", params.folder_id);
    const suffix = qs.toString() ? `?${qs.toString()}` : "";
    return request<{ files: DriveFile[] }>(`/api/drive/files${suffix}`);
  },
  listDriveFolders: () => request<{ folders: DriveFile[] }>("/api/drive/folders"),
  getRecentDriveFiles: () => request<{ files: DriveFile[] }>("/api/drive/recent"),

  stageAttachmentWithProgress: (
    file: File,
    onProgress: (pct: number) => void
  ): Promise<StagedAttachment> =>
    new Promise((resolve, reject) => {
      const formData = new FormData();
      formData.append("file", file);

      const xhr = new XMLHttpRequest();
      xhr.open("POST", "/api/drive/stage-upload");
      xhr.setRequestHeader("X-Session-ID", getSessionId());
      xhr.upload.onprogress = (evt) => {
        if (evt.lengthComputable) {
          onProgress(Math.round((evt.loaded / evt.total) * 100));
        }
      };
      xhr.onload = () => {
        if (xhr.status >= 200 && xhr.status < 300) {
          const parsed = JSON.parse(xhr.responseText);
          resolve(parsed.staged as StagedAttachment);
        } else {
          try {
            const err = JSON.parse(xhr.responseText);
            reject(new Error(err.detail || "Upload failed"));
          } catch {
            reject(new Error("Upload failed"));
          }
        }
      };
      xhr.onerror = () => reject(new Error("Network error during upload"));
      xhr.send(formData);
    }),
};
