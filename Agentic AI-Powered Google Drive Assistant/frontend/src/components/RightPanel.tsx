import React, { useState } from "react";
import { Clock, Trash2 } from "lucide-react";
import { ActivityEvent, ChatSession } from "../types";

interface RightPanelProps {
  chats: ChatSession[];
  activeChatId: string;
  onSelectChat: (chatId: string) => void;
  onDeleteChat: (chatId: string) => void;
  activities: ActivityEvent[];
  searchQuery: string;
}

export const RightPanel: React.FC<RightPanelProps> = ({
  chats,
  activeChatId,
  onSelectChat,
  onDeleteChat,
  activities,
  searchQuery,
}) => {
  const [categoryFilter, setCategoryFilter] = useState<string>("All");
  const [sortOrder, setSortOrder] = useState<"recent" | "oldest">("recent");

  const filteredChats = chats
    .filter((c) => {
      if (categoryFilter !== "All" && c.category_tag !== categoryFilter) {
        return false;
      }
      if (
        searchQuery.trim() &&
        !c.title.toLowerCase().includes(searchQuery.trim().toLowerCase())
      ) {
        return false;
      }
      return true;
    })
    .sort((a, b) =>
      sortOrder === "recent"
        ? b.updated_at.localeCompare(a.updated_at)
        : a.updated_at.localeCompare(b.updated_at)
    );

  const badgeStyle = (badge: string) => {
    const lower = badge.toLowerCase();
    if (lower.includes("map")) {
      return "bg-sky-500/20 text-sky-300 border-sky-500/30";
    }
    if (lower.includes("analyz")) {
      return "bg-emerald-500/20 text-emerald-300 border-emerald-500/30";
    }
    return "bg-amber-500/20 text-amber-300 border-amber-500/30";
  };

  return (
    <aside className="w-[300px] shrink-0 bg-[#111218] border-l border-[#222430] hidden xl:flex flex-col justify-between h-full p-4 overflow-y-auto space-y-5">
      {/* Recent Conversations */}
      <div className="space-y-3">
        <div className="flex items-center gap-2 text-xs font-semibold text-zinc-200">
          <Clock className="w-3.5 h-3.5 text-zinc-400" />
          Recent conversations
        </div>

        <div className="space-y-1.5">
          <span className="text-[11px] text-zinc-500">Filters:</span>
          <div className="grid grid-cols-2 gap-2">
            <select
              value={categoryFilter}
              onChange={(e) => setCategoryFilter(e.target.value)}
              className="bg-[#181A23] border border-[#262938] rounded-lg px-2.5 py-1.5 text-xs text-zinc-200 focus:outline-none focus:border-[#6E56CF]"
            >
              <option value="All">All Chats</option>
              <option value="Docs">Docs</option>
              <option value="Summaries">Summaries</option>
            </select>
            <select
              value={sortOrder}
              onChange={(e) =>
                setSortOrder(e.target.value as "recent" | "oldest")
              }
              className="bg-[#181A23] border border-[#262938] rounded-lg px-2.5 py-1.5 text-xs text-zinc-200 focus:outline-none focus:border-[#6E56CF]"
            >
              <option value="recent">Newest</option>
              <option value="oldest">Oldest</option>
            </select>
          </div>
        </div>

        <div className="space-y-1 max-h-[260px] overflow-y-auto pr-1">
          {filteredChats.length === 0 ? (
            <p className="text-xs text-zinc-500 py-3">
              No conversations yet. Ask DriveMind a question to start.
            </p>
          ) : (
            filteredChats.map((chat, idx) => {
              const isActive = chat.chat_id === activeChatId;
              return (
                <div
                  key={chat.chat_id}
                  className={`group flex items-center justify-between rounded-lg px-2.5 py-2 text-xs cursor-pointer transition-colors ${
                    isActive
                      ? "bg-[#1D202C] text-white"
                      : "text-zinc-400 hover:bg-[#181A23] hover:text-zinc-200"
                  }`}
                  onClick={() => onSelectChat(chat.chat_id)}
                >
                  <span className="truncate pr-2">
                    <span className="text-zinc-500 mr-1.5">{idx + 1}.</span>
                    {chat.title}
                  </span>
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      onDeleteChat(chat.chat_id);
                    }}
                    className="opacity-0 group-hover:opacity-100 text-zinc-500 hover:text-red-400 transition-opacity"
                    title="Delete chat"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              );
            })
          )}
        </div>
      </div>

      {/* Live Agent Activity Cards */}
      <div className="space-y-2.5">
        {activities.length === 0 ? (
          <>
            <div className="bg-[#171923] border border-[#252836] rounded-xl p-3 space-y-1.5">
              <span className="inline-block text-[10px] font-medium px-2 py-0.5 rounded-full border bg-sky-500/20 text-sky-300 border-sky-500/30">
                Mapping
              </span>
              <p className="text-xs font-medium text-zinc-200">
                Drive index ready
              </p>
              <p className="text-[11px] text-zinc-500 leading-relaxed">
                Connect Google Drive to map folders, PDFs, and Docs dynamically.
              </p>
            </div>
            <div className="bg-[#171923] border border-[#252836] rounded-xl p-3 space-y-1.5">
              <span className="inline-block text-[10px] font-medium px-2 py-0.5 rounded-full border bg-emerald-500/20 text-emerald-300 border-emerald-500/30">
                Analyzing
              </span>
              <p className="text-xs font-medium text-zinc-200">
                Gemini tool router active
              </p>
              <p className="text-[11px] text-zinc-500 leading-relaxed">
                14 Google Drive tools registered for multi-step execution.
              </p>
            </div>
          </>
        ) : (
          activities.slice(0, 4).map((ev) => (
            <div
              key={ev.event_id}
              className="bg-[#171923] border border-[#252836] rounded-xl p-3 space-y-1.5"
            >
              <span
                className={`inline-block text-[10px] font-medium px-2 py-0.5 rounded-full border ${badgeStyle(
                  ev.badge
                )}`}
              >
                {ev.badge}
              </span>
              <p className="text-xs font-medium text-zinc-100 truncate">
                {ev.title}
              </p>
              <p className="text-[11px] text-zinc-400 leading-relaxed">
                {ev.detail}
              </p>
            </div>
          ))
        )}
      </div>
    </aside>
  );
};
