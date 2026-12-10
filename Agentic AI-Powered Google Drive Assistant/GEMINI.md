# Workspace Rules: Drive AI Assistant

- **No Mocked Drive or Hardcoded AI Replies**: All Google Drive operations must use the real Google Drive API v3 (`google-api-python-client`) with authenticated OAuth 2.0 credentials, and all agent reasoning/summaries must call the live Gemini API (`google-genai`).
- **Security First**: Never expose `GEMINI_API_KEY`, `GOOGLE_CLIENT_SECRET`, or OAuth tokens to the frontend. Store OAuth tokens encrypted at rest in SQLite and validate every `file_id` and session on the backend.
- **Explicit Confirmation for Destructive/Overwrite Actions**: Never delete files (`delete_file`) or overwrite existing files (`upload_file`) without explicit user confirmation.
- **Clean Architecture**: Keep FastAPI routes thin, Google Drive & parsing logic under `backend/app/drive/`, Gemini tool orchestration under `backend/app/agent/`, OAuth under `backend/app/auth/`, and React UI components modular under `frontend/src/components/`.
- **Verify Every Change**: Run `pytest -v` in `backend/` and `npm run build` in `frontend/` after edits.
