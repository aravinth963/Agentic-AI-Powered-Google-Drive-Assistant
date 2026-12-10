---
name: mindlink-ui-builder
description: >-
  Guides maintaining and extending the 3-column dark-mode React + TypeScript +
  Tailwind UI for Drive AI Assistant. Use when updating the sidebar, chat
  composer, drag-and-drop Drive uploader, summary/file cards, or right-hand
  activity/context panel.
---

# MindLink-Style 3-Column Dark UI Builder

Maintain the visual hierarchy and color system in `frontend/src/`:

1. **Layout**:
   - Left Rail (`LeftSidebar.tsx`): Search input, `Ask AI` chats, workspace view switchers (`Documents`, `Summaries`, `Sessions`, `Insights`, `Activity`, `Integrations`), and Google Drive connection status card.
   - Center Workspace (`ChatWorkspace.tsx` / `DocumentsView.tsx`): Greeting header, Focus mode pills, main rounded chat container with AI phase/tool execution steps, Drive file cards, structured summaries, confirmation prompts, and drag-and-drop + paperclip upload bar.
   - Right Panel (`RightPanel.tsx`): Recent conversations with `All/Docs/Summaries` filters and live agent task cards (`Mapping`, `Analyzing`, `Ready to review`).
2. **No Hardcoded Responses**: All chat turns, summaries, file cards, and Drive actions must call `frontend/src/services/api.ts`.
3. **Verification**:
   - Run `cd frontend && npm run build` to verify TypeScript and Vite production bundling.
