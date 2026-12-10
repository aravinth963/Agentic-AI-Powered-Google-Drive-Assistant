---
name: drive-agent-tools
description: >-
  Guides implementing, validating, and extending Google Drive API v3 tools and
  Gemini API function calling in the Drive AI Assistant FastAPI backend. Use
  when adding Drive tools, modifying OAuth token handling, file text parsing,
  or agentic multi-step orchestration.
---

# Drive Agent Tools & Orchestration

Follow these rules when editing `backend/app/`:

1. **Real Google Drive API Only**: Use `googleapiclient.discovery.build("drive", "v3", credentials=creds)` via `DriveService` in `backend/app/drive/service.py`. Never return mock Drive data.
2. **Real Gemini Tool Calling**: Register all tools in `backend/app/agent/tools.py` and invoke Gemini through `google.genai` in `backend/app/agent/orchestrator.py`.
3. **Security & Validation**:
   - Validate every `file_id` / `folder_id` with `validate_drive_id()`.
   - Gate `delete_file` and overwrite `upload_file` behind explicit confirmation (`pending_confirmations` table in SQLite).
   - Store OAuth tokens encrypted with Fernet in `oauth_tokens`.
4. **Verification**:
   - Run `cd backend && .venv/bin/pytest -v` after any backend change.
