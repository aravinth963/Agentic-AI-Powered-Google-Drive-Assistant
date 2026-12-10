"""Google OAuth 2.0 authentication, encrypted token storage, and refresh handling."""

from __future__ import annotations

import json
import os
import secrets
from typing import Any

# Google OAuth frequently reorders or expands scopes on callback; prevent oauthlib from aborting token exchange.
os.environ.setdefault("OAUTHLIB_RELAX_TOKEN_SCOPE", "1")

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build

from app.config import Settings
from app.database import Database


class OAuthConfigurationError(RuntimeError):
    """Raised when Google OAuth client credentials are not configured."""


class OAuthNotConnectedError(RuntimeError):
    """Raised when a session attempts Drive actions without an active OAuth link."""


class GoogleAuthManager:
    """Manages Google OAuth 2.0 login, callback, encrypted storage, and token refresh."""

    def __init__(self, settings: Settings, db: Database) -> None:
        self.settings = settings
        self.db = db
        self.fernet = settings.get_fernet()

    def is_configured(self) -> bool:
        return bool(
            self.settings.google_client_id
            and self.settings.google_client_secret
            and not self.settings.google_client_id.startswith("your_")
        )

    def _client_config(self) -> dict[str, Any]:
        if not self.is_configured():
            raise OAuthConfigurationError(
                "Google OAuth credentials are not configured. Set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET in backend/.env."
            )
        return {
            "web": {
                "client_id": self.settings.google_client_id,
                "client_secret": self.settings.google_client_secret,
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
                "redirect_uris": [self.settings.google_redirect_uri],
            }
        }

    def create_authorization_url(self, session_id: str) -> str:
        flow = Flow.from_client_config(
            self._client_config(),
            scopes=self.settings.drive_scopes,
            redirect_uri=self.settings.google_redirect_uri,
        )
        state = secrets.token_urlsafe(32)
        auth_url, _ = flow.authorization_url(
            access_type="offline",
            prompt="consent",
            state=state,
        )
        self.db.save_oauth_state(
            state=state,
            session_id=session_id,
            code_verifier=flow.code_verifier or "",
        )
        return str(auth_url)

    def handle_callback(self, code: str, state: str) -> tuple[str, dict[str, str]]:
        state_entry = self.db.pop_oauth_state(state)
        if not state_entry:
            raise ValueError("Invalid or expired OAuth state parameter.")
        session_id, code_verifier = state_entry

        flow = Flow.from_client_config(
            self._client_config(),
            scopes=self.settings.drive_scopes,
            redirect_uri=self.settings.google_redirect_uri,
            state=state,
        )
        if code_verifier:
            flow.code_verifier = code_verifier
        flow.fetch_token(code=code, code_verifier=code_verifier or None)
        creds = flow.credentials

        oauth2_service = build("oauth2", "v2", credentials=creds, cache_discovery=False)
        user_info = oauth2_service.userinfo().get().execute()

        email = str(user_info.get("email", ""))
        name = str(user_info.get("name", email))
        picture = str(user_info.get("picture", ""))

        encrypted = self.fernet.encrypt(creds.to_json().encode("utf-8")).decode("utf-8")
        self.db.save_oauth_token(
            session_id=session_id,
            google_email=email,
            google_name=name,
            google_picture=picture,
            encrypted_credentials=encrypted,
        )
        return session_id, {"email": email, "name": name, "picture": picture}

    def get_credentials(self, session_id: str) -> Credentials:
        row = self.db.get_oauth_token(session_id)
        if not row:
            raise OAuthNotConnectedError(
                "Google Drive is not connected for this session. Please sign in with Google."
            )
        decrypted_json = self.fernet.decrypt(
            row["encrypted_credentials"].encode("utf-8")
        ).decode("utf-8")
        info = json.loads(decrypted_json)
        creds = Credentials.from_authorized_user_info(info, scopes=self.settings.drive_scopes)

        if creds.expired and creds.refresh_token:
            creds.refresh(Request())
            updated = self.fernet.encrypt(creds.to_json().encode("utf-8")).decode("utf-8")
            self.db.save_oauth_token(
                session_id=session_id,
                google_email=row["google_email"],
                google_name=row.get("google_name") or "",
                google_picture=row.get("google_picture") or "",
                encrypted_credentials=updated,
            )
        return creds

    def get_status(self, session_id: str) -> dict[str, Any]:
        row = self.db.get_oauth_token(session_id)
        return {
            "oauth_configured": self.is_configured(),
            "connected": bool(row),
            "email": row["google_email"] if row else None,
            "name": row.get("google_name") if row else None,
            "picture": row.get("google_picture") if row else None,
            "readonly": self.settings.google_drive_readonly,
        }

    def disconnect(self, session_id: str) -> None:
        self.db.delete_oauth_token(session_id)
