"""Multi-step Gemini AI agent orchestrator with dynamic Google Drive tool calling."""

from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Any

from google import genai
from google.genai import types

from app.agent.tools import DriveToolExecutor, get_gemini_tool_declarations
from app.auth.google_oauth import GoogleAuthManager, OAuthNotConnectedError
from app.config import Settings
from app.database import Database
from app.drive.service import DriveService

MAX_AGENT_STEPS = 8

TOOL_FRIENDLY_LABELS: dict[str, str] = {
    "list_files": "Listing Google Drive files",
    "search_files": "Searching Google Drive metadata",
    "get_file_metadata": "Inspecting file metadata",
    "read_file": "Extracting document content",
    "summarize_file": "Generating structured summary",
    "search_file_content": "Searching inside document contents",
    "compare_files": "Comparing Google Drive documents",
    "get_recent_files": "Fetching recently modified files",
    "list_folders": "Listing Google Drive folders",
    "create_folder": "Creating Google Drive folder",
    "upload_file": "Uploading file to Google Drive",
    "move_file": "Moving file between folders",
    "rename_file": "Renaming Google Drive file",
    "delete_file": "Requesting deletion confirmation",
}

SYSTEM_PROMPT = """You are **Drive AI Assistant**, an intelligent agentic workspace assistant connected to the user's Google Drive.

Rules you MUST follow:
1. Always rely on real Google Drive tool outputs. Never invent filenames, IDs, links, or document contents.
2. For multi-step requests (e.g., "Summarize my project proposal" or "Upload this PDF to my Projects folder"), first search/list files or folders to find the exact ID, then read/summarize/upload cleanly.
3. If multiple matching files or folders exist and the user's target is ambiguous, list the candidates clearly and ask a brief clarification question.
4. When a user attaches a file (indicated by `staged_upload_id` in context):
   - If they specified a destination folder by name, call `list_folders` first to locate its `folder_id` (or ask if unsure/create if asked).
   - If they did not specify a folder and just said "upload to my Google Drive" or root, ask briefly which folder they prefer OR if they want it in the root folder unless clear.
   - Always verify the upload succeeded and share the returned `webViewLink`.
5. When `delete_file` or `upload_file` returns `requires_confirmation: true`, pause immediately and explain that confirmation is required in the UI before the destructive/overwrite action executes.
6. Keep responses clean and concise. When listing/searching files (`list_files`, `search_files`, `get_recent_files`, `list_folders`), the UI already renders rich interactive file/folder cards automatically below your message—so give a short, helpful summary (e.g. count, folders vs files, or grouped highlights) instead of dumping huge raw 25-row tables unless the user specifically asks for a table. Always include clickable Google Drive links when referencing specific files.
"""


class AgentOrchestrator:
    """Runs multi-step Gemini reasoning loops backed by real Drive tools."""

    def __init__(
        self,
        settings: Settings,
        db: Database,
        auth_manager: GoogleAuthManager,
    ) -> None:
        self.settings = settings
        self.db = db
        self.auth_manager = auth_manager

    def _get_gemini_client(self) -> genai.Client:
        if (
            not self.settings.gemini_api_key
            or self.settings.gemini_api_key.startswith("your_")
        ):
            raise RuntimeError(
                "GEMINI_API_KEY is not configured. Add a valid key to backend/.env."
            )
        return genai.Client(api_key=self.settings.gemini_api_key)

    def run_turn(
        self,
        session_id: str,
        chat_id: str,
        user_message: str,
        focus_mode: str = "Summarize reports",
        staged_upload_id: str | None = None,
        target_folder_id: str | None = None,
    ) -> dict[str, Any]:
        # Persist user message immediately
        user_meta: dict[str, Any] = {"focus_mode": focus_mode}
        if staged_upload_id:
            staged = self.db.get_staged_upload(staged_upload_id, session_id)
            if staged:
                user_meta["attachment"] = {
                    "upload_id": staged["upload_id"],
                    "filename": staged["original_filename"],
                    "mime_type": staged["mime_type"],
                    "size_bytes": staged["size_bytes"],
                }

        self.db.add_message(
            message_id=str(uuid.uuid4()),
            chat_id=chat_id,
            role="user",
            content=user_message,
            metadata=user_meta,
        )

        # Update chat title from first meaningful user message
        chat = self.db.get_chat(chat_id, session_id)
        if chat and chat["title"] == "New Drive Conversation":
            trimmed = user_message.strip()[:48]
            if len(user_message.strip()) > 48:
                trimmed += "..."
            self.db.update_chat_meta(chat_id, session_id, title=trimmed or "Drive Chat")

        try:
            creds = self.auth_manager.get_credentials(session_id)
        except OAuthNotConnectedError as exc:
            msg = self.db.add_message(
                message_id=str(uuid.uuid4()),
                chat_id=chat_id,
                role="assistant",
                content=(
                    f"{exc}\n\nClick **Connect Google Drive** in the left sidebar or Integrations tab to authorize access."
                ),
                metadata={"error": "not_connected"},
            )
            return msg

        try:
            client = self._get_gemini_client()
        except Exception as exc:
            msg = self.db.add_message(
                message_id=str(uuid.uuid4()),
                chat_id=chat_id,
                role="assistant",
                content=f"AI configuration error: {exc}",
                metadata={"error": "gemini_not_configured"},
            )
            return msg

        drive = DriveService(credentials=creds)
        executor = DriveToolExecutor(
            drive=drive,
            db=self.db,
            settings=self.settings,
            gemini_client=client,
            session_id=session_id,
            chat_id=chat_id,
        )

        history_rows = self.db.list_messages(chat_id)[-12:]
        contents: list[types.Content] = []
        for row in history_rows[:-1]:
            role = "user" if row["role"] == "user" else "model"
            contents.append(
                types.Content(role=role, parts=[types.Part.from_text(text=row["content"])])
            )

        context_lines = [f"[Active Focus Mode: {focus_mode}]"]
        if staged_upload_id:
            staged = self.db.get_staged_upload(staged_upload_id, session_id)
            if staged:
                context_lines.append(
                    f"[User attached local file: staged_upload_id='{staged['upload_id']}', "
                    f"filename='{staged['original_filename']}', mime_type='{staged['mime_type']}', "
                    f"size_bytes={staged['size_bytes']}, preferred_folder_id='{target_folder_id or 'unspecified'}']"
                )
        augmented_prompt = "\n".join(context_lines) + f"\n\nUser request: {user_message}"
        contents.append(
            types.Content(role="user", parts=[types.Part.from_text(text=augmented_prompt)])
        )

        tools = [types.Tool(function_declarations=get_gemini_tool_declarations())]
        config = types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            tools=tools,
            temperature=0.2,
        )

        steps: list[dict[str, Any]] = []
        final_text = ""

        for step_idx in range(1, MAX_AGENT_STEPS + 1):
            try:
                response = client.models.generate_content(
                    model=self.settings.gemini_model,
                    contents=contents,
                    config=config,
                )
            except Exception as exc:
                final_text = f"I encountered an error communicating with Gemini: {exc}"
                break

            candidate = response.candidates[0] if response.candidates else None
            if not candidate or not candidate.content:
                final_text = "I could not generate a response. Please try again."
                break

            contents.append(candidate.content)
            fn_calls = [
                part.function_call
                for part in (candidate.content.parts or [])
                if part.function_call is not None
            ]

            if not fn_calls:
                final_text = response.text or ""
                break

            fn_response_parts: list[types.Part] = []
            for call in fn_calls:
                tool_name = call.name or ""
                tool_args = dict(call.args or {})
                label = TOOL_FRIENDLY_LABELS.get(tool_name, f"Running {tool_name}")
                try:
                    tool_result = executor.execute(tool_name, tool_args)
                    status = (
                        "needs_confirmation"
                        if isinstance(tool_result, dict) and tool_result.get("requires_confirmation")
                        else "completed"
                    )
                    steps.append(
                        {
                            "phase": f"Phase {len(steps) + 1} — {label}",
                            "tool": tool_name,
                            "status": status,
                        }
                    )
                except Exception as exc:
                    tool_result = {"error": str(exc)}
                    steps.append(
                        {
                            "phase": f"Phase {len(steps) + 1} — {label}",
                            "tool": tool_name,
                            "status": "error",
                            "error": str(exc),
                        }
                    )

                fn_response_parts.append(
                    types.Part.from_function_response(
                        name=tool_name,
                        response={"result": json.loads(json.dumps(tool_result, default=str))},
                    )
                )

            contents.append(types.Content(role="user", parts=fn_response_parts))

            if executor.pending_confirmation:
                final_text = (
                    f"Confirmation required: {executor.pending_confirmation['description']}\n\n"
                    "Please confirm or cancel this action below before I proceed."
                )
                break

        if not final_text:
            final_text = "Completed the requested Google Drive operations."

        if executor.collected_summaries:
            self.db.update_chat_meta(chat_id, session_id, category_tag="Summaries")

        assistant_meta: dict[str, Any] = {
            "steps": steps,
            "files": executor.collected_files,
            "summaries": executor.collected_summaries,
            "comparisons": executor.collected_comparisons,
            "confirmation": executor.pending_confirmation,
        }
        return self.db.add_message(
            message_id=str(uuid.uuid4()),
            chat_id=chat_id,
            role="assistant",
            content=final_text,
            metadata=assistant_meta,
        )

    def execute_confirmed_action(
        self, session_id: str, confirmation_id: str, approve: bool
    ) -> dict[str, Any]:
        conf = self.db.get_confirmation(confirmation_id, session_id)
        if not conf:
            raise ValueError("Confirmation request not found.")
        if conf["status"] != "pending":
            raise ValueError(f"Confirmation already {conf['status']}.")

        if not approve:
            self.db.resolve_confirmation(confirmation_id, "cancelled")
            return self.db.add_message(
                message_id=str(uuid.uuid4()),
                chat_id=conf["chat_id"],
                role="assistant",
                content=f"Cancelled action: {conf['description']}",
                metadata={"steps": [{"phase": "Action Cancelled", "tool": conf["action_type"], "status": "cancelled"}]},
            )

        creds = self.auth_manager.get_credentials(session_id)
        drive = DriveService(credentials=creds)
        payload = conf["payload"]

        if conf["action_type"] == "delete_file":
            res = drive.delete_file(payload["file_id"])
            self.db.resolve_confirmation(confirmation_id, "approved")
            self.db.add_activity(
                event_id=str(uuid.uuid4()),
                session_id=session_id,
                badge="Ready to review",
                title=f"Deleted: {res['name']}",
                detail="File removed from Google Drive after confirmation.",
            )
            return self.db.add_message(
                message_id=str(uuid.uuid4()),
                chat_id=conf["chat_id"],
                role="assistant",
                content=f"Deleted **{res['name']}** (`{res['id']}`) from your Google Drive.",
                metadata={"steps": [{"phase": "File Deleted", "tool": "delete_file", "status": "completed"}]},
            )

        if conf["action_type"] == "overwrite_upload":
            staged = self.db.get_staged_upload(payload["staged_upload_id"], session_id)
            if not staged:
                raise ValueError("Staged upload file is no longer available.")
            uploaded = drive.upload_file(
                local_path=Path(staged["local_path"]),
                original_filename=staged["original_filename"],
                mime_type=staged["mime_type"],
                folder_id=payload.get("folder_id", "root"),
                overwrite_file_id=payload["existing_file_id"],
            )
            self.db.mark_staged_uploaded(staged["upload_id"], uploaded["id"])
            self.db.resolve_confirmation(confirmation_id, "approved")
            return self.db.add_message(
                message_id=str(uuid.uuid4()),
                chat_id=conf["chat_id"],
                role="assistant",
                content=(
                    f"Overwrote and verified **{uploaded['name']}** in Google Drive: "
                    f"[Open in Drive]({uploaded['webViewLink']})"
                ),
                metadata={
                    "steps": [{"phase": "File Overwritten & Verified", "tool": "upload_file", "status": "completed"}],
                    "files": [uploaded],
                },
            )

        raise ValueError(f"Unsupported confirmation action: {conf['action_type']}")
