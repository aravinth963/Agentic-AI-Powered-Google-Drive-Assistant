"""Configuration management loaded from environment variables."""

from __future__ import annotations

from pathlib import Path
from functools import lru_cache
from cryptography.fernet import Fernet
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = PROJECT_ROOT / "backend"


class Settings(BaseSettings):
    """Application settings loaded from backend/.env or environment."""

    model_config = SettingsConfigDict(
        env_file=str(BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash"

    google_client_id: str = ""
    google_client_secret: str = ""
    google_redirect_uri: str = "http://localhost:8000/api/auth/google/callback"
    google_drive_readonly: bool = False

    frontend_url: str = "http://localhost:5173"
    backend_cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    token_encryption_key: str = ""
    database_path: str = str(BACKEND_DIR / "data" / "drive_ai.db")
    staged_uploads_dir: str = str(BACKEND_DIR / "data" / "staged_uploads")
    max_upload_mb: int = 50

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.backend_cors_origins.split(",") if o.strip()]

    @property
    def drive_scopes(self) -> list[str]:
        drive_scope = (
            "https://www.googleapis.com/auth/drive.readonly"
            if self.google_drive_readonly
            else "https://www.googleapis.com/auth/drive"
        )
        return [
            drive_scope,
            "openid",
            "https://www.googleapis.com/auth/userinfo.email",
            "https://www.googleapis.com/auth/userinfo.profile",
        ]

    @property
    def resolved_db_path(self) -> Path:
        p = Path(self.database_path)
        return p if p.is_absolute() else PROJECT_ROOT / p

    @property
    def resolved_staged_dir(self) -> Path:
        p = Path(self.staged_uploads_dir)
        return p if p.is_absolute() else PROJECT_ROOT / p

    def get_fernet(self) -> Fernet:
        if self.token_encryption_key:
            return Fernet(self.token_encryption_key.encode("utf-8"))
        key_file = self.resolved_db_path.parent / ".fernet.key"
        key_file.parent.mkdir(parents=True, exist_ok=True)
        if key_file.exists():
            key = key_file.read_bytes().strip()
        else:
            key = Fernet.generate_key()
            key_file.write_bytes(key)
            key_file.chmod(0o600)
        return Fernet(key)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
