"""Real Google Drive API v3 wrapper with strict ID validation and upload/manage support."""

from __future__ import annotations

import io
import re
from pathlib import Path
from typing import Any

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload, MediaIoBaseDownload

from app.drive.file_parser import extract_text_from_bytes

DRIVE_ID_PATTERN = re.compile(r"^[a-zA-Z0-9_-]{3,128}$")

FILE_TYPE_MIME_MAP: dict[str, str] = {
    "pdf": "application/pdf",
    "doc": "application/vnd.google-apps.document",
    "gdoc": "application/vnd.google-apps.document",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "sheet": "application/vnd.google-apps.spreadsheet",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "slides": "application/vnd.google-apps.presentation",
    "pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    "txt": "text/plain",
    "csv": "text/csv",
    "folder": "application/vnd.google-apps.folder",
    "png": "image/png",
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
}

GOOGLE_EXPORT_MIME: dict[str, str] = {
    "application/vnd.google-apps.document": "text/plain",
    "application/vnd.google-apps.spreadsheet": "text/csv",
    "application/vnd.google-apps.presentation": "text/plain",
}

DRIVE_FILE_FIELDS = (
    "id, name, mimeType, modifiedTime, size, webViewLink, parents, owners(displayName,emailAddress)"
)


def validate_drive_id(file_id: str) -> str:
    """Ensure a Google Drive ID is syntactically safe before querying the API."""
    cleaned = (file_id or "").strip()
    if cleaned == "root":
        return "root"
    if not DRIVE_ID_PATTERN.match(cleaned):
        raise ValueError(f"Invalid Google Drive ID format: '{file_id}'")
    return cleaned


def _escape_drive_query(value: str) -> str:
    return value.replace("\\", "\\\\").replace("'", "\\'")


def _normalize_file(item: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": item.get("id", ""),
        "name": item.get("name", ""),
        "mimeType": item.get("mimeType", ""),
        "modifiedTime": item.get("modifiedTime", ""),
        "size": int(item["size"]) if item.get("size") else None,
        "webViewLink": item.get(
            "webViewLink",
            f"https://drive.google.com/file/d/{item.get('id', '')}/view",
        ),
        "parents": item.get("parents", []),
        "owners": [
            o.get("emailAddress") or o.get("displayName", "")
            for o in item.get("owners", [])
        ],
    }


class DriveService:
    """Stateless per-request wrapper around Google Drive API v3."""

    def __init__(self, credentials: Credentials) -> None:
        self._service = build("drive", "v3", credentials=credentials, cache_discovery=False)

    def list_files(
        self, folder_id: str | None = None, page_size: int = 25
    ) -> list[dict[str, Any]]:
        clauses = ["trashed = false"]
        if folder_id:
            valid_folder = validate_drive_id(folder_id)
            clauses.append(f"'{valid_folder}' in parents")
        res = (
            self._service.files()
            .list(
                q=" and ".join(clauses),
                pageSize=min(max(page_size, 1), 100),
                fields=f"files({DRIVE_FILE_FIELDS})",
                orderBy="folder, modifiedTime desc",
            )
            .execute()
        )
        return [_normalize_file(f) for f in res.get("files", [])]

    def search_files(
        self, query: str, file_type: str | None = None, page_size: int = 25
    ) -> list[dict[str, Any]]:
        clauses = ["trashed = false"]
        if query and query.strip():
            escaped = _escape_drive_query(query.strip())
            clauses.append(f"name contains '{escaped}'")
        if file_type and file_type.strip():
            ft_key = file_type.strip().lower().lstrip(".")
            mime = FILE_TYPE_MIME_MAP.get(ft_key)
            if mime:
                clauses.append(f"mimeType = '{mime}'")
            elif "/" in ft_key:
                clauses.append(f"mimeType = '{_escape_drive_query(ft_key)}'")

        res = (
            self._service.files()
            .list(
                q=" and ".join(clauses),
                pageSize=min(max(page_size, 1), 100),
                fields=f"files({DRIVE_FILE_FIELDS})",
                orderBy="modifiedTime desc",
            )
            .execute()
        )
        return [_normalize_file(f) for f in res.get("files", [])]

    def get_file_metadata(self, file_id: str) -> dict[str, Any]:
        valid_id = validate_drive_id(file_id)
        item = (
            self._service.files()
            .get(fileId=valid_id, fields=DRIVE_FILE_FIELDS)
            .execute()
        )
        return _normalize_file(item)

    def read_file_content(self, file_id: str) -> dict[str, Any]:
        meta = self.get_file_metadata(file_id)
        mime_type = meta["mimeType"]
        buf = io.BytesIO()

        if mime_type in GOOGLE_EXPORT_MIME:
            export_mime = GOOGLE_EXPORT_MIME[mime_type]
            request = self._service.files().export_media(
                fileId=meta["id"], mimeType=export_mime
            )
            effective_mime = export_mime
        elif mime_type == "application/vnd.google-apps.folder":
            raise ValueError(f"'{meta['name']}' is a folder, not a readable document.")
        else:
            request = self._service.files().get_media(fileId=meta["id"])
            effective_mime = mime_type

        downloader = MediaIoBaseDownload(buf, request)
        done = False
        while not done:
            _, done = downloader.next_chunk()

        raw_bytes = buf.getvalue()
        text = extract_text_from_bytes(
            raw_bytes, mime_type=effective_mime, filename=meta["name"]
        )
        return {"metadata": meta, "content": text}

    def search_file_content(self, query: str, limit: int = 10) -> list[dict[str, Any]]:
        if not query or not query.strip():
            raise ValueError("Search query cannot be empty.")
        escaped = _escape_drive_query(query.strip())
        res = (
            self._service.files()
            .list(
                q=f"trashed = false and fullText contains '{escaped}' and mimeType != 'application/vnd.google-apps.folder'",
                pageSize=min(max(limit, 1), 25),
                fields=f"files({DRIVE_FILE_FIELDS})",
                orderBy="modifiedTime desc",
            )
            .execute()
        )
        matches: list[dict[str, Any]] = []
        lower_q = query.strip().lower()
        for item in res.get("files", []):
            meta = _normalize_file(item)
            snippet = ""
            try:
                content = self.read_file_content(meta["id"])["content"]
                idx = content.lower().find(lower_q)
                if idx != -1:
                    start = max(0, idx - 120)
                    end = min(len(content), idx + 220)
                    snippet = content[start:end].replace("\n", " ").strip()
                else:
                    snippet = content[:240].replace("\n", " ").strip()
            except Exception:
                snippet = "Preview unavailable for this file format."
            matches.append({**meta, "snippet": snippet})
        return matches

    def get_recent_files(self, limit: int = 10) -> list[dict[str, Any]]:
        res = (
            self._service.files()
            .list(
                q="trashed = false",
                pageSize=min(max(limit, 1), 50),
                fields=f"files({DRIVE_FILE_FIELDS})",
                orderBy="modifiedTime desc",
            )
            .execute()
        )
        return [_normalize_file(f) for f in res.get("files", [])]

    def list_folders(self, parent_folder_id: str | None = None) -> list[dict[str, Any]]:
        clauses = [
            "trashed = false",
            "mimeType = 'application/vnd.google-apps.folder'",
        ]
        if parent_folder_id:
            valid_parent = validate_drive_id(parent_folder_id)
            clauses.append(f"'{valid_parent}' in parents")
        res = (
            self._service.files()
            .list(
                q=" and ".join(clauses),
                pageSize=50,
                fields=f"files({DRIVE_FILE_FIELDS})",
                orderBy="name",
            )
            .execute()
        )
        return [_normalize_file(f) for f in res.get("files", [])]

    def create_folder(
        self, folder_name: str, parent_folder_id: str = "root"
    ) -> dict[str, Any]:
        clean_name = (folder_name or "").strip()
        if not clean_name:
            raise ValueError("Folder name cannot be empty.")
        valid_parent = validate_drive_id(parent_folder_id or "root")
        body: dict[str, Any] = {
            "name": clean_name,
            "mimeType": "application/vnd.google-apps.folder",
        }
        if valid_parent != "root":
            body["parents"] = [valid_parent]
        created = (
            self._service.files()
            .create(body=body, fields=DRIVE_FILE_FIELDS)
            .execute()
        )
        return _normalize_file(created)

    def find_existing_file_by_name(
        self, filename: str, folder_id: str = "root"
    ) -> dict[str, Any] | None:
        valid_folder = validate_drive_id(folder_id or "root")
        escaped_name = _escape_drive_query(filename.strip())
        res = (
            self._service.files()
            .list(
                q=f"trashed = false and name = '{escaped_name}' and '{valid_folder}' in parents",
                pageSize=1,
                fields=f"files({DRIVE_FILE_FIELDS})",
            )
            .execute()
        )
        files = res.get("files", [])
        return _normalize_file(files[0]) if files else None

    def upload_file(
        self,
        local_path: Path,
        original_filename: str,
        mime_type: str,
        folder_id: str = "root",
        overwrite_file_id: str | None = None,
    ) -> dict[str, Any]:
        valid_folder = validate_drive_id(folder_id or "root")
        file_size = local_path.stat().st_size
        resumable = file_size > 5 * 1024 * 1024
        media = MediaFileUpload(
            str(local_path), mimetype=mime_type, resumable=resumable
        )

        if overwrite_file_id:
            valid_target = validate_drive_id(overwrite_file_id)
            updated = (
                self._service.files()
                .update(
                    fileId=valid_target,
                    body={"name": original_filename},
                    media_body=media,
                    fields=DRIVE_FILE_FIELDS,
                )
                .execute()
            )
            return self.get_file_metadata(updated["id"])

        metadata: dict[str, Any] = {"name": original_filename}
        if valid_folder != "root":
            metadata["parents"] = [valid_folder]
        created = (
            self._service.files()
            .create(body=metadata, media_body=media, fields=DRIVE_FILE_FIELDS)
            .execute()
        )
        # Verify upload explicitly via Drive API
        return self.get_file_metadata(created["id"])

    def move_file(self, file_id: str, target_folder_id: str) -> dict[str, Any]:
        valid_id = validate_drive_id(file_id)
        valid_target = validate_drive_id(target_folder_id)
        current = (
            self._service.files()
            .get(fileId=valid_id, fields="parents")
            .execute()
        )
        previous_parents = ",".join(current.get("parents", []))
        updated = (
            self._service.files()
            .update(
                fileId=valid_id,
                addParents=valid_target,
                removeParents=previous_parents,
                fields=DRIVE_FILE_FIELDS,
            )
            .execute()
        )
        return _normalize_file(updated)

    def rename_file(self, file_id: str, new_name: str) -> dict[str, Any]:
        valid_id = validate_drive_id(file_id)
        clean_name = (new_name or "").strip()
        if not clean_name:
            raise ValueError("New filename cannot be empty.")
        updated = (
            self._service.files()
            .update(
                fileId=valid_id,
                body={"name": clean_name},
                fields=DRIVE_FILE_FIELDS,
            )
            .execute()
        )
        return _normalize_file(updated)

    def delete_file(self, file_id: str) -> dict[str, Any]:
        valid_id = validate_drive_id(file_id)
        meta = self.get_file_metadata(valid_id)
        self._service.files().delete(fileId=valid_id).execute()
        return {"deleted": True, "id": valid_id, "name": meta["name"]}
