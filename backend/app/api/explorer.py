from __future__ import annotations

from typing import Optional
from fastapi import APIRouter, HTTPException, Query

from app.database.repository import ChatRepository

router = APIRouter(prefix="/api/chats/{chat_id}", tags=["explorer"])
repo = ChatRepository()


@router.get("/messages")
def list_messages(
    chat_id: str,
    q: Optional[str] = Query(default=None),
    sender_id: Optional[str] = Query(default=None),
    date_from: Optional[str] = Query(default=None),
    date_to: Optional[str] = Query(default=None),
    content_type: Optional[str] = Query(default=None),
    include_service: bool = Query(default=False),
    around_seq: Optional[int] = Query(default=None),
    around_source_id: Optional[str] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> dict:
    if not repo.get_chat(chat_id):
        raise HTTPException(status_code=404, detail="Переписка не найдена.")

    return repo.query_messages(
        chat_id=chat_id,
        q=q,
        sender_id=sender_id,
        date_from=date_from,
        date_to=date_to,
        content_type=content_type,
        include_service=include_service,
        around_seq=around_seq,
        around_source_id=around_source_id,
        limit=limit,
        offset=offset,
    )
