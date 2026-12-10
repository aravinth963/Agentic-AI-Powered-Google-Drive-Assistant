"""Google Drive REST endpoints (listing, folders, recent files, and attachment staging)."""

from __future__ import annotations

import mimetypes
import uuid
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile

from app.auth.google_oauth import GoogleAuthManager, OAuthNotConnectedError
from app.config import Settings, get_settings
from app.database import Database
from app.drive.service import DriveService
from app.routes.auth_routes import get_auth_manager, get_db, get_session_id

router = APIRouter(prefix="/api/drive", tags=["drive"])

ALLOWED_EXTENSIONS = {
    ".pdf",
    ".docx",
    ".doc",
    ".txt",
    ".xlsx",
    ".xls",
    ".csv",
    ".pptx",
    ".ppt",
    ".png",
    ".jpg",
    ".jpeg",
}


def _get_drive_service(
    session_id: str, auth_manager: GoogleAuthManager
) -> DriveService:
    try:
        creds = auth_manager.get_credentials(session_id)
        return DriveService(credentials=creds)
    except OAuthNotConnectedError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc


@router.get("/files")
def list_drive_files(
    folder_id: str | None = None,
    query: str | None = None,
    file_type: str | None = None,
    session_id: str = Depends(get_session_id),
    auth_manager: GoogleAuthManager = Depends(get_auth_manager),
) -> dict[str, Any]:
    drive = _get_drive_service(session_id, auth_manager)
    try:
        if query is not None or file_type is not None:
            files = drive.search_files(query=query or "", file_type=file_type)
        else:
            files = drive.list_files(folder_id=folder_id)
        return {"files": files}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Google Drive API error: {exc}") from exc


@router.get("/recent")
def recent_drive_files(
    limit: int = 10,
    session_id: str = Depends(get_session_id),
    auth_manager: GoogleAuthManager = Depends(get_auth_manager),
) -> dict[str, Any]:
    drive = _get_drive_service(session_id, auth_manager)
    try:
        return {"files": drive.get_recent_files(limit=limit)}
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Google Drive API error: {exc}") from exc


@router.get("/folders")
def list_drive_folders(
    parent_folder_id: str | None = None,
    session_id: str = Depends(get_session_id),
    auth_manager: GoogleAuthManager = Depends(get_auth_manager),
) -> dict[str, Any]:
    drive = _get_drive_service(session_id, auth_manager)
    try:
        return {"folders": drive.list_folders(parent_folder_id=parent_folder_id)}
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Google Drive API error: {exc}") from exc


@router.post("/stage-upload")
async def stage_attachment(
    file: UploadFile = File(...),
    session_id: str = Depends(get_session_id),
    settings: Settings = Depends(get_settings),
    db: Database = Depends(get_db),
) -> dict[str, Any]:
    """Validate and stage an attached local file so the AI agent can upload it to Drive."""
    filename = Path(file.filename or "attachment").name
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file format '{ext}'. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}",
        )

    raw_bytes = await file.read()
    max_bytes = settings.max_upload_mb * 1024 * 1024
    if len(raw_bytes) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    if len(raw_bytes) > max_bytes:
        raise HTTPException(
            status_code=400,
            detail=f"File exceeds maximum allowed size of {settings.max_upload_mb} MB.",
        )

    upload_id = str(uuid.uuid4())
    staged_dir = settings.resolved_staged_dir / session_id
    staged_dir.mkdir(parents=True, exist_ok=True)
    dest_path = staged_dir / f"{upload_id}_{filename}"
    dest_path.write_bytes(raw_bytes)

    mime_type = file.content_type or mimetypes.guess_type(filename)[0] or "application/octet-stream"
    record = db.save_staged_upload(
        upload_id=upload_id,
        session_id=session_id,
        original_filename=filename,
        mime_type=mime_type,
        size_bytes=len(raw_bytes),
        local_path=str(dest_path),
    )
    return {"staged": record}


@router.post("/upload-direct")
async def upload_direct_to_drive(
    file: UploadFile = File(...),
    folder_id: str = Form("root"),
    session_id: str = Depends(get_session_id),
    settings: Settings = Depends(get_settings),
    auth_manager: GoogleAuthManager = Depends(get_auth_manager),
    db: Database = Depends(get_db),
) -> dict[str, Any]:
    """Direct file upload endpoint when user selects a destination folder in UI."""
    staged_resp = await stage_attachment(file=file, session_id=session_id, settings=settings, db=db)
    staged = staged_resp["staged"]
    drive = _get_drive_service(session_id, auth_manager)

    existing = drive.find_existing_file_by_name(staged["original_filename"], folder_id=folder_id)
    if existing:
        return {
            "requires_confirmation": True,
            "existing_file": existing,
            "staged": staged,
            "folder_id": folder_id,
        }

    uploaded = drive.upload_file(
        local_path=Path(staged["local_path"]),
        original_filename=staged["original_filename"],
        mime_type=staged["mime_type"],
        folder_id=folder_id,
    )
    db.mark_staged_uploaded(staged["upload_id"], uploaded["id"])
    return {"requires_confirmation": False, "file": uploaded}
