from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.models import (
    ChatSession,
    ChatSessionCreate,
    ChatSessionSummary,
    ChatSessionUpdate,
)
from app.services.store import store

router = APIRouter(prefix="/api/projects/{project_id}/sessions", tags=["sessions"])


def _ensure_project(project_id: str) -> None:
    if not store.get_project(project_id):
        raise HTTPException(status_code=404, detail="项目不存在")


@router.get("", response_model=list[ChatSessionSummary])
def list_sessions(project_id: str) -> list[ChatSessionSummary]:
    _ensure_project(project_id)
    return store.list_sessions(project_id)


@router.post("", response_model=ChatSession, status_code=201)
def create_session(project_id: str, payload: ChatSessionCreate) -> ChatSession:
    _ensure_project(project_id)
    session = ChatSession(projectId=project_id, title=payload.title.strip() or "新会话")
    return store.save_session(session)


@router.get("/{session_id}", response_model=ChatSession)
def get_session(project_id: str, session_id: str) -> ChatSession:
    _ensure_project(project_id)
    session = store.get_session(project_id, session_id)
    if not session:
        raise HTTPException(status_code=404, detail="会话不存在")
    return session


@router.patch("/{session_id}", response_model=ChatSession)
def update_session(
    project_id: str,
    session_id: str,
    payload: ChatSessionUpdate,
) -> ChatSession:
    _ensure_project(project_id)
    session = store.get_session(project_id, session_id)
    if not session:
        raise HTTPException(status_code=404, detail="会话不存在")
    session.title = payload.title.strip()
    return store.save_session(session)


@router.delete("/{session_id}")
def delete_session(project_id: str, session_id: str) -> dict[str, bool]:
    _ensure_project(project_id)
    deleted = store.delete_session(project_id, session_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="会话不存在")
    return {"deleted": True}
