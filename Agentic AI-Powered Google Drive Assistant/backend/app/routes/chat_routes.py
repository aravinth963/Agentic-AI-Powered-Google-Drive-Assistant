"""Chat & agentic conversation routes."""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.agent.orchestrator import AgentOrchestrator
from app.auth.google_oauth import GoogleAuthManager
from app.config import Settings, get_settings
from app.database import Database
from app.routes.auth_routes import get_auth_manager, get_db, get_session_id

router = APIRouter(prefix="/api/chats", tags=["chats"])


class CreateChatRequest(BaseModel):
    title: str = "New Drive Conversation"
    focus_mode: str = "Summarize reports"


class SendMessageRequest(BaseModel):
    message: str
    focus_mode: str = "Summarize reports"
    staged_upload_id: str | None = None
    target_folder_id: str | None = None


class ConfirmActionRequest(BaseModel):
    confirmation_id: str
    approve: bool


def get_orchestrator(
    settings: Settings = Depends(get_settings),
    db: Database = Depends(get_db),
    auth_manager: GoogleAuthManager = Depends(get_auth_manager),
) -> AgentOrchestrator:
    return AgentOrchestrator(settings=settings, db=db, auth_manager=auth_manager)


@router.get("")
def list_chats(
    session_id: str = Depends(get_session_id),
    db: Database = Depends(get_db),
) -> dict[str, Any]:
    return {"chats": db.list_chats(session_id)}


@router.post("")
def create_chat(
    body: CreateChatRequest,
    session_id: str = Depends(get_session_id),
    db: Database = Depends(get_db),
) -> dict[str, Any]:
    chat = db.create_chat(
        chat_id=str(uuid.uuid4()),
        session_id=session_id,
        title=body.title,
        focus_mode=body.focus_mode,
    )
    return {"chat": chat}


@router.get("/{chat_id}/messages")
def get_chat_messages(
    chat_id: str,
    session_id: str = Depends(get_session_id),
    db: Database = Depends(get_db),
) -> dict[str, Any]:
    chat = db.get_chat(chat_id, session_id)
    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found.")
    return {"chat": chat, "messages": db.list_messages(chat_id)}


@router.delete("/{chat_id}")
def delete_chat(
    chat_id: str,
    session_id: str = Depends(get_session_id),
    db: Database = Depends(get_db),
) -> dict[str, bool]:
    db.delete_chat(chat_id, session_id)
    return {"deleted": True}


@router.post("/{chat_id}/message")
def send_message(
    chat_id: str,
    body: SendMessageRequest,
    session_id: str = Depends(get_session_id),
    db: Database = Depends(get_db),
    orchestrator: AgentOrchestrator = Depends(get_orchestrator),
) -> dict[str, Any]:
    chat = db.get_chat(chat_id, session_id)
    if not chat:
        db.create_chat(
            chat_id=chat_id,
            session_id=session_id,
            title="New Drive Conversation",
            focus_mode=body.focus_mode,
        )
    if not body.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty.")

    reply = orchestrator.run_turn(
        session_id=session_id,
        chat_id=chat_id,
        user_message=body.message.strip(),
        focus_mode=body.focus_mode,
        staged_upload_id=body.staged_upload_id,
        target_folder_id=body.target_folder_id,
    )
    return {"reply": reply, "chat": db.get_chat(chat_id, session_id)}


@router.post("/confirm")
def confirm_action(
    body: ConfirmActionRequest,
    session_id: str = Depends(get_session_id),
    orchestrator: AgentOrchestrator = Depends(get_orchestrator),
) -> dict[str, Any]:
    try:
        reply = orchestrator.execute_confirmed_action(
            session_id=session_id,
            confirmation_id=body.confirmation_id,
            approve=body.approve,
        )
        return {"reply": reply}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Action failed: {exc}") from exc
