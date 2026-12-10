"""Workspace overview routes (summaries, activity cards, counters for left/right panels)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends

from app.database import Database
from app.routes.auth_routes import get_db, get_session_id

router = APIRouter(prefix="/api/workspace", tags=["workspace"])


@router.get("/overview")
def workspace_overview(
    session_id: str = Depends(get_session_id),
    db: Database = Depends(get_db),
) -> dict[str, Any]:
    chats = db.list_chats(session_id)
    summaries = db.list_summaries(session_id)
    activities = db.list_activities(session_id, limit=10)
    return {
        "counts": {
            "chats": len(chats),
            "summaries": len(summaries),
            "activities": len(activities),
        },
        "chats": chats,
        "summaries": summaries,
        "activities": activities,
    }
