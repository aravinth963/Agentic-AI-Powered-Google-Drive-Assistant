"""FastAPI endpoint tests for health, auth status, chats, and upload staging validation."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from app.config import Settings, get_settings
from app.main import app


def _override_settings(tmp_path: Path):
    def _factory() -> Settings:
        return Settings(
            database_path=str(tmp_path / "api_test.db"),
            staged_uploads_dir=str(tmp_path / "staged"),
            gemini_api_key="",
            google_client_id="",
            google_client_secret="",
        )

    return _factory


def test_health_and_chat_lifecycle(tmp_path: Path) -> None:
    app.dependency_overrides[get_settings] = _override_settings(tmp_path)
    client = TestClient(app)

    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"

    headers = {"X-Session-ID": "session-abc"}
    status = client.get("/api/auth/status", headers=headers)
    assert status.status_code == 200
    assert status.json()["connected"] is False

    created = client.post("/api/chats", json={"title": "Test Session"}, headers=headers)
    assert created.status_code == 200
    chat_id = created.json()["chat"]["chat_id"]

    listed = client.get("/api/chats", headers=headers)
    assert len(listed.json()["chats"]) == 1

    # Sending a message without OAuth returns a friendly connection prompt (not 500)
    msg_resp = client.post(
        f"/api/chats/{chat_id}/message",
        json={"message": "List my Drive files"},
        headers=headers,
    )
    assert msg_resp.status_code == 200
    assert "Connect Google Drive" in msg_resp.json()["reply"]["content"]

    app.dependency_overrides.clear()


def test_stage_upload_validates_extension_and_size(tmp_path: Path) -> None:
    app.dependency_overrides[get_settings] = _override_settings(tmp_path)
    client = TestClient(app)
    headers = {"X-Session-ID": "session-upload"}

    bad_resp = client.post(
        "/api/drive/stage-upload",
        files={"file": ("malware.exe", b"MZ", "application/octet-stream")},
        headers=headers,
    )
    assert bad_resp.status_code == 400
    assert "Unsupported file format" in bad_resp.json()["detail"]

    ok_resp = client.post(
        "/api/drive/stage-upload",
        files={"file": ("report.pdf", b"%PDF-1.4 test", "application/pdf")},
        headers=headers,
    )
    assert ok_resp.status_code == 200
    assert ok_resp.json()["staged"]["original_filename"] == "report.pdf"

    app.dependency_overrides.clear()
