import React, { useState } from "react";
import {
  Activity,
  ChevronDown,
  ChevronRight,
  Clock,
  FileText,
  FolderOpen,
  History,
  LogOut,
  MessageSquare,
  Plug,
  Plus,
  Search,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { AuthStatus, NavTab } from "../types";

interface LeftSidebarProps {
  activeTab: NavTab;
  onSelectTab: (tab: NavTab) => void;
  onNewChat: () => void;
  searchQuery: string;
  onSearchChange: (q: string) => void;
  counts: { chats: number; summaries: number; activities: number };
  authStatus: AuthStatus | null;
  onConnectDrive: () => void;
  onDisconnectDrive: () => void;
}

export const LeftSidebar: React.FC<LeftSidebarProps> = ({
  activeTab,
  onSelectTab,
  onNewChat,
  searchQuery,
  onSearchChange,
  counts,
  authStatus,
  onConnectDrive,
  onDisconnectDrive,
}) => {
  const [askExpanded, setAskExpanded] = useState(true);

  const navItemClass = (isActive: boolean) =>
    `w-full flex items-center justify-between px-3 py-2 rounded-lg text-sm transition-colors ${
      isActive
        ? "bg-[#1E202B] text-white font-medium"
        : "text-zinc-400 hover:text-zinc-200 hover:bg-[#191B24]"
    }`;

  return (
    <aside className="w-[260px] shrink-0 bg-[#111218] border-r border-[#222430] flex flex-col justify-between h-full select-none">
      <div className="p-4 space-y-4 overflow-y-auto">
        {/* Brand Header */}
        <div className="flex items-center justify-between px-1">
          <div className="flex items-center gap-2.5">
            <div className="w-7 h-7 rounded-lg bg-gradient-to-br from-[#7C5CFF] to-[#4C35B5] flex items-center justify-center shadow-md shadow-purple-900/30">
              <Sparkles className="w-4 h-4 text-white" />
            </div>
            <span className="text-[15px] font-semibold tracking-tight text-white">
              DriveMind
            </span>
          </div>
          <span className="text-[11px] px-2 py-0.5 rounded-full bg-[#1C1E28] text-zinc-400 border border-[#282B3A]">
            AI Agent
          </span>
        </div>

        {/* Search Input */}
        <div className="relative">
          <Search className="w-3.5 h-3.5 text-zinc-500 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => onSearchChange(e.target.value)}
            placeholder="Search chats..."
            className="w-full bg-[#181A22] border border-[#252836] rounded-lg pl-8 pr-9 py-1.5 text-xs text-zinc-200 placeholder-zinc-500 focus:outline-none focus:border-[#6E56CF]"
          />
          <span className="absolute right-2.5 top-1/2 -translate-y-1/2 text-[10px] text-zinc-500 border border-[#2A2D3D] rounded px-1">
            ⌘K
          </span>
        </div>

        {/* Ask AI Collapsible Group */}
        <div className="space-y-1">
          <button
            onClick={() => {
              setAskExpanded((v) => !v);
              onSelectTab("ask");
            }}
            className={`w-full flex items-center justify-between px-3 py-2 rounded-lg text-sm border transition-colors ${
              activeTab === "ask"
                ? "bg-[#1A1C26] border-[#2C3042] text-white font-medium"
                : "border-transparent text-zinc-300 hover:bg-[#181A22]"
            }`}
          >
            <span className="flex items-center gap-2.5">
              <MessageSquare className="w-4 h-4 text-[#8B73FF]" />
              Ask AI
            </span>
            {askExpanded ? (
              <ChevronDown className="w-3.5 h-3.5 text-zinc-500" />
            ) : (
              <ChevronRight className="w-3.5 h-3.5 text-zinc-500" />
            )}
          </button>

          {askExpanded && (
            <div className="pl-4 ml-3 border-l border-[#252836] space-y-1 pt-1">
              <button
                onClick={onNewChat}
                className="w-full flex items-center gap-2 px-2.5 py-1.5 rounded-md text-xs text-zinc-300 hover:text-white hover:bg-[#191B24] transition-colors"
              >
                <Plus className="w-3.5 h-3.5 text-[#8B73FF]" />
                New chat
              </button>
              <button
                onClick={() => onSelectTab("sessions")}
                className="w-full flex items-center gap-2 px-2.5 py-1.5 rounded-md text-xs text-zinc-400 hover:text-white hover:bg-[#191B24] transition-colors"
              >
                <History className="w-3.5 h-3.5" />
                Recent chats
              </button>
            </div>
          )}
        </div>

        {/* Workspace Navigation */}
        <div className="space-y-0.5 pt-1">
          <button
            onClick={() => onSelectTab("documents")}
            className={navItemClass(activeTab === "documents")}
          >
            <span className="flex items-center gap-2.5">
              <FolderOpen className="w-4 h-4" />
              Documents
            </span>
          </button>

          <button
            onClick={() => onSelectTab("summaries")}
            className={navItemClass(activeTab === "summaries")}
          >
            <span className="flex items-center gap-2.5">
              <FileText className="w-4 h-4" />
              Summaries
            </span>
            {counts.summaries > 0 && (
              <span className="text-[11px] text-zinc-400 tabular-nums">
                {counts.summaries}
              </span>
            )}
          </button>

          <button
            onClick={() => onSelectTab("sessions")}
            className={navItemClass(activeTab === "sessions")}
          >
            <span className="flex items-center gap-2.5">
              <Clock className="w-4 h-4" />
              Sessions
            </span>
            {counts.chats > 0 && (
              <span className="text-[11px] text-zinc-400 tabular-nums">
                {counts.chats}
              </span>
            )}
          </button>

          <button
            onClick={() => onSelectTab("insights")}
            className={navItemClass(activeTab === "insights")}
          >
            <span className="flex items-center gap-2.5">
              <Sparkles className="w-4 h-4" />
              Insights
            </span>
          </button>

          <button
            onClick={() => onSelectTab("activity")}
            className={navItemClass(activeTab === "activity")}
          >
            <span className="flex items-center gap-2.5">
              <Activity className="w-4 h-4" />
              Activity
            </span>
            {counts.activities > 0 && (
              <span className="text-[11px] text-zinc-400 tabular-nums">
                {counts.activities}
              </span>
            )}
          </button>

          <button
            onClick={() => onSelectTab("integrations")}
            className={navItemClass(activeTab === "integrations")}
          >
            <span className="flex items-center gap-2.5">
              <Plug className="w-4 h-4" />
              Integrations
            </span>
            <span
              className={`w-2 h-2 rounded-full ${
                authStatus?.connected ? "bg-emerald-400" : "bg-amber-400"
              }`}
            />
          </button>
        </div>
      </div>

      {/* Bottom Drive Connection & Access Card */}
      <div className="p-4 border-t border-[#222430] space-y-3">
        <div className="flex items-center justify-between text-xs text-zinc-400 px-1">
          <span className="flex items-center gap-2">
            <ShieldCheck className="w-3.5 h-3.5 text-emerald-400" />
            Drive OAuth 2.0
          </span>
          <span
            className={`px-1.5 py-0.5 rounded text-[10px] font-medium ${
              authStatus?.connected
                ? "bg-emerald-500/15 text-emerald-400"
                : "bg-amber-500/15 text-amber-400"
            }`}
          >
            {authStatus?.connected ? "Linked" : "Disconnected"}
          </span>
        </div>

        <div className="bg-[#181A24] border border-[#272A3A] rounded-xl p-3 space-y-2.5">
          {authStatus?.connected ? (
            <>
              <div>
                <p className="text-xs font-medium text-white truncate">
                  {authStatus.name || "Google Account"}
                </p>
                <p className="text-[11px] text-zinc-400 truncate">
                  {authStatus.email}
                </p>
              </div>
              <button
                onClick={onDisconnectDrive}
                className="w-full flex items-center justify-center gap-1.5 py-1.5 px-3 rounded-lg bg-[#232635] hover:bg-red-500/20 hover:text-red-300 text-zinc-300 text-xs font-medium transition-colors"
              >
                <LogOut className="w-3.5 h-3.5" />
                Disconnect Drive
              </button>
            </>
          ) : (
            <>
              <div>
                <p className="text-xs font-medium text-white">
                  Connect Google Drive
                </p>
                <p className="text-[11px] text-zinc-400 leading-relaxed mt-0.5">
                  Authorize OAuth 2.0 to search, summarize, and upload Drive files.
                </p>
              </div>
              <button
                onClick={onConnectDrive}
                className="w-full py-2 px-3 rounded-lg bg-[#6E56CF] hover:bg-[#7C66DC] text-white text-xs font-medium transition-colors shadow-lg shadow-purple-900/30"
              >
                Sign in with Google
              </button>
            </>
          )}
        </div>
      </div>
    </aside>
  );
};
