# File Structure

```text
drive-ai-assistant/
├── .agents/
│   └── skills/
│       ├── drive-agent-tools/
│       │   └── SKILL.md                  # Skill: Google Drive API tools & Gemini function calling
│       └── mindlink-ui-builder/
│           └── SKILL.md                  # Skill: 3-column dark-mode React/Tailwind AI workspace UI
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── config.py                     # Environment settings & secrets loader
│   │   ├── database.py                   # SQLite schema & session/token/chat/activity store
│   │   ├── main.py                       # FastAPI entrypoint & CORS setup
│   │   ├── auth/
│   │   │   ├── __init__.py
│   │   │   └── google_oauth.py           # OAuth 2.0 URL builder, callback, Fernet encryption, refresh
│   │   ├── drive/
│   │   │   ├── __init__.py
│   │   │   ├── file_parser.py            # Text extraction (Google Docs, PDF, DOCX, TXT/CSV)
│   │   │   └── service.py                # Real Google Drive API v3 wrapper (read + upload + manage)
│   │   ├── agent/
│   │   │   ├── __init__.py
│   │   │   ├── orchestrator.py           # Multi-step Gemini tool-calling loop & confirmation gating
│   │   │   └── tools.py                  # 14 Drive tools (8 core + 6 upload/management)
│   │   └── routes/
│   │       ├── __init__.py
│   │       ├── auth_routes.py            # /api/auth/google/* endpoints
│   │       ├── chat_routes.py            # /api/chats, /api/chat/message, /api/chat/confirm
│   │       ├── drive_routes.py           # /api/drive/files, /folders, /upload, /recent
│   │       └── workspace_routes.py       # /api/workspace/overview
│   ├── tests/
│   │   ├── test_api_routes.py
│   │   ├── test_file_parser.py
│   │   └── test_tools_and_security.py
│   ├── .env.example
│   └── requirements.txt
├── frontend/
│   ├── index.html
│   ├── package.json
│   ├── postcss.config.js
│   ├── tailwind.config.js
│   ├── tsconfig.json
│   ├── vite.config.ts
│   └── src/
│       ├── App.tsx
│       ├── index.css
│       ├── main.tsx
│       ├── services/
│       │   └── api.ts
│       ├── types/
│       │   └── index.ts
│       └── components/
│           ├── ChatWorkspace.tsx         # Center agent chat, focus pills, file/summary cards, uploader
│           ├── ConfirmActionModal.tsx    # Inline/modal confirmation for delete & overwrite
│           ├── DocumentsView.tsx         # Dedicated Documents, Summaries, Insights, Integrations views
│           ├── LeftSidebar.tsx           # Search, Ask AI nav, view counters, Drive connection card
│           └── RightPanel.tsx            # Recent conversations + live agent task cards
├── description.md                        # Plain-English project overview
├── FILE_STRUCTURE.md                     # Annotated project layout
├── GEMINI.md                             # Antigravity workspace rules
├── implementation.md                     # Architecture, OAuth setup & run guide
├── prd.md                                # Product Requirements Document
├── PROMPT.md                             # Ready-to-paste Antigravity build prompt
├── README.md                             # Quickstart & Google Cloud setup instructions
└── drive-ai-assistant-kit.zip            # Portable zip with all docs, skills, prompt & structure
```
