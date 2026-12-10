import React, { useCallback, useEffect, useState } from "react";
import { LeftSidebar } from "./components/LeftSidebar";
import { ChatWorkspace } from "./components/ChatWorkspace";
import { RightPanel } from "./components/RightPanel";
import { DocumentsView } from "./components/DocumentsView";
import { api } from "./services/api";
import {
  ActivityEvent,
  AuthStatus,
  ChatMessage,
  ChatSession,
  DriveFile,
  FocusMode,
  NavTab,
  SavedSummaryRecord,
} from "./types";

export const App: React.FC = () => {
  const [activeTab, setActiveTab] = useState<NavTab>("ask");
  const [focusMode, setFocusMode] = useState<FocusMode>("Summarize reports");
  const [searchQuery, setSearchQuery] = useState("");
  const [authStatus, setAuthStatus] = useState<AuthStatus | null>(null);
  const [chats, setChats] = useState<ChatSession[]>([]);
  const [activeChatId, setActiveChatId] = useState<string>("");
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [summaries, setSummaries] = useState<SavedSummaryRecord[]>([]);
  const [activities, setActivities] = useState<ActivityEvent[]>([]);
  const [counts, setCounts] = useState({ chats: 0, summaries: 0, activities: 0 });
  const [folders, setFolders] = useState<DriveFile[]>([]);
  const [loading, setLoading] = useState(false);
  const [bannerError, setBannerError] = useState<string | null>(null);

  const refreshWorkspace = useCallback(async () => {
    try {
      const [auth, overview] = await Promise.all([
        api.getAuthStatus(),
        api.getWorkspaceOverview(),
      ]);
      setAuthStatus(auth);
      setChats(overview.chats);
      setSummaries(overview.summaries);
      setActivities(overview.activities);
      setCounts(overview.counts);

      if (auth.connected) {
        api
          .listDriveFolders()
          .then((res) => setFolders(res.folders))
          .catch(() => {});
      } else {
        setFolders([]);
      }
      return overview.chats;
    } catch (err) {
      setBannerError(
        err instanceof Error ? err.message : "Backend API unreachable."
      );
      return [];
    }
  }, []);

  const loadChat = useCallback(async (chatId: string) => {
    setActiveChatId(chatId);
    setActiveTab("ask");
    try {
      const data = await api.getChatMessages(chatId);
      setMessages(data.messages);
    } catch {
      setMessages([]);
    }
  }, []);

  const handleNewChat = useCallback(async () => {
    setActiveTab("ask");
    try {
      const { chat } = await api.createChat("New Drive Conversation", focusMode);
      setActiveChatId(chat.chat_id);
      setMessages([]);
      await refreshWorkspace();
    } catch (err) {
      setBannerError(
        err instanceof Error ? err.message : "Failed to create chat."
      );
    }
  }, [focusMode, refreshWorkspace]);

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    if (params.get("oauth") === "error") {
      setBannerError(params.get("reason") || "Google OAuth login failed.");
    }
    if (params.has("oauth") || params.has("session")) {
      window.history.replaceState({}, "", window.location.pathname);
    }

    void (async () => {
      const loadedChats = await refreshWorkspace();
      if (loadedChats.length > 0) {
        await loadChat(loadedChats[0].chat_id);
      } else {
        const created = await api
          .createChat("New Drive Conversation", "Summarize reports")
          .catch(() => null);
        if (created) {
          setActiveChatId(created.chat.chat_id);
          await refreshWorkspace();
        }
      }
    })();
  }, [loadChat, refreshWorkspace]);

  const handleConnectDrive = async () => {
    setBannerError(null);
    try {
      const { authorization_url } = await api.getGoogleLoginUrl();
      window.location.href = authorization_url;
    } catch (err) {
      setBannerError(
        err instanceof Error ? err.message : "Unable to start Google OAuth flow."
      );
    }
  };

  const handleDisconnectDrive = async () => {
    await api.disconnectGoogle();
    await refreshWorkspace();
  };

  const handleSendMessage = async (
    text: string,
    stagedUploadId?: string | null,
    targetFolderId?: string | null
  ) => {
    let targetChatId = activeChatId;
    if (!targetChatId) {
      const { chat } = await api.createChat("New Drive Conversation", focusMode);
      targetChatId = chat.chat_id;
      setActiveChatId(targetChatId);
    }

    const optimisticUser: ChatMessage = {
      message_id: `temp-${Date.now()}`,
      chat_id: targetChatId,
      role: "user",
      content: text,
      created_at: new Date().toISOString(),
      metadata: { focus_mode: focusMode },
    };
    setMessages((prev) => [...prev, optimisticUser]);
    setLoading(true);
    setBannerError(null);

    try {
      await api.sendMessage(targetChatId, {
        message: text,
        focus_mode: focusMode,
        staged_upload_id: stagedUploadId,
        target_folder_id: targetFolderId,
      });
      const updated = await api.getChatMessages(targetChatId);
      setMessages(updated.messages);
      await refreshWorkspace();
    } catch (err) {
      setBannerError(
        err instanceof Error ? err.message : "Failed to send message."
      );
    } finally {
      setLoading(false);
    }
  };

  const handleConfirmAction = async (
    confirmationId: string,
    approve: boolean
  ) => {
    setLoading(true);
    try {
      await api.confirmAction(confirmationId, approve);
      if (activeChatId) {
        const updated = await api.getChatMessages(activeChatId);
        setMessages(updated.messages);
      }
      await refreshWorkspace();
    } catch (err) {
      setBannerError(
        err instanceof Error ? err.message : "Confirmation action failed."
      );
    } finally {
      setLoading(false);
    }
  };

  const handleDeleteChat = async (chatId: string) => {
    await api.deleteChat(chatId);
    const remaining = await refreshWorkspace();
    if (chatId === activeChatId) {
      if (remaining.length > 0) {
        await loadChat(remaining[0].chat_id);
      } else {
        await handleNewChat();
      }
    }
  };

  return (
    <div className="h-screen w-screen bg-[#0C0D12] text-zinc-100 flex flex-col overflow-hidden">
      {bannerError && (
        <div className="bg-rose-500/15 border-b border-rose-500/30 px-4 py-2 text-xs text-rose-200 flex items-center justify-between shrink-0">
          <span>{bannerError}</span>
          <button
            onClick={() => setBannerError(null)}
            className="text-rose-300 hover:text-white underline"
          >
            Dismiss
          </button>
        </div>
      )}

      <div className="flex-1 flex min-h-0 overflow-hidden">
        <LeftSidebar
          activeTab={activeTab}
          onSelectTab={setActiveTab}
          onNewChat={() => void handleNewChat()}
          searchQuery={searchQuery}
          onSearchChange={setSearchQuery}
          counts={counts}
          authStatus={authStatus}
          onConnectDrive={() => void handleConnectDrive()}
          onDisconnectDrive={() => void handleDisconnectDrive()}
        />

        {activeTab === "ask" ? (
          <ChatWorkspace
            authStatus={authStatus}
            focusMode={focusMode}
            onFocusChange={setFocusMode}
            messages={messages}
            loading={loading}
            folders={folders}
            onSendMessage={handleSendMessage}
            onStageFile={api.stageAttachmentWithProgress}
            onConfirmAction={handleConfirmAction}
            onResetChat={() => void handleNewChat()}
            onConnectDrive={() => void handleConnectDrive()}
          />
        ) : (
          <DocumentsView
            tab={activeTab}
            authStatus={authStatus}
            chats={chats}
            summaries={summaries}
            activities={activities}
            onConnectDrive={() => void handleConnectDrive()}
            onDisconnectDrive={() => void handleDisconnectDrive()}
            onSelectChat={(id) => void loadChat(id)}
            onAskAboutFile={(prompt) => {
              setActiveTab("ask");
              void handleSendMessage(prompt, null, null);
            }}
          />
        )}

        <RightPanel
          chats={chats}
          activeChatId={activeChatId}
          onSelectChat={(id) => void loadChat(id)}
          onDeleteChat={(id) => void handleDeleteChat(id)}
          activities={activities}
          searchQuery={searchQuery}
        />
      </div>
    </div>
  );
};

export default App;
