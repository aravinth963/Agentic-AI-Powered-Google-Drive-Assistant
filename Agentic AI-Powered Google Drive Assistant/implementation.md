# Implementation Guide: Drive AI Assistant

## 1. System Architecture

```text
┌───────────────────────────────────────────────────────────────────────────┐
│              React + TypeScript + Tailwind Frontend (Vite)                │
│  LeftSidebar (Nav + Drive Status) | ChatWorkspace (Focus, Chat, Upload)   │
│  RightPanel (Recent Convos + Live Agent Activity Cards)                   │
└───────────────────────────────┬───────────────────────────────────────────┘
                                │ REST + Multipart Upload (CORS / Proxy)
                                ▼
┌───────────────────────────────────────────────────────────────────────────┐
│                         FastAPI Backend (Python)                          │
│  Routes: /api/auth/*  |  /api/chat/*  |  /api/drive/*  |  /api/workspace/*│
├───────────────────────────────┬───────────────────────────────────────────┤
│   Gemini Agent Orchestrator   │       Google OAuth 2.0 + Drive v3         │
│   (backend/app/agent/)        │       (backend/app/auth & drive/)         │
│   - Tool declarations (14)    │       - Fernet-encrypted SQLite tokens    │
│   - Multi-step execution loop │       - Multipart/Resumable uploads       │
│   - Confirmation gating       │       - PDF / DOCX / Google Docs parser   │
└───────────────────────────────┴───────────────────┬───────────────────────┘
                                                    ▼
                                        ┌───────────────────────┐
                                        │  SQLite (drive_ai.db) │
                                        │  sessions, oauth,     │
                                        │  chats, summaries,    │
                                        │  staged_uploads, logs │
                                        └───────────────────────┘
```

## 2. Multi-Step Agentic Loop (`backend/app/agent/orchestrator.py`)
1. User submits a prompt (plus optional staged upload ID and active focus mode).
2. Orchestrator loads recent session messages and injects system instructions + 14 Gemini function declarations from `tools.py`.
3. Loop (up to `MAX_STEPS = 8`):
   - Call `client.models.generate_content(model=GEMINI_MODEL, contents=..., config=GenerateContentConfig(tools=...))`.
   - If Gemini returns `function_calls`:
     - Execute each requested tool via `DriveToolExecutor`.
     - Record an `AgentStep` (`tool_name`, `label`, `status`: `completed` | `needs_confirmation` | `error`).
     - If a tool returns `requires_confirmation: True` (e.g., `delete_file` or `upload_file` overwrite), save a `pending_confirmations` row in SQLite and return immediately so the UI shows an inline confirmation card.
     - Otherwise append `FunctionResponse` parts and continue the loop.
   - When Gemini returns text without further tool calls, extract structured artifacts (`files`, `summary`, `comparison`, `steps`) and persist the assistant response + activity logs to SQLite.

## 3. Google Cloud OAuth Setup
1. Open [Google Cloud Console](https://console.cloud.google.com/).
2. Create or select a project and enable the **Google Drive API**.
3. Configure the **OAuth consent screen** (External for testing; add your Gmail under **Test users**).
4. Create **Credentials -> OAuth client ID -> Web application**:
   - Authorized JavaScript origins: `http://localhost:5173`
   - Authorized redirect URIs: `http://localhost:8000/api/auth/google/callback`
5. Copy `Client ID` and `Client Secret` into `backend/.env` along with `GEMINI_API_KEY`.

## 4. Local Development Commands

### Backend
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env  # Fill in GEMINI_API_KEY, GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET
uvicorn app.main:app --reload --port 8000
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

### Verification
```bash
cd backend && .venv/bin/pytest -v
cd frontend && npm run build
```
