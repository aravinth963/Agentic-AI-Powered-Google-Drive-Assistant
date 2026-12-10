"""Google OAuth 2.0 routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from fastapi.responses import RedirectResponse

from app.auth.google_oauth import GoogleAuthManager, OAuthConfigurationError
from app.config import Settings, get_settings
from app.database import Database

router = APIRouter(prefix="/api/auth", tags=["auth"])


def get_session_id(x_session_id: str | None = Header(default=None)) -> str:
    if not x_session_id or not x_session_id.strip():
        return "default-session"
    return x_session_id.strip()[:128]


def get_db(settings: Settings = Depends(get_settings)) -> Database:
    return Database(settings.resolved_db_path)


def get_auth_manager(
    settings: Settings = Depends(get_settings),
    db: Database = Depends(get_db),
) -> GoogleAuthManager:
    return GoogleAuthManager(settings=settings, db=db)


@router.get("/status")
def auth_status(
    session_id: str = Depends(get_session_id),
    auth_manager: GoogleAuthManager = Depends(get_auth_manager),
) -> dict:
    return auth_manager.get_status(session_id)


@router.get("/google/login")
def google_login(
    session_id: str = Depends(get_session_id),
    auth_manager: GoogleAuthManager = Depends(get_auth_manager),
) -> dict[str, str]:
    try:
        url = auth_manager.create_authorization_url(session_id)
        return {"authorization_url": url}
    except OAuthConfigurationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/google/callback")
def google_callback(
    code: str = Query(...),
    state: str = Query(...),
    settings: Settings = Depends(get_settings),
    auth_manager: GoogleAuthManager = Depends(get_auth_manager),
) -> RedirectResponse:
    try:
        session_id, _ = auth_manager.handle_callback(code=code, state=state)
        return RedirectResponse(
            url=f"{settings.frontend_url}?oauth=connected&session={session_id}"
        )
    except Exception as exc:
        return RedirectResponse(
            url=f"{settings.frontend_url}?oauth=error&reason={str(exc)[:120]}"
        )


@router.post("/disconnect")
def disconnect_google(
    session_id: str = Depends(get_session_id),
    auth_manager: GoogleAuthManager = Depends(get_auth_manager),
) -> dict[str, bool]:
    auth_manager.disconnect(session_id)
    return {"disconnected": True}
