# Project Description (`description.md`)

## What This Project Does
**Drive AI Assistant** is an agentic AI workspace that connects your **Google Drive** to **Google Gemini** so you can interact with your files through natural language conversation.

Instead of manually hunting through folders or downloading documents one by one, you can ask the assistant in plain English to:
1. **Find & Inspect Files**: List files, filter by type (PDFs, Google Docs, Sheets, Folders), inspect metadata, or find recently modified documents.
2. **Read, Search Content & Summarize**: Extract text from Google Docs, PDFs, DOCX, and TXT files, search *inside* document contents, and generate structured summaries (Overview, Main Points, Key Findings, Action Items, Conclusion, and clickable Drive links).
3. **Compare Documents**: Cross-reference two Drive documents and explain their similarities and differences.
4. **Upload & Organize Google Drive Files**: Attach or drag-and-drop local files right into the chat composer to upload them directly to Google Drive (root or a chosen folder), create folders, move files, rename files, and safely delete files with explicit confirmation prompts.

## User Experience
The frontend replicates a sleek dark-mode 3-column AI workspace:
- **Left Navigation Rail**: Quick search, Ask AI chats, Documents browser, saved Summaries, Insights, Activity log, and Google Drive OAuth integration status.
- **Center Agent Workspace**: Focus pills (`Summarize reports`, `Extract key insights`, `Compare projects`, `Answer questions`, `Upload & Organize`), live agent execution phase cards, clickable Google Drive file cards, structured summary panels, and an integrated drag-and-drop upload composer.
- **Right Context Panel**: Filterable recent conversations and live agent task status cards (`Mapping`, `Analyzing`, `Ready to review`).
