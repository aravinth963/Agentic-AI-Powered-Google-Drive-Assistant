import React, { useEffect, useState } from "react";
import {
  Activity,
  FolderOpen,
  Plug,
  RefreshCw,
  Search,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { api } from "../services/api";
import {
  ActivityEvent,
  AuthStatus,
  ChatSession,
  DriveFile,
  NavTab,
  SavedSummaryRecord,
} from "../types";
import { DriveFileCards, SummaryCard } from "./FileCards";

interface DocumentsViewProps {
  tab: Exclude<NavTab, "ask">;
  authStatus: AuthStatus | null;
  chats: ChatSession[];
  summaries: SavedSummaryRecord[];
  activities: ActivityEvent[];
  onConnectDrive: () => void;
  onDisconnectDrive: () => void;
  onSelectChat: (chatId: string) => void;
  onAskAboutFile: (prompt: string) => void;
}

export const DocumentsView: React.FC<DocumentsViewProps> = ({
  tab,
  authStatus,
  chats,
  summaries,
  activities,
  onConnectDrive,
  onDisconnectDrive,
  onSelectChat,
  onAskAboutFile,
}) => {
  const [files, setFiles] = useState<DriveFile[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [query, setQuery] = useState("");
  const [fileType, setFileType] = useState("");

  const loadFiles = async () => {
    if (!authStatus?.connected) return;
    setLoading(true);
    setError(null);
    try {
      const resp = await api.listDriveFiles({
        query: query || undefined,
        file_type: fileType || undefined,
      });
      setFiles(resp.files);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load Drive files");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (tab === "documents" && authStatus?.connected) {
      void loadFiles();
    }
  }, [tab, authStatus?.connected]);

  if (tab === "integrations") {
    return (
      <main className="flex-1 bg-[#0C0D12] p-6 overflow-y-auto space-y-6">
        <div>
          <h1 className="text-2xl font-semibold text-white">Integrations</h1>
          <p className="text-xs text-zinc-400 mt-1">
            Manage Google OAuth 2.0 credentials and Google Drive permissions.
          </p>
        </div>

        <div className="bg-[#14161F] border border-[#242736] rounded-2xl p-6 max-w-2xl space-y-4">
          <div className="flex items-start justify-between gap-4">
            <div className="flex items-center gap-3">
              <div className="w-11 h-11 rounded-xl bg-[#1E2130] border border-[#2E3247] flex items-center justify-center">
                <Plug className="w-5 h-5 text-[#8B73FF]" />
              </div>
              <div>
                <h2 className="text-sm font-semibold text-white">
                  Google Drive (OAuth 2.0)
                </h2>
                <p className="text-xs text-zinc-400">
                  {authStatus?.connected
                    ? `Authorized as ${authStatus.email}`
                    : "Not connected to a Google account"}
                </p>
              </div>
            </div>
            <span
              className={`text-xs px-2.5 py-1 rounded-full font-medium ${
                authStatus?.connected
                  ? "bg-emerald-500/15 text-emerald-400"
                  : "bg-amber-500/15 text-amber-400"
              }`}
            >
              {authStatus?.connected ? "Connected" : "Action Needed"}
            </span>
          </div>

          <div className="bg-[#181A25] border border-[#262939] rounded-xl p-3.5 text-xs text-zinc-300 space-y-1.5">
            <p className="flex items-center gap-2 font-medium text-white">
              <ShieldCheck className="w-4 h-4 text-emerald-400" />
              Security &amp; Scope Details
            </p>
            <p className="text-zinc-400">
              OAuth tokens are encrypted at rest in SQLite and refreshed automatically server-side.
              Access is strictly scoped to files authorized by your Google account.
            </p>
            {!authStatus?.oauth_configured && (
              <p className="text-amber-300 pt-1">
                Backend note: Set <code>GOOGLE_CLIENT_ID</code> and{" "}
                <code>GOOGLE_CLIENT_SECRET</code> in <code>backend/.env</code> to enable Google sign-in.
              </p>
            )}
          </div>

          <div className="flex gap-3">
            {authStatus?.connected ? (
              <button
                onClick={onDisconnectDrive}
                className="px-4 py-2 rounded-xl bg-rose-500/20 hover:bg-rose-500/30 text-rose-300 text-xs font-medium"
              >
                Disconnect Google Account
              </button>
            ) : (
              <button
                onClick={onConnectDrive}
                className="px-4 py-2 rounded-xl bg-[#6E56CF] hover:bg-[#7C66DC] text-white text-xs font-medium"
              >
                Connect Google Drive
              </button>
            )}
          </div>
        </div>
      </main>
    );
  }

  if (tab === "summaries") {
    return (
      <main className="flex-1 bg-[#0C0D12] p-6 overflow-y-auto space-y-5">
        <div>
          <h1 className="text-2xl font-semibold text-white">Saved Summaries</h1>
          <p className="text-xs text-zinc-400 mt-1">
            Structured AI document summaries generated from your Google Drive files.
          </p>
        </div>
        {summaries.length === 0 ? (
          <div className="bg-[#14161F] border border-[#242736] rounded-2xl p-8 text-center text-xs text-zinc-400">
            No summaries yet. Ask DriveMind to summarize a Google Doc, PDF, or DOCX in Ask AI.
          </div>
        ) : (
          <div className="space-y-4">
            {summaries.map((item) => (
              <SummaryCard key={item.summary_id} summary={item.summary} />
            ))}
          </div>
        )}
      </main>
    );
  }

  if (tab === "sessions") {
    return (
      <main className="flex-1 bg-[#0C0D12] p-6 overflow-y-auto space-y-5">
        <div>
          <h1 className="text-2xl font-semibold text-white">Chat Sessions</h1>
          <p className="text-xs text-zinc-400 mt-1">
            Resume any previous Google Drive AI conversation.
          </p>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {chats.map((c) => (
            <button
              key={c.chat_id}
              onClick={() => onSelectChat(c.chat_id)}
              className="text-left bg-[#14161F] hover:bg-[#191C28] border border-[#242736] rounded-xl p-4 space-y-1.5 transition-colors"
            >
              <p className="text-sm font-medium text-white truncate">{c.title}</p>
              <p className="text-[11px] text-zinc-400">
                Focus: {c.focus_mode} • Updated{" "}
                {new Date(c.updated_at).toLocaleString()}
              </p>
            </button>
          ))}
        </div>
      </main>
    );
  }

  if (tab === "activity" || tab === "insights") {
    return (
      <main className="flex-1 bg-[#0C0D12] p-6 overflow-y-auto space-y-5">
        <div className="flex items-center gap-2.5">
          {tab === "activity" ? (
            <Activity className="w-5 h-5 text-[#8B73FF]" />
          ) : (
            <Sparkles className="w-5 h-5 text-emerald-400" />
          )}
          <div>
            <h1 className="text-2xl font-semibold text-white capitalize">
              {tab}
            </h1>
            <p className="text-xs text-zinc-400 mt-0.5">
              Live agent actions, indexed summaries, and document cross-references.
            </p>
          </div>
        </div>
        {activities.length === 0 ? (
          <div className="bg-[#14161F] border border-[#242736] rounded-2xl p-8 text-center text-xs text-zinc-400">
            No agent activity recorded yet. Start chatting with your Drive to see live insights.
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {activities.map((ev) => (
              <div
                key={ev.event_id}
                className="bg-[#14161F] border border-[#242736] rounded-xl p-4 space-y-2"
              >
                <span className="inline-block text-[10px] font-medium px-2 py-0.5 rounded-full bg-[#6E56CF]/20 text-violet-300">
                  {ev.badge}
                </span>
                <p className="text-sm font-medium text-white">{ev.title}</p>
                <p className="text-xs text-zinc-400">{ev.detail}</p>
              </div>
            ))}
          </div>
        )}
      </main>
    );
  }

  // Documents Browser View
  return (
    <main className="flex-1 bg-[#0C0D12] p-6 overflow-y-auto space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <FolderOpen className="w-5 h-5 text-amber-400" />
          <div>
            <h1 className="text-2xl font-semibold text-white">
              Google Drive Documents
            </h1>
            <p className="text-xs text-zinc-400 mt-0.5">
              Browse files directly from your authorized Google Drive.
            </p>
          </div>
        </div>
        <button
          onClick={() => void loadFiles()}
          disabled={!authStatus?.connected || loading}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-[#181A25] border border-[#272A3B] text-xs text-zinc-200 hover:border-[#6E56CF] disabled:opacity-50"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? "animate-spin" : ""}`} />
          Refresh
        </button>
      </div>

      {!authStatus?.connected ? (
        <div className="bg-[#14161F] border border-[#242736] rounded-2xl p-8 text-center space-y-3">
          <p className="text-sm text-zinc-200 font-medium">
            Connect Google Drive to browse your documents
          </p>
          <button
            onClick={onConnectDrive}
            className="px-4 py-2 rounded-xl bg-[#6E56CF] hover:bg-[#7C66DC] text-white text-xs font-medium"
          >
            Sign in with Google
          </button>
        </div>
      ) : (
        <>
          <div className="flex flex-wrap gap-2">
            <div className="relative flex-1 min-w-[220px]">
              <Search className="w-3.5 h-3.5 text-zinc-500 absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && void loadFiles()}
                placeholder="Filter by file name..."
                className="w-full bg-[#161822] border border-[#252836] rounded-xl pl-8 pr-3 py-2 text-xs text-zinc-200"
              />
            </div>
            <select
              value={fileType}
              onChange={(e) => setFileType(e.target.value)}
              className="bg-[#161822] border border-[#252836] rounded-xl px-3 py-2 text-xs text-zinc-200"
            >
              <option value="">All Types</option>
              <option value="pdf">PDF</option>
              <option value="doc">Google Docs</option>
              <option value="docx">DOCX</option>
              <option value="sheet">Google Sheets</option>
              <option value="folder">Folders</option>
            </select>
            <button
              onClick={() => void loadFiles()}
              className="px-4 py-2 rounded-xl bg-[#6E56CF] hover:bg-[#7C66DC] text-white text-xs font-medium"
            >
              Search
            </button>
          </div>

          {error && (
            <div className="bg-rose-500/15 border border-rose-500/30 rounded-xl p-3 text-xs text-rose-300">
              {error}
            </div>
          )}

          <DriveFileCards files={files} onQuickPrompt={onAskAboutFile} />
        </>
      )}
    </main>
  );
};
