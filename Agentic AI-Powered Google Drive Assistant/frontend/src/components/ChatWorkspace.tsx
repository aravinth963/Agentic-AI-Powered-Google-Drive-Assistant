import React, { useRef, useState } from "react";
import {
  Bell,
  Bot,
  CheckCircle2,
  Folder,
  Loader2,
  Paperclip,
  RefreshCw,
  Send,
  Sparkles,
  Star,
  UploadCloud,
  X,
} from "lucide-react";
import {
  AuthStatus,
  ChatMessage,
  DriveFile,
  FocusMode,
  StagedAttachment,
} from "../types";
import {
  ComparisonCard,
  ConfirmationBanner,
  DriveFileCards,
  SummaryCard,
} from "./FileCards";
import { MarkdownMessage } from "./MarkdownMessage";

interface ChatWorkspaceProps {
  authStatus: AuthStatus | null;
  focusMode: FocusMode;
  onFocusChange: (mode: FocusMode) => void;
  messages: ChatMessage[];
  loading: boolean;
  folders: DriveFile[];
  onSendMessage: (
    text: string,
    stagedUploadId?: string | null,
    targetFolderId?: string | null
  ) => Promise<void>;
  onStageFile: (
    file: File,
    onProgress: (pct: number) => void
  ) => Promise<StagedAttachment>;
  onConfirmAction: (confirmationId: string, approve: boolean) => Promise<void>;
  onResetChat: () => void;
  onConnectDrive: () => void;
}

const FOCUS_MODES: FocusMode[] = [
  "Summarize reports",
  "Extract key insights",
  "Compare projects",
  "Answer questions",
  "Upload & Organize",
];

const SUGGESTED_PROMPTS = [
  "List my Google Drive files.",
  "Find all PDF files in my Google Drive.",
  "Find recently modified files.",
  "Summarize my project proposal document.",
  "Compare two documents in my Drive.",
];

function getGreeting(): string {
  const hour = new Date().getHours();
  if (hour < 12) return "Good morning";
  if (hour < 18) return "Good afternoon";
  return "Good evening";
}

function formatSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export const ChatWorkspace: React.FC<ChatWorkspaceProps> = ({
  authStatus,
  focusMode,
  onFocusChange,
  messages,
  loading,
  folders,
  onSendMessage,
  onStageFile,
  onConfirmAction,
  onResetChat,
  onConnectDrive,
}) => {
  const [input, setInput] = useState("");
  const [staged, setStaged] = useState<StagedAttachment | null>(null);
  const [uploadPct, setUploadPct] = useState<number | null>(null);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [targetFolderId, setTargetFolderId] = useState<string>("root");
  const [isDragging, setIsDragging] = useState(false);
  const [resolvedConfirmations, setResolvedConfirmations] = useState<Record<string, boolean>>({});
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  const firstName = authStatus?.name ? authStatus.name.split(" ")[0] : "there";

  const handleFileSelect = async (file: File) => {
    setUploadError(null);
    setUploadPct(0);
    try {
      const result = await onStageFile(file, (pct) => setUploadPct(pct));
      setStaged(result);
      setUploadPct(null);
      if (!input.trim()) {
        setInput(`Upload ${result.original_filename} to my Google Drive.`);
      }
    } catch (err) {
      setUploadPct(null);
      setUploadError(err instanceof Error ? err.message : "File staging failed");
    }
  };

  const handleSubmit = async (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    const trimmed = input.trim();
    if (!trimmed || loading) return;
    const stagedId = staged?.upload_id || null;
    const folderId = targetFolderId || null;
    setInput("");
    setStaged(null);
    await onSendMessage(trimmed, stagedId, folderId);
  };

  const handleConfirm = async (id: string, approve: boolean) => {
    setResolvedConfirmations((prev) => ({ ...prev, [id]: true }));
    await onConfirmAction(id, approve);
  };

  return (
    <main
      className="flex-1 flex flex-col h-full bg-[#0C0D12] overflow-hidden relative"
      onDragOver={(e) => {
        e.preventDefault();
        setIsDragging(true);
      }}
      onDragLeave={(e) => {
        if (e.currentTarget === e.target) setIsDragging(false);
      }}
      onDrop={(e) => {
        e.preventDefault();
        setIsDragging(false);
        const dropped = e.dataTransfer.files?.[0];
        if (dropped) void handleFileSelect(dropped);
      }}
    >
      {/* Drag-and-drop overlay */}
      {isDragging && (
        <div className="absolute inset-0 z-30 bg-[#0C0D12]/85 backdrop-blur-sm border-2 border-dashed border-[#7C5CFF] m-4 rounded-2xl flex flex-col items-center justify-center gap-3 pointer-events-none">
          <UploadCloud className="w-12 h-12 text-[#8B73FF]" />
          <p className="text-base font-medium text-white">
            Drop your file to stage for Google Drive upload
          </p>
          <p className="text-xs text-zinc-400">
            Supports PDF, DOCX, TXT, XLSX, CSV, PPTX, PNG, JPG
          </p>
        </div>
      )}

      {/* Top Header & Focus Pills */}
      <div className="px-6 pt-5 pb-3 space-y-4 shrink-0">
        <div className="flex items-start justify-between">
          <div>
            <h1 className="text-2xl font-semibold tracking-tight text-white">
              {getGreeting()}, {firstName}!
            </h1>
            <p className="text-xs text-zinc-400 mt-1">
              What would you like to explore in your Google Drive today?
            </p>
          </div>
          <div className="flex items-center gap-2">
            <button
              title="Notifications"
              className="w-9 h-9 rounded-xl bg-[#161822] border border-[#252836] flex items-center justify-center text-zinc-400 hover:text-white transition-colors relative"
            >
              <Bell className="w-4 h-4" />
              {authStatus?.connected && (
                <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 absolute top-2 right-2" />
              )}
            </button>
            <button
              title="Starred workspace"
              className="w-9 h-9 rounded-xl bg-[#161822] border border-[#252836] flex items-center justify-center text-zinc-400 hover:text-white transition-colors"
            >
              <Star className="w-4 h-4" />
            </button>
          </div>
        </div>

        <div className="space-y-2">
          <p className="text-xs font-medium text-zinc-300">Choose your focus</p>
          <div className="flex flex-wrap items-center gap-2">
            {FOCUS_MODES.map((mode) => {
              const active = focusMode === mode;
              return (
                <button
                  key={mode}
                  onClick={() => onFocusChange(mode)}
                  className={`px-3.5 py-1.5 rounded-full text-xs font-medium transition-all ${
                    active
                      ? "bg-[#22C55E] text-[#052E16] shadow-md shadow-emerald-900/30"
                      : "bg-[#171923] text-zinc-300 border border-[#272A38] hover:border-[#3A3F54] hover:text-white"
                  }`}
                >
                  {mode}
                </button>
              );
            })}
          </div>
        </div>
      </div>

      {/* Main Chat Card */}
      <div className="flex-1 px-6 pb-5 min-h-0 flex flex-col">
        <div className="flex-1 bg-[#14161F] border border-[#242736] rounded-2xl flex flex-col min-h-0 overflow-hidden shadow-2xl shadow-black/40">
          {/* Card Header */}
          <div className="px-5 py-3.5 border-b border-[#222534] flex items-center justify-between shrink-0">
            <p className="text-sm font-medium text-zinc-200">
              Ask something about your Google Drive or documents.
            </p>
            <button
              onClick={onResetChat}
              title="Start new conversation"
              className="p-1.5 rounded-lg text-zinc-400 hover:text-white hover:bg-[#1E212E] transition-colors"
            >
              <RefreshCw className="w-4 h-4" />
            </button>
          </div>

          {/* Scrollable Messages / Welcome View */}
          <div className="flex-1 overflow-y-auto px-5 py-5 space-y-5">
            {messages.length === 0 ? (
              <div className="space-y-6">
                {/* Bot Orb & Welcome Message */}
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                  <div className="flex items-center gap-4">
                    <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-[#7C5CFF] via-[#5B3FD9] to-[#2B1F70] flex items-center justify-center shadow-lg shadow-purple-700/30 relative shrink-0">
                      <Bot className="w-8 h-8 text-white" />
                      <span className="w-3 h-3 rounded-full bg-sky-400 absolute -bottom-1 -right-1 ring-2 ring-[#14161F]" />
                    </div>
                    <div className="space-y-1">
                      <p className="text-sm text-zinc-200 font-medium">
                        Hello! I&apos;m your Drive AI Assistant.
                      </p>
                      <p className="text-xs text-zinc-400 max-w-md leading-relaxed">
                        Connect your Google Drive and ask me anything about your files—search, read, summarize, compare, or upload &amp; organize.
                      </p>
                    </div>
                  </div>
                </div>

                {/* GOAL & Phase Progress Card (MindLink-inspired) */}
                <div className="bg-[#181A25] border border-[#272A3B] rounded-xl p-4 space-y-3">
                  <span className="inline-block text-[10px] font-bold tracking-wider px-2 py-0.5 rounded bg-fuchsia-500/20 text-fuchsia-300 border border-fuchsia-500/30">
                    GOAL
                  </span>
                  <p className="text-xs text-zinc-300 leading-relaxed">
                    Deliver an intelligent Google Drive workspace powered by Gemini tool calling, real-time file extraction, and secure OAuth 2.0.
                  </p>

                  <div className="space-y-2.5 pt-1 border-t border-[#242736]">
                    <div className="flex items-center justify-between gap-3">
                      <div>
                        <p className="text-xs font-medium text-zinc-200">
                          Phase 1 — Google Drive OAuth 2.0
                        </p>
                        <p className="text-[11px] text-zinc-500">
                          {authStatus?.connected
                            ? `Connected as ${authStatus.email}`
                            : "Authorize Google Drive access to inspect & upload files."}
                        </p>
                      </div>
                      {authStatus?.connected ? (
                        <span className="inline-flex items-center gap-1 text-[11px] text-emerald-400 font-medium shrink-0">
                          <CheckCircle2 className="w-3.5 h-3.5" /> Completed
                        </span>
                      ) : (
                        <button
                          onClick={onConnectDrive}
                          className="text-[11px] px-2.5 py-1 rounded-lg bg-[#6E56CF] hover:bg-[#7C66DC] text-white font-medium shrink-0"
                        >
                          Connect Drive
                        </button>
                      )}
                    </div>

                    <div className="flex items-center justify-between gap-3">
                      <div>
                        <p className="text-xs font-medium text-zinc-200">
                          Phase 2 — Contextual Agentic Chat
                        </p>
                        <p className="text-[11px] text-zinc-500">
                          Dynamic multi-step tool calling with clickable Drive links &amp; summaries.
                        </p>
                      </div>
                      <span className="inline-flex items-center gap-1.5 text-[11px] text-emerald-400 font-medium shrink-0">
                        <span className="w-2 h-2 rounded-full bg-emerald-400" />
                        Ready
                      </span>
                    </div>
                  </div>
                </div>

                {/* Suggested Prompts */}
                <div className="space-y-2">
                  <p className="text-[11px] uppercase tracking-wider text-zinc-500 font-semibold">
                    Try asking
                  </p>
                  <div className="flex flex-wrap gap-2">
                    {SUGGESTED_PROMPTS.map((prompt) => (
                      <button
                        key={prompt}
                        onClick={() => void onSendMessage(prompt, null, null)}
                        disabled={loading}
                        className="text-xs px-3 py-2 rounded-xl bg-[#1A1D29] hover:bg-[#222637] border border-[#292D3F] text-zinc-200 transition-colors text-left"
                      >
                        {prompt}
                      </button>
                    ))}
                  </div>
                </div>
              </div>
            ) : (
              messages.map((msg) => (
                <div
                  key={msg.message_id}
                  className={`flex flex-col ${
                    msg.role === "user" ? "items-end" : "items-start"
                  }`}
                >
                  {msg.role === "user" ? (
                    <div className="max-w-[80%] bg-[#222534] border border-[#303448] rounded-2xl rounded-br-sm px-4 py-3 space-y-1.5">
                      {msg.metadata.attachment && (
                        <div className="inline-flex items-center gap-1.5 text-[11px] px-2 py-0.5 rounded-md bg-[#161822] text-violet-300 border border-[#2D3145]">
                          <Paperclip className="w-3 h-3" />
                          {msg.metadata.attachment.filename} (
                          {formatSize(msg.metadata.attachment.size_bytes)})
                        </div>
                      )}
                      <p className="text-xs sm:text-sm text-zinc-100 whitespace-pre-wrap leading-relaxed">
                        {msg.content}
                      </p>
                    </div>
                  ) : (
                    <div className="w-full max-w-[95%] space-y-2">
                      {/* Multi-step Agent Execution Phases */}
                      {msg.metadata.steps && msg.metadata.steps.length > 0 && (
                        <div className="bg-[#181A24] border border-[#262939] rounded-xl px-3.5 py-2.5 space-y-1.5">
                          {msg.metadata.steps.map((step, i) => (
                            <div
                              key={i}
                              className="flex items-center justify-between text-[11px] gap-2"
                            >
                              <span className="text-zinc-300 truncate">
                                {step.phase}
                              </span>
                              <span
                                className={`shrink-0 font-medium ${
                                  step.status === "completed"
                                    ? "text-emerald-400"
                                    : step.status === "needs_confirmation"
                                    ? "text-amber-400"
                                    : "text-rose-400"
                                }`}
                              >
                                {step.status === "completed"
                                  ? "✓ Completed"
                                  : step.status === "needs_confirmation"
                                  ? "• Confirmation needed"
                                  : step.status === "cancelled"
                                  ? "• Cancelled"
                                  : `✕ ${step.error || "Error"}`}
                              </span>
                            </div>
                          ))}
                        </div>
                      )}

                      {/* Assistant Text */}
                      <div className="flex items-start gap-3">
                        <div className="w-7 h-7 rounded-lg bg-[#6E56CF]/20 border border-[#6E56CF]/40 flex items-center justify-center shrink-0 mt-0.5">
                          <Sparkles className="w-3.5 h-3.5 text-[#9F8BFF]" />
                        </div>
                        <div className="flex-1 min-w-0">
                          <MarkdownMessage content={msg.content} />
                        </div>
                      </div>

                      {/* Structured Outputs */}
                      {msg.metadata.files && msg.metadata.files.length > 0 && (
                        <DriveFileCards
                          files={msg.metadata.files}
                          onQuickPrompt={(p) => void onSendMessage(p, null, null)}
                        />
                      )}

                      {msg.metadata.summaries?.map((summary, idx) => (
                        <SummaryCard key={idx} summary={summary} />
                      ))}

                      {msg.metadata.comparisons?.map((comp, idx) => (
                        <ComparisonCard key={idx} comparison={comp} />
                      ))}

                      {msg.metadata.confirmation &&
                        msg.metadata.confirmation.status === "pending" &&
                        !resolvedConfirmations[
                          msg.metadata.confirmation.confirmation_id
                        ] && (
                          <ConfirmationBanner
                            confirmation={msg.metadata.confirmation}
                            onConfirm={handleConfirm}
                            disabled={loading}
                          />
                        )}
                    </div>
                  )}
                </div>
              ))
            )}

            {loading && (
              <div className="flex items-center gap-2.5 text-xs text-zinc-400">
                <Loader2 className="w-4 h-4 animate-spin text-[#8B73FF]" />
                <span>DriveMind is reasoning and calling Google Drive tools...</span>
              </div>
            )}
          </div>

          {/* Staged Upload Preview & Error */}
          {(staged || uploadPct !== null || uploadError) && (
            <div className="px-4 pb-2 space-y-1.5 shrink-0">
              {uploadPct !== null && (
                <div className="bg-[#1B1E2A] border border-[#2A2E40] rounded-xl p-2.5 space-y-1">
                  <div className="flex justify-between text-[11px] text-zinc-300">
                    <span>Staging attachment...</span>
                    <span>{uploadPct}%</span>
                  </div>
                  <div className="h-1.5 bg-[#262939] rounded-full overflow-hidden">
                    <div
                      className="h-full bg-[#6E56CF] transition-all"
                      style={{ width: `${uploadPct}%` }}
                    />
                  </div>
                </div>
              )}

              {uploadError && (
                <div className="flex items-center justify-between bg-rose-500/15 border border-rose-500/30 rounded-xl px-3 py-2 text-xs text-rose-300">
                  <span>{uploadError}</span>
                  <button onClick={() => setUploadError(null)}>
                    <X className="w-3.5 h-3.5" />
                  </button>
                </div>
              )}

              {staged && (
                <div className="flex flex-wrap items-center justify-between gap-2 bg-[#1A1D29] border border-[#2C3147] rounded-xl px-3 py-2">
                  <div className="flex items-center gap-2 text-xs text-zinc-200 min-w-0">
                    <Paperclip className="w-3.5 h-3.5 text-[#8B73FF] shrink-0" />
                    <span className="font-medium truncate">
                      {staged.original_filename}
                    </span>
                    <span className="text-[11px] text-zinc-400">
                      ({formatSize(staged.size_bytes)} • {staged.mime_type})
                    </span>
                  </div>
                  <div className="flex items-center gap-2">
                    <div className="flex items-center gap-1 text-[11px] text-zinc-400">
                      <Folder className="w-3 h-3" />
                      <select
                        value={targetFolderId}
                        onChange={(e) => setTargetFolderId(e.target.value)}
                        className="bg-[#13151E] border border-[#292D3F] rounded-md px-2 py-1 text-[11px] text-zinc-200"
                      >
                        <option value="root">My Drive (Root)</option>
                        {folders.map((f) => (
                          <option key={f.id} value={f.id}>
                            {f.name}
                          </option>
                        ))}
                      </select>
                    </div>
                    <button
                      onClick={() => setStaged(null)}
                      className="text-zinc-400 hover:text-white"
                      title="Remove attachment"
                    >
                      <X className="w-3.5 h-3.5" />
                    </button>
                  </div>
                </div>
              )}
            </div>
          )}

          {/* Composer Input Bar */}
          <form
            onSubmit={handleSubmit}
            className="p-3.5 border-t border-[#222534] bg-[#13151E] shrink-0"
          >
            <input
              ref={fileInputRef}
              type="file"
              className="hidden"
              accept=".pdf,.docx,.doc,.txt,.xlsx,.xls,.csv,.pptx,.ppt,.png,.jpg,.jpeg"
              onChange={(e) => {
                const f = e.target.files?.[0];
                if (f) void handleFileSelect(f);
                e.target.value = "";
              }}
            />
            <div className="flex items-center gap-2 bg-[#1A1D28] border border-[#292D3F] focus-within:border-[#6E56CF] rounded-xl px-3 py-2 transition-colors">
              <button
                type="button"
                onClick={() => fileInputRef.current?.click()}
                className="p-1.5 rounded-lg text-zinc-400 hover:text-white hover:bg-[#242838] transition-colors"
                title="Attach file to upload to Google Drive"
              >
                <Paperclip className="w-4 h-4" />
              </button>
              <input
                type="text"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder="Ask DriveMind about your Google Drive files or drop a file to upload..."
                className="flex-1 bg-transparent text-xs sm:text-sm text-zinc-100 placeholder-zinc-500 focus:outline-none"
              />
              <button
                type="submit"
                disabled={loading || !input.trim()}
                className="inline-flex items-center gap-1.5 px-4 py-1.5 rounded-lg bg-[#6E56CF] hover:bg-[#7C66DC] disabled:opacity-45 text-white text-xs font-medium transition-colors shadow-md shadow-purple-900/30"
              >
                <Send className="w-3.5 h-3.5" />
                Send
              </button>
            </div>
          </form>
        </div>
      </div>
    </main>
  );
};
