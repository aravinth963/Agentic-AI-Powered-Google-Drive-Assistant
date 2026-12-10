"""FastAPI application entrypoint for Drive AI Assistant."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import Database
from app.routes.auth_routes import router as auth_router
from app.routes.chat_routes import router as chat_router
from app.routes.drive_routes import router as drive_router
from app.routes.workspace_routes import router as workspace_router

settings = get_settings()
Database(settings.resolved_db_path)

app = FastAPI(
    title="Drive AI Assistant API",
    description="Agentic AI Google Drive Assistant powered by Gemini and Google Drive API v3.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(chat_router)
app.include_router(drive_router)
app.include_router(workspace_router)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok", "model": settings.gemini_model}
