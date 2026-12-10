# Antigravity Build Prompt (`PROMPT.md`)

Paste this prompt into Antigravity inside a workspace containing `prd.md`, `implementation.md`, `description.md`, `FILE_STRUCTURE.md`, `GEMINI.md`, and `.agents/skills/`:

---

```text
Read `prd.md`, `implementation.md`, `description.md`, `FILE_STRUCTURE.md`, and check the workspace skills under `.agents/skills/`.

Build **Drive AI Assistant**, a complete, production-ready full-stack web application using:
- Frontend: React.js + TypeScript + Tailwind CSS (Vite) styled as a dark-mode 3-column AI workspace (Left Navigation Rail with Search/Ask AI/Documents/Summaries/Insights/Activity/Integrations; Center Workspace with Focus pills, live multi-step agent phase cards, clickable Drive file cards, structured summary cards, and drag-and-drop/paperclip upload composer; Right Context Panel with filterable Recent Conversations and live Agent Task cards).
- Backend: Python + FastAPI + SQLite + Google OAuth 2.0 + real Google Drive API v3 (`google-api-python-client`) + Google Gemini API (`google-genai`) multi-step function calling.

Implement all 8 core Google Drive tools (`list_files`, `search_files`, `get_file_metadata`, `read_file`, `summarize_file`, `search_file_content`, `compare_files`, `get_recent_files`) AND all 6 upload/management tools (`upload_file`, `create_folder`, `list_folders`, `move_file`, `rename_file`, `delete_file`) with strict file ID validation, Fernet-encrypted OAuth tokens in SQLite, automatic token refresh, and explicit user confirmation before deleting or overwriting files.

Do not mock Google Drive files or hardcode chatbot answers. Provide `requirements.txt`, `.env.example`, `README.md` with Google Cloud OAuth setup instructions, backend `pytest` unit/API tests, and verify both `pytest -v` and `npm run build` pass.
```
