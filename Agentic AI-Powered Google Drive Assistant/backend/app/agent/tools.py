"""Google Drive tool declarations and safe execution layer for Gemini agent."""

from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Any

from google import genai
from google.genai import types

from app.config import Settings
from app.database import Database
from app.drive.service import DriveService


def get_gemini_tool_declarations() -> list[types.FunctionDeclaration]:
    """Return Gemini function declarations for all 14 Google Drive tools."""
    return [
        types.FunctionDeclaration(
            name="list_files",
            description="List files in the user's Google Drive or inside a specific folder.",
            parameters=types.Schema(
                type=types.Type.OBJECT,
                properties={
                    "folder_id": types.Schema(
                        type=types.Type.STRING,
                        description="Optional Google Drive folder ID (omit for all files, or 'root').",
                    ),
                    "page_size": types.Schema(
                        type=types.Type.INTEGER,
                        description="Max number of files to return (default 25).",
                    ),
                },
            ),
        ),
        types.FunctionDeclaration(
            name="search_files",
            description="Search Google Drive files by filename and optional file type filter (pdf, doc, docx, sheet, pptx, txt, csv, folder, png, jpg).",
            parameters=types.Schema(
                type=types.Type.OBJECT,
                properties={
                    "query": types.Schema(
                        type=types.Type.STRING,
                        description="Filename keyword or empty string when filtering only by file_type.",
                    ),
                    "file_type": types.Schema(
                        type=types.Type.STRING,
                        description="Optional file type filter such as pdf, doc, docx, sheet, txt, folder.",
                    ),
                },
                required=["query"],
            ),
        ),
        types.FunctionDeclaration(
            name="get_file_metadata",
            description="Retrieve detailed metadata for a Google Drive file ID.",
            parameters=types.Schema(
                type=types.Type.OBJECT,
                properties={
                    "file_id": types.Schema(type=types.Type.STRING, description="Google Drive file ID."),
                },
                required=["file_id"],
            ),
        ),
        types.FunctionDeclaration(
            name="read_file",
            description="Extract and return the full text content of a Google Doc, PDF, DOCX, XLSX, or TXT file.",
            parameters=types.Schema(
                type=types.Type.OBJECT,
                properties={
                    "file_id": types.Schema(type=types.Type.STRING, description="Google Drive file ID."),
                },
                required=["file_id"],
            ),
        ),
        types.FunctionDeclaration(
            name="summarize_file",
            description="Read a Google Drive file and generate a structured AI summary (title, overview, main points, important info, key findings, action items, conclusion, Drive link).",
            parameters=types.Schema(
                type=types.Type.OBJECT,
                properties={
                    "file_id": types.Schema(type=types.Type.STRING, description="Google Drive file ID to summarize."),
                },
                required=["file_id"],
            ),
        ),
        types.FunctionDeclaration(
            name="search_file_content",
            description="Search for text/keywords inside the content of accessible Google Drive documents.",
            parameters=types.Schema(
                type=types.Type.OBJECT,
                properties={
                    "query": types.Schema(type=types.Type.STRING, description="Keywords to search inside document text."),
                },
                required=["query"],
            ),
        ),
        types.FunctionDeclaration(
            name="compare_files",
            description="Compare two Google Drive documents and analyze their similarities and differences.",
            parameters=types.Schema(
                type=types.Type.OBJECT,
                properties={
                    "file_id_1": types.Schema(type=types.Type.STRING, description="First Google Drive file ID."),
                    "file_id_2": types.Schema(type=types.Type.STRING, description="Second Google Drive file ID."),
                },
                required=["file_id_1", "file_id_2"],
            ),
        ),
        types.FunctionDeclaration(
            name="get_recent_files",
            description="Return the most recently modified files in Google Drive.",
            parameters=types.Schema(
                type=types.Type.OBJECT,
                properties={
                    "limit": types.Schema(type=types.Type.INTEGER, description="Maximum files to return (default 10)."),
                },
            ),
        ),
        types.FunctionDeclaration(
            name="list_folders",
            description="List folders in Google Drive so files can be uploaded to or moved into a specific folder.",
            parameters=types.Schema(
                type=types.Type.OBJECT,
                properties={
                    "parent_folder_id": types.Schema(type=types.Type.STRING, description="Optional parent folder ID."),
                },
            ),
        ),
        types.FunctionDeclaration(
            name="create_folder",
            description="Create a new folder in Google Drive.",
            parameters=types.Schema(
                type=types.Type.OBJECT,
                properties={
                    "folder_name": types.Schema(type=types.Type.STRING, description="Name of the new folder."),
                    "parent_folder_id": types.Schema(type=types.Type.STRING, description="Parent folder ID (default 'root')."),
                },
                required=["folder_name"],
            ),
        ),
        types.FunctionDeclaration(
            name="upload_file",
            description="Upload a staged local attachment to the user's Google Drive. Checks for duplicate filenames and requests confirmation before overwriting.",
            parameters=types.Schema(
                type=types.Type.OBJECT,
                properties={
                    "staged_upload_id": types.Schema(type=types.Type.STRING, description="Staged attachment ID provided in user message context."),
                    "folder_id": types.Schema(type=types.Type.STRING, description="Target Google Drive folder ID (default 'root')."),
                },
                required=["staged_upload_id"],
            ),
        ),
        types.FunctionDeclaration(
            name="move_file",
            description="Move an existing Google Drive file into a target folder.",
            parameters=types.Schema(
                type=types.Type.OBJECT,
                properties={
                    "file_id": types.Schema(type=types.Type.STRING, description="File ID to move."),
                    "folder_id": types.Schema(type=types.Type.STRING, description="Destination folder ID."),
                },
                required=["file_id", "folder_id"],
            ),
        ),
        types.FunctionDeclaration(
            name="rename_file",
            description="Rename an existing file or folder in Google Drive.",
            parameters=types.Schema(
                type=types.Type.OBJECT,
                properties={
                    "file_id": types.Schema(type=types.Type.STRING, description="File ID to rename."),
                    "new_name": types.Schema(type=types.Type.STRING, description="New name for the file."),
                },
                required=["file_id", "new_name"],
            ),
        ),
        types.FunctionDeclaration(
            name="delete_file",
            description="Delete a file from Google Drive. Always requires explicit user confirmation before executing.",
            parameters=types.Schema(
                type=types.Type.OBJECT,
                properties={
                    "file_id": types.Schema(type=types.Type.STRING, description="File ID to delete."),
                },
                required=["file_id"],
            ),
        ),
    ]


class DriveToolExecutor:
    """Executes Gemini-selected Drive tools and records structured UI artifacts."""

    def __init__(
        self,
        drive: DriveService,
        db: Database,
        settings: Settings,
        gemini_client: genai.Client,
        session_id: str,
        chat_id: str,
    ) -> None:
        self.drive = drive
        self.db = db
        self.settings = settings
        self.gemini = gemini_client
        self.session_id = session_id
        self.chat_id = chat_id

        self.collected_files: list[dict[str, Any]] = []
        self.collected_summaries: list[dict[str, Any]] = []
        self.collected_comparisons: list[dict[str, Any]] = []
        self.pending_confirmation: dict[str, Any] | None = None

    def _add_files(self, files: list[dict[str, Any]]) -> None:
        seen = {f["id"] for f in self.collected_files}
        for f in files:
            if f.get("id") and f["id"] not in seen:
                seen.add(f["id"])
                self.collected_files.append(f)

    def _summarize_with_gemini(self, meta: dict[str, Any], content: str) -> dict[str, Any]:
        prompt = f"""Analyze the following Google Drive document and return ONLY valid JSON matching this exact schema:
{{
  "title": "{meta['name']}",
  "overview": "2-3 sentence concise overview based strictly on the document text",
  "main_points": ["point 1", "point 2"],
  "important_information": ["key detail/date/figure 1"],
  "key_findings": ["finding 1"],
  "action_items": ["action item 1 (or empty list if none mentioned)"],
  "conclusion": "1-2 sentence conclusion"
}}

Document Title: {meta['name']}
Document Text:
\"\"\"
{content[:45000]}
\"\"\"
"""
        resp = self.gemini.models.generate_content(
            model=self.settings.gemini_model,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.2,
            ),
        )
        parsed = json.loads(resp.text or "{}")
        summary_data = {
            "title": parsed.get("title") or meta["name"],
            "overview": parsed.get("overview", ""),
            "main_points": parsed.get("main_points", []),
            "important_information": parsed.get("important_information", []),
            "key_findings": parsed.get("key_findings", []),
            "action_items": parsed.get("action_items", []),
            "conclusion": parsed.get("conclusion", ""),
            "file_id": meta["id"],
            "web_view_link": meta["webViewLink"],
        }
        self.db.save_summary(
            summary_id=str(uuid.uuid4()),
            session_id=self.session_id,
            file_id=meta["id"],
            title=summary_data["title"],
            web_view_link=meta["webViewLink"],
            summary_data=summary_data,
        )
        self.db.add_activity(
            event_id=str(uuid.uuid4()),
            session_id=self.session_id,
            badge="Ready to review",
            title=f"Summary: {summary_data['title']}",
            detail="Structured summary generated from Drive content.",
        )
        return summary_data

    def _compare_with_gemini(
        self, doc1: dict[str, Any], doc2: dict[str, Any]
    ) -> dict[str, Any]:
        prompt = f"""Compare these two Google Drive documents strictly using their actual content. Return ONLY valid JSON:
{{
  "similarities": ["similarity 1", "similarity 2"],
  "differences": ["difference 1", "difference 2"],
  "key_takeaway": "2 sentence synthesis comparing both documents"
}}

Document 1: {doc1['metadata']['name']}
\"\"\"
{doc1['content'][:22000]}
\"\"\"

Document 2: {doc2['metadata']['name']}
\"\"\"
{doc2['content'][:22000]}
\"\"\"
"""
        resp = self.gemini.models.generate_content(
            model=self.settings.gemini_model,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.2,
            ),
        )
        parsed = json.loads(resp.text or "{}")
        comparison = {
            "file_1": doc1["metadata"],
            "file_2": doc2["metadata"],
            "similarities": parsed.get("similarities", []),
            "differences": parsed.get("differences", []),
            "key_takeaway": parsed.get("key_takeaway", ""),
        }
        self.db.add_activity(
            event_id=str(uuid.uuid4()),
            session_id=self.session_id,
            badge="Analyzing",
            title=f"Compared: {doc1['metadata']['name']} vs {doc2['metadata']['name']}",
            detail="Cross-referenced both documents via Gemini.",
        )
        return comparison

    def execute(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        if name == "list_files":
            files = self.drive.list_files(
                folder_id=args.get("folder_id"),
                page_size=int(args.get("page_size") or 25),
            )
            self._add_files(files)
            return {"count": len(files), "files": files}

        if name == "search_files":
            files = self.drive.search_files(
                query=str(args.get("query", "")),
                file_type=args.get("file_type"),
            )
            self._add_files(files)
            return {"count": len(files), "files": files}

        if name == "get_file_metadata":
            meta = self.drive.get_file_metadata(str(args["file_id"]))
            self._add_files([meta])
            return meta

        if name == "read_file":
            res = self.drive.read_file_content(str(args["file_id"]))
            self._add_files([res["metadata"]])
            return {"metadata": res["metadata"], "content": res["content"][:20000]}

        if name == "summarize_file":
            res = self.drive.read_file_content(str(args["file_id"]))
            self._add_files([res["metadata"]])
            summary = self._summarize_with_gemini(res["metadata"], res["content"])
            self.collected_summaries.append(summary)
            return summary

        if name == "search_file_content":
            matches = self.drive.search_file_content(str(args["query"]))
            self._add_files(matches)
            return {"count": len(matches), "matches": matches}

        if name == "compare_files":
            doc1 = self.drive.read_file_content(str(args["file_id_1"]))
            doc2 = self.drive.read_file_content(str(args["file_id_2"]))
            self._add_files([doc1["metadata"], doc2["metadata"]])
            comp = self._compare_with_gemini(doc1, doc2)
            self.collected_comparisons.append(comp)
            return comp

        if name == "get_recent_files":
            files = self.drive.get_recent_files(limit=int(args.get("limit") or 10))
            self._add_files(files)
            return {"count": len(files), "files": files}

        if name == "list_folders":
            folders = self.drive.list_folders(parent_folder_id=args.get("parent_folder_id"))
            self._add_files(folders)
            return {"count": len(folders), "folders": folders}

        if name == "create_folder":
            folder = self.drive.create_folder(
                folder_name=str(args["folder_name"]),
                parent_folder_id=str(args.get("parent_folder_id") or "root"),
            )
            self._add_files([folder])
            self.db.add_activity(
                event_id=str(uuid.uuid4()),
                session_id=self.session_id,
                badge="Mapping",
                title=f"Created folder: {folder['name']}",
                detail="New Google Drive folder verified.",
            )
            return folder

        if name == "upload_file":
            staged_id = str(args["staged_upload_id"])
            folder_id = str(args.get("folder_id") or "root")
            staged = self.db.get_staged_upload(staged_id, self.session_id)
            if not staged:
                raise ValueError(f"Staged attachment '{staged_id}' not found.")
            existing = self.drive.find_existing_file_by_name(
                staged["original_filename"], folder_id=folder_id
            )
            if existing:
                conf = self.db.create_confirmation(
                    confirmation_id=str(uuid.uuid4()),
                    session_id=self.session_id,
                    chat_id=self.chat_id,
                    action_type="overwrite_upload",
                    payload={
                        "staged_upload_id": staged_id,
                        "folder_id": folder_id,
                        "existing_file_id": existing["id"],
                        "filename": staged["original_filename"],
                    },
                    description=(
                        f"A file named '{staged['original_filename']}' already exists in the target folder. "
                        "Confirm to overwrite it."
                    ),
                )
                self.pending_confirmation = conf
                return {"requires_confirmation": True, "confirmation": conf}

            uploaded = self.drive.upload_file(
                local_path=Path(staged["local_path"]),
                original_filename=staged["original_filename"],
                mime_type=staged["mime_type"],
                folder_id=folder_id,
            )
            self.db.mark_staged_uploaded(staged_id, uploaded["id"])
            self._add_files([uploaded])
            self.db.add_activity(
                event_id=str(uuid.uuid4()),
                session_id=self.session_id,
                badge="Mapping",
                title=f"Uploaded: {uploaded['name']}",
                detail="Verified upload to Google Drive.",
            )
            return uploaded

        if name == "move_file":
            moved = self.drive.move_file(
                file_id=str(args["file_id"]),
                target_folder_id=str(args["folder_id"]),
            )
            self._add_files([moved])
            return moved

        if name == "rename_file":
            renamed = self.drive.rename_file(
                file_id=str(args["file_id"]),
                new_name=str(args["new_name"]),
            )
            self._add_files([renamed])
            return renamed

        if name == "delete_file":
            file_id = str(args["file_id"])
            meta = self.drive.get_file_metadata(file_id)
            conf = self.db.create_confirmation(
                confirmation_id=str(uuid.uuid4()),
                session_id=self.session_id,
                chat_id=self.chat_id,
                action_type="delete_file",
                payload={"file_id": meta["id"], "filename": meta["name"]},
                description=f"Permanently delete '{meta['name']}' from your Google Drive?",
            )
            self.pending_confirmation = conf
            return {"requires_confirmation": True, "confirmation": conf}

        raise ValueError(f"Unknown tool: {name}")
