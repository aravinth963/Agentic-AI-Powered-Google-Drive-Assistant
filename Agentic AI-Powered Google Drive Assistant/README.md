# DriveMind — Drive AI Assistant

A full-stack **Agentic AI-Powered Google Drive Assistant** built with **React + TypeScript + Tailwind CSS**, **FastAPI + SQLite**, **Google OAuth 2.0 + Google Drive API v3**, and **Google Gemini API** multi-step tool calling.

---

## Key Capabilities

- **Google OAuth 2.0 Authentication**: Connect and disconnect your Google account securely with Fernet-encrypted token storage in SQLite and automatic token refresh.
- **8 Core Google Drive Tools**: `list_files`, `search_files`, `get_file_metadata`, `read_file` (Google Docs, Sheets, Slides, PDF, DOCX, XLSX, TXT/CSV), `summarize_file`, `search_file_content`, `compare_files`, and `get_recent_files`.
- **File Upload & Drive Management**: Paperclip & drag-and-drop upload in chat, folder listing, folder creation, file moving, renaming, and confirmation-gated deletion/overwrites (`upload_file`, `create_folder`, `list_folders`, `move_file`, `rename_file`, `delete_file`).
- **3-Column Dark AI Workspace**: Left navigation rail, center focus/chat workspace with multi-step agent execution phases, clickable Drive file cards & structured summaries, and right-hand recent conversations & live activity panel.

---

## 1. Google Cloud OAuth & Gemini Setup

1. Go to [Google Cloud Console](https://console.cloud.google.com/).
2. Create or select a project, then go to **APIs & Services -> Library** and enable **Google Drive API**.
3. Go to **APIs & Services -> OAuth consent screen**:
   - Choose **External** (or Internal for Google Workspace orgs).
   - Add your Google email under **Test users**.
4. Go to **APIs & Services -> Credentials -> Create Credentials -> OAuth client ID**:
   - Application type: **Web application**
   - Authorized JavaScript origins: `http://localhost:5173`
   - Authorized redirect URIs: `http://localhost:8000/api/auth/google/callback`
5. Obtain a **Gemini API Key** from [Google AI Studio](https://aistudio.google.com/).
6. Copy `backend/.env.example` to `backend/.env` and fill in:
   - `GEMINI_API_KEY`
   - `GOOGLE_CLIENT_ID`
   - `GOOGLE_CLIENT_SECRET`

---

## 2. Run Locally

### Backend (FastAPI)
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8000
```

### Frontend (React + Vite + Tailwind)
```bash
cd frontend
npm install
npm run dev
```

Open **http://localhost:5173** in your browser.

---

## 3. Verification Commands

```bash
# Backend unit & API tests
cd backend && PYTHONPATH=. .venv/bin/pytest -v

# Frontend TypeScript check & production build
cd frontend && npm run build
```

---

## 4. Antigravity Kit & Docs

- [prd.md](prd.md) — Product Requirements Document
- [implementation.md](implementation.md) — Technical architecture & OAuth setup
- [description.md](description.md) — Plain-English overview
- [FILE_STRUCTURE.md](FILE_STRUCTURE.md) — Annotated repository map
- [PROMPT.md](PROMPT.md) — Ready-to-paste Antigravity build prompt
- [drive-ai-assistant-kit.zip](drive-ai-assistant-kit.zip) — Portable zip containing all `.md` files, `GEMINI.md`, prompt, and `.agents/skills/`
