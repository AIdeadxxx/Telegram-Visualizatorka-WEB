from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field


class NormalizedMessage(BaseModel):
    """Unified internal message model shared across all parsers and analytics modules."""

    id: str
    source_message_id: str
    chat_id: str
    source_type: str = "telegram_json"
    message_type: Literal["message", "service"] = "message"
    sender_id: Optional[str] = None
    sender_name: str = "Unknown"
    timestamp: datetime
    timestamp_unix: int
    local_date: str
    local_hour: int = Field(ge=0, le=23)
    local_weekday: int = Field(ge=0, le=6)
    text: str = ""
    has_text: bool = False
    char_count: int = 0
    word_count: int = 0
    media_type: Optional[str] = None
    is_forwarded: bool = False
    forwarded_from: Optional[str] = None
    reply_to_message_id: Optional[str] = None
    service_action: Optional[str] = None
    raw_metadata: Dict[str, Any] = Field(default_factory=dict)
    seq: Optional[int] = None


class ParticipantInfo(BaseModel):
    sender_id: str
    sender_name: str
    message_count: int = 0
    percentage: float = 0.0


class ChatMetadata(BaseModel):
    id: str
    name: str
    chat_type: str
    source_format: str = "telegram_json"
    imported_at: str
    first_message_ts: Optional[int] = None
    last_message_ts: Optional[int] = None
    first_message_iso: Optional[str] = None
    last_message_iso: Optional[str] = None
    total_messages: int = 0
    service_messages: int = 0
    participants: List[ParticipantInfo] = Field(default_factory=list)
    warnings_count: int = 0
    import_warnings: List[str] = Field(default_factory=list)


class RawParseResult(BaseModel):
    chat_id: str
    chat_name: str
    chat_type: str
    source_format: str
    messages: List[Dict[str, Any]]
    warnings: List[str] = Field(default_factory=list)
