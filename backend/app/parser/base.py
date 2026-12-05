from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List, Tuple

from app.models.message import RawParseResult


class ChatParserError(ValueError):
    """Raised when an input export file cannot be parsed."""


class BaseChatParser(ABC):
    """Abstract adapter for chat history formats (Telegram JSON, future WhatsApp, etc.)."""

    source_format: str = "unknown"

    @abstractmethod
    def parse_files(self, files: List[Tuple[str, bytes]]) -> RawParseResult:
        """Parse one or more uploaded files representing a conversation."""
        raise NotImplementedError
