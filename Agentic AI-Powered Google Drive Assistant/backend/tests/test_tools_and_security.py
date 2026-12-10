"""Unit tests for Drive ID validation, Fernet token encryption, and confirmation gating."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import pytest

from app.agent.tools import DriveToolExecutor
from app.config import Settings
from app.database import Database
from app.drive.service import validate_drive_id


def test_validate_drive_id_accepts_valid_and_rejects_malicious() -> None:
    assert validate_drive_id("root") == "root"
    assert validate_drive_id("1AbCdEf_12345-xyz") == "1AbCdEf_12345-xyz"

    with pytest.raises(ValueError, match="Invalid Google Drive ID"):
        validate_drive_id("abc' or '1'='1")

    with pytest.raises(ValueError, match="Invalid Google Drive ID"):
        validate_drive_id("../etc/passwd")


def test_delete_file_always_requires_confirmation(tmp_path: Path) -> None:
    db = Database(tmp_path / "test.db")
    db.ensure_session("sess-1")
    db.create_chat("chat-1", "sess-1", "Test Chat")

    mock_drive = MagicMock()
    mock_drive.get_file_metadata.return_value = {
        "id": "file_12345",
        "name": "old_report.pdf",
        "mimeType": "application/pdf",
        "webViewLink": "https://drive.google.com/file/d/file_12345/view",
    }

    executor = DriveToolExecutor(
        drive=mock_drive,
        db=db,
        settings=Settings(database_path=str(tmp_path / "test.db")),
        gemini_client=MagicMock(),
        session_id="sess-1",
        chat_id="chat-1",
    )

    res = executor.execute("delete_file", {"file_id": "file_12345"})
    assert res["requires_confirmation"] is True
    assert executor.pending_confirmation is not None
    assert executor.pending_confirmation["action_type"] == "delete_file"
    mock_drive.delete_file.assert_not_called()


def test_oauth_state_preserves_pkce_code_verifier(tmp_path: Path) -> None:
    from urllib.parse import parse_qs, urlparse
    from app.auth.google_oauth import GoogleAuthManager

    db = Database(tmp_path / "oauth_pkce.db")
    settings = Settings(
        database_path=str(tmp_path / "oauth_pkce.db"),
        google_client_id="client-123.apps.googleusercontent.com",
        google_client_secret="secret-xyz",
    )
    mgr = GoogleAuthManager(settings=settings, db=db)
    auth_url = mgr.create_authorization_url("sess-pkce")
    qs = parse_qs(urlparse(auth_url).query)
    state = qs["state"][0]
    assert "code_challenge" in qs

    popped = db.pop_oauth_state(state)
    assert popped is not None
    session_id, code_verifier = popped
    assert session_id == "sess-pkce"
    assert len(code_verifier) >= 43
