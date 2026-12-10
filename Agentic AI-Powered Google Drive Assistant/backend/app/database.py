"""SQLite persistence for sessions, encrypted OAuth tokens, chats, summaries, and uploads."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class Database:
    """Thread-safe lightweight SQLite wrapper."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS user_sessions (
                    session_id TEXT PRIMARY KEY,
                    created_at TEXT NOT NULL,
                    last_seen_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS oauth_states (
                    state TEXT PRIMARY KEY,
                    session_id TEXT NOT NULL,
                    code_verifier TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS oauth_tokens (
                    session_id TEXT PRIMARY KEY,
                    google_email TEXT NOT NULL,
                    google_name TEXT,
                    google_picture TEXT,
                    encrypted_credentials TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY (session_id) REFERENCES user_sessions(session_id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS chats (
                    chat_id TEXT PRIMARY KEY,
                    session_id TEXT NOT NULL,
                    title TEXT NOT NULL,
                    focus_mode TEXT DEFAULT 'Summarize reports',
                    category_tag TEXT DEFAULT 'Docs',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY (session_id) REFERENCES user_sessions(session_id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS chat_messages (
                    message_id TEXT PRIMARY KEY,
                    chat_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    metadata_json TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (chat_id) REFERENCES chats(chat_id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS staged_uploads (
                    upload_id TEXT PRIMARY KEY,
                    session_id TEXT NOT NULL,
                    original_filename TEXT NOT NULL,
                    mime_type TEXT NOT NULL,
                    size_bytes INTEGER NOT NULL,
                    local_path TEXT NOT NULL,
                    uploaded_to_drive INTEGER NOT NULL DEFAULT 0,
                    drive_file_id TEXT,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (session_id) REFERENCES user_sessions(session_id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS pending_confirmations (
                    confirmation_id TEXT PRIMARY KEY,
                    session_id TEXT NOT NULL,
                    chat_id TEXT NOT NULL,
                    action_type TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    description TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'pending',
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS saved_summaries (
                    summary_id TEXT PRIMARY KEY,
                    session_id TEXT NOT NULL,
                    file_id TEXT NOT NULL,
                    title TEXT NOT NULL,
                    web_view_link TEXT,
                    summary_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS activity_events (
                    event_id TEXT PRIMARY KEY,
                    session_id TEXT NOT NULL,
                    badge TEXT NOT NULL,
                    title TEXT NOT NULL,
                    detail TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                """
            )
            cols = {
                row["name"]
                for row in conn.execute("PRAGMA table_info(oauth_states)").fetchall()
            }
            if "code_verifier" not in cols:
                conn.execute(
                    "ALTER TABLE oauth_states ADD COLUMN code_verifier TEXT NOT NULL DEFAULT ''"
                )

    def ensure_session(self, session_id: str) -> None:
        now = utc_now_iso()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO user_sessions (session_id, created_at, last_seen_at)
                VALUES (?, ?, ?)
                ON CONFLICT(session_id) DO UPDATE SET last_seen_at = excluded.last_seen_at
                """,
                (session_id, now, now),
            )

    def save_oauth_state(
        self, state: str, session_id: str, code_verifier: str = ""
    ) -> None:
        self.ensure_session(session_id)
        with self._connect() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO oauth_states (state, session_id, code_verifier, created_at) VALUES (?, ?, ?, ?)",
                (state, session_id, code_verifier, utc_now_iso()),
            )

    def pop_oauth_state(self, state: str) -> tuple[str, str] | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT session_id, code_verifier FROM oauth_states WHERE state = ?",
                (state,),
            ).fetchone()
            if not row:
                return None
            conn.execute("DELETE FROM oauth_states WHERE state = ?", (state,))
            return str(row["session_id"]), str(row["code_verifier"] or "")

    def save_oauth_token(
        self,
        session_id: str,
        google_email: str,
        google_name: str,
        google_picture: str,
        encrypted_credentials: str,
    ) -> None:
        self.ensure_session(session_id)
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO oauth_tokens (
                    session_id, google_email, google_name, google_picture, encrypted_credentials, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(session_id) DO UPDATE SET
                    google_email = excluded.google_email,
                    google_name = excluded.google_name,
                    google_picture = excluded.google_picture,
                    encrypted_credentials = excluded.encrypted_credentials,
                    updated_at = excluded.updated_at
                """,
                (session_id, google_email, google_name, google_picture, encrypted_credentials, utc_now_iso()),
            )

    def get_oauth_token(self, session_id: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM oauth_tokens WHERE session_id = ?", (session_id,)
            ).fetchone()
            return dict(row) if row else None

    def delete_oauth_token(self, session_id: str) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM oauth_tokens WHERE session_id = ?", (session_id,))

    def create_chat(
        self,
        chat_id: str,
        session_id: str,
        title: str,
        focus_mode: str = "Summarize reports",
        category_tag: str = "Docs",
    ) -> dict[str, Any]:
        self.ensure_session(session_id)
        now = utc_now_iso()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO chats (chat_id, session_id, title, focus_mode, category_tag, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (chat_id, session_id, title, focus_mode, category_tag, now, now),
            )
        return self.get_chat(chat_id, session_id) or {}

    def get_chat(self, chat_id: str, session_id: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM chats WHERE chat_id = ? AND session_id = ?",
                (chat_id, session_id),
            ).fetchone()
            return dict(row) if row else None

    def list_chats(self, session_id: str) -> list[dict[str, Any]]:
        self.ensure_session(session_id)
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM chats WHERE session_id = ? ORDER BY updated_at DESC",
                (session_id,),
            ).fetchall()
            return [dict(r) for r in rows]

    def update_chat_meta(
        self, chat_id: str, session_id: str, title: str | None = None, category_tag: str | None = None
    ) -> None:
        with self._connect() as conn:
            if title is not None:
                conn.execute(
                    "UPDATE chats SET title = ?, updated_at = ? WHERE chat_id = ? AND session_id = ?",
                    (title, utc_now_iso(), chat_id, session_id),
                )
            if category_tag is not None:
                conn.execute(
                    "UPDATE chats SET category_tag = ?, updated_at = ? WHERE chat_id = ? AND session_id = ?",
                    (category_tag, utc_now_iso(), chat_id, session_id),
                )

    def delete_chat(self, chat_id: str, session_id: str) -> None:
        with self._connect() as conn:
            conn.execute(
                "DELETE FROM chats WHERE chat_id = ? AND session_id = ?",
                (chat_id, session_id),
            )

    def add_message(
        self,
        message_id: str,
        chat_id: str,
        role: str,
        content: str,
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        now = utc_now_iso()
        meta_json = json.dumps(metadata or {})
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO chat_messages (message_id, chat_id, role, content, metadata_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (message_id, chat_id, role, content, meta_json, now),
            )
            conn.execute("UPDATE chats SET updated_at = ? WHERE chat_id = ?", (now, chat_id))
        return {
            "message_id": message_id,
            "chat_id": chat_id,
            "role": role,
            "content": content,
            "metadata": metadata or {},
            "created_at": now,
        }

    def list_messages(self, chat_id: str) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM chat_messages WHERE chat_id = ? ORDER BY created_at ASC",
                (chat_id,),
            ).fetchall()
        result = []
        for r in rows:
            d = dict(r)
            d["metadata"] = json.loads(d.pop("metadata_json") or "{}")
            result.append(d)
        return result

    def save_staged_upload(
        self,
        upload_id: str,
        session_id: str,
        original_filename: str,
        mime_type: str,
        size_bytes: int,
        local_path: str,
    ) -> dict[str, Any]:
        self.ensure_session(session_id)
        now = utc_now_iso()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO staged_uploads (
                    upload_id, session_id, original_filename, mime_type, size_bytes, local_path, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (upload_id, session_id, original_filename, mime_type, size_bytes, local_path, now),
            )
        return self.get_staged_upload(upload_id, session_id) or {}

    def get_staged_upload(self, upload_id: str, session_id: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM staged_uploads WHERE upload_id = ? AND session_id = ?",
                (upload_id, session_id),
            ).fetchone()
            return dict(row) if row else None

    def mark_staged_uploaded(self, upload_id: str, drive_file_id: str) -> None:
        with self._connect() as conn:
            conn.execute(
                "UPDATE staged_uploads SET uploaded_to_drive = 1, drive_file_id = ? WHERE upload_id = ?",
                (drive_file_id, upload_id),
            )

    def create_confirmation(
        self,
        confirmation_id: str,
        session_id: str,
        chat_id: str,
        action_type: str,
        payload: dict[str, Any],
        description: str,
    ) -> dict[str, Any]:
        now = utc_now_iso()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO pending_confirmations (
                    confirmation_id, session_id, chat_id, action_type, payload_json, description, status, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, 'pending', ?)
                """,
                (confirmation_id, session_id, chat_id, action_type, json.dumps(payload), description, now),
            )
        return {
            "confirmation_id": confirmation_id,
            "action_type": action_type,
            "payload": payload,
            "description": description,
            "status": "pending",
        }

    def get_confirmation(self, confirmation_id: str, session_id: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM pending_confirmations WHERE confirmation_id = ? AND session_id = ?",
                (confirmation_id, session_id),
            ).fetchone()
        if not row:
            return None
        d = dict(row)
        d["payload"] = json.loads(d.pop("payload_json") or "{}")
        return d

    def resolve_confirmation(self, confirmation_id: str, status: str) -> None:
        with self._connect() as conn:
            conn.execute(
                "UPDATE pending_confirmations SET status = ? WHERE confirmation_id = ?",
                (status, confirmation_id),
            )

    def save_summary(
        self,
        summary_id: str,
        session_id: str,
        file_id: str,
        title: str,
        web_view_link: str,
        summary_data: dict[str, Any],
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO saved_summaries (summary_id, session_id, file_id, title, web_view_link, summary_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (summary_id, session_id, file_id, title, web_view_link, json.dumps(summary_data), utc_now_iso()),
            )

    def list_summaries(self, session_id: str) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM saved_summaries WHERE session_id = ? ORDER BY created_at DESC",
                (session_id,),
            ).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["summary"] = json.loads(d.pop("summary_json") or "{}")
            out.append(d)
        return out

    def add_activity(self, event_id: str, session_id: str, badge: str, title: str, detail: str) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO activity_events (event_id, session_id, badge, title, detail, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (event_id, session_id, badge, title, detail, utc_now_iso()),
            )

    def list_activities(self, session_id: str, limit: int = 12) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM activity_events WHERE session_id = ? ORDER BY created_at DESC LIMIT ?",
                (session_id, limit),
            ).fetchall()
            return [dict(r) for r in rows]
