# Product Requirements Document (PRD): Drive AI Assistant

## 1. Overview
**Drive AI Assistant** is a full-stack, agentic AI web application that connects directly to a user's **Google Drive** via **Google OAuth 2.0** and lets them search, read, summarize, compare, upload, and organize Drive files through natural language conversation powered by **Google Gemini** tool calling.

The UI adopts a modern **dark-mode 3-column AI workspace** layout:
- **Left Navigation Rail**: Search, Ask AI (`New chat`, `Recent chats`), `Documents`, `Summaries`, `Sessions`, `Insights`, `Activity`, `Integrations`, and Google Drive connection status.
- **Center Agent Canvas**: Focus mode pills, welcome screen with suggested prompts, real-time agent reasoning/tool-execution phase cards, rich file cards, structured summaries, inline confirmation prompts, and drag-and-drop / paperclip file upload directly in chat.
- **Right Context & Activity Panel**: Filterable recent conversations and live task/status cards (`Mapping`, `Analyzing`, `Ready to review`).

## 2. Technology Stack
- **Frontend**: React.js, TypeScript, Tailwind CSS, Vite, Lucide Icons
- **Backend**: Python 3.12+, FastAPI, Uvicorn, Pydantic
- **AI**: Google Gemini API (`google-genai`, configurable model defaulting to `gemini-3.5-flash`) with dynamic multi-step function calling
- **Google Integration**: Google OAuth 2.0 (`google-auth-oauthlib`, `google-auth`) + Google Drive API v3 (`google-api-python-client`)
- **Database**: SQLite (sessions, encrypted OAuth tokens, chat history, structured summaries, activity logs, pending confirmations)
- **File Parsing**: `pypdf` (PDF), `python-docx` (DOCX), Google Workspace exports (Docs/Sheets/Slides), plain text/CSV/Markdown

## 3. Core Functional Requirements

### FR-1: Google OAuth 2.0 Authentication
- Users can sign in with Google, authorize Google Drive access, view their connected Google account email/avatar, and disconnect at any time.
- Minimum required scopes for full read + upload/management: `https://www.googleapis.com/auth/drive`, `openid`, `userinfo.email`, `userinfo.profile` (with optional `GOOGLE_DRIVE_READONLY=true` config using `drive.readonly`).
- OAuth tokens are encrypted via Fernet before persistence in SQLite and automatically refreshed when expired.

### FR-2: Core Google Drive Agent Tools
1. `list_files(folder_id, page_size)` — list files with name, ID, MIME type, modified date, size, and `webViewLink`.
2. `search_files(query, file_type)` — search by filename/metadata and filter by file type (`pdf`, `doc`, `sheet`, `folder`, `image`, etc.).
3. `get_file_metadata(file_id)` — validate `file_id` and return full metadata.
4. `read_file(file_id)` — extract clean text from Google Docs, PDFs, DOCX, Sheets, Slides, TXT/CSV.
5. `summarize_file(file_id)` — read file content and generate a structured Gemini summary containing: Document Title, Short Overview, Main Points, Important Information, Key Findings, Action Items, Conclusion, and Original Google Drive Link.
6. `search_file_content(query)` — search inside accessible Drive documents (`fullText`) and return matching snippets + file links.
7. `compare_files(file_id_1, file_id_2)` — read two documents and synthesize similarities, differences, and key takeaways.
8. `get_recent_files(limit)` — list most recently modified files.

### FR-3: File Upload & Drive Management (Section 11)
- Paperclip button, drag-and-drop onto chat composer, file metadata preview (name, size, MIME type), upload progress bar, and success/failure notifications.
- Supported formats: `PDF`, `DOCX`, `DOC`, `TXT`, `XLSX`, `XLS`, `CSV`, `PPTX`, `PPT`, `PNG`, `JPG`, `JPEG`.
- Agent tools:
  - `upload_file(staged_file_id, folder_id="root", confirm_overwrite=False)` (multipart & resumable upload via Drive API)
  - `create_folder(folder_name, parent_folder_id="root")`
  - `list_folders(parent_folder_id=None)`
  - `move_file(file_id, target_folder_id)`
  - `rename_file(file_id, new_name)`
  - `delete_file(file_id, confirmed=False)`

### FR-4: Security & Guardrails
- API keys and OAuth secrets remain strictly server-side.
- File IDs validated against strict regex (`^[a-zA-Z0-9_-]{5,128}$`) and user authorization.
- **Delete** and **Overwrite** operations halt for explicit user confirmation via UI confirmation card before execution.

## 4. Success Criteria
1. Real OAuth login connects a user's Google account and unlocks live Google Drive tools.
2. Multi-step natural language queries dynamically invoke Gemini function calling and render file cards, phase steps, and structured summaries.
3. File uploads transfer actual files into the authenticated user's Google Drive and return verified `webViewLink` links.
4. Backend unit/API tests and frontend TypeScript production build pass cleanly.
