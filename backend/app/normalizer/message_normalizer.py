from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

from app.models.message import NormalizedMessage, RawParseResult


WORD_TOKEN_RE = re.compile(r"[0-9A-Za-zА-Яа-яЁёІіЇїЄєҐґ]+(?:[-'][0-9A-Za-zА-Яа-яЁёІіЇїЄєҐґ]+)*")


def extract_telegram_text(raw_text: Any) -> str:
    """Flatten Telegram text field (plain string or mixed entity list)."""
    if raw_text is None:
        return ""
    if isinstance(raw_text, str):
        return raw_text
    if isinstance(raw_text, list):
        parts: List[str] = []
        for chunk in raw_text:
            if isinstance(chunk, str):
                parts.append(chunk)
            elif isinstance(chunk, dict):
                val = chunk.get("text")
                if isinstance(val, str):
                    parts.append(val)
        return "".join(parts)
    return str(raw_text)


def detect_media_type(raw: Dict[str, Any]) -> Optional[str]:
    """Normalize Telegram media fields into consistent media_type categories."""
    if raw.get("photo") is not None:
        return "photo"

    mt = raw.get("media_type")
    if isinstance(mt, str) and mt.strip():
        mapping = {
            "video_file": "video",
            "audio_file": "audio",
            "voice_message": "voice_message",
            "video_message": "video_message",
            "sticker": "sticker",
            "animation": "animation",
        }
        return mapping.get(mt, mt)

    if raw.get("file") is not None:
        mime = str(raw.get("mime_type") or "").lower()
        if mime.startswith("image/"):
            return "photo"
        if mime.startswith("video/"):
            return "video"
        if mime.startswith("audio/"):
            return "audio"
        return "document"

    if raw.get("poll") is not None:
        return "poll"
    if raw.get("location_information") is not None:
        return "location"
    if raw.get("contact_information") is not None:
        return "contact"

    return None


def parse_telegram_timestamp(
    raw: Dict[str, Any], tz_offset_minutes: Optional[int] = None
) -> Optional[datetime]:
    """Parse timestamp preferring date_unixtime (UTC) converted to target local timezone."""
    target_tz = (
        timezone(timedelta(minutes=tz_offset_minutes))
        if tz_offset_minutes is not None
        else datetime.now().astimezone().tzinfo
    )

    unix_raw = raw.get("date_unixtime")
    if unix_raw is not None and str(unix_raw).strip() != "":
        try:
            unix_val = int(float(str(unix_raw).strip()))
            if unix_val >= 0:
                return datetime.fromtimestamp(unix_val, tz=timezone.utc).astimezone(target_tz)
        except (ValueError, OverflowError, OSError):
            pass

    date_str = raw.get("date")
    if isinstance(date_str, str) and date_str.strip():
        try:
            dt = datetime.fromisoformat(date_str.strip().replace("Z", "+00:00"))
            if dt.tzinfo is None:
                return dt.replace(tzinfo=target_tz)
            return dt.astimezone(target_tz)
        except ValueError:
            pass

    return None


class MessageNormalizer:
    """Normalizes RawParseResult into validated NormalizedMessage records."""

    def normalize(
        self,
        raw_result: RawParseResult,
        tz_offset_minutes: Optional[int] = None,
    ) -> Tuple[List[NormalizedMessage], List[str]]:
        normalized: List[NormalizedMessage] = []
        warnings = list(raw_result.warnings)

        for idx, raw in enumerate(raw_result.messages):
            ts = parse_telegram_timestamp(raw, tz_offset_minutes=tz_offset_minutes)
            if ts is None:
                warnings.append(
                    f"Сообщение id={raw.get('id', idx)} пропущено: отсутствует или некорректна дата отправки."
                )
                continue

            raw_type = str(raw.get("type") or "message").strip().lower()
            msg_type = "service" if raw_type == "service" else "message"

            source_msg_id = str(raw.get("id") if raw.get("id") is not None else f"auto_{idx}")
            unique_id = f"{raw_result.chat_id}:{source_msg_id}"

            if msg_type == "service":
                sender_name = str(raw.get("actor") or "Telegram").strip() or "Telegram"
                sender_id = str(raw.get("actor_id")) if raw.get("actor_id") is not None else None
                service_action = str(raw.get("action") or "service_event")
            else:
                sender_name = str(raw.get("from") or raw.get("actor") or "Deleted / Unknown").strip()
                if not sender_name:
                    sender_name = "Deleted / Unknown"
                raw_sid = raw.get("from_id") if raw.get("from_id") is not None else raw.get("actor_id")
                sender_id = str(raw_sid) if raw_sid is not None else f"name:{sender_name}"
                service_action = None

            extracted_text = extract_telegram_text(raw.get("text"))
            if not extracted_text and raw.get("text_entities"):
                extracted_text = extract_telegram_text(raw.get("text_entities"))

            clean_stripped = extracted_text.strip()
            has_text = bool(clean_stripped) and msg_type == "message"
            media_type = detect_media_type(raw) if msg_type == "message" else None

            # Attachments without text must NOT contribute to text length or word counts
            if has_text:
                char_count = len(clean_stripped)
                word_count = len(WORD_TOKEN_RE.findall(clean_stripped))
            else:
                char_count = 0
                word_count = 0

            forwarded_from = raw.get("forwarded_from")
            is_forwarded = forwarded_from is not None and str(forwarded_from).strip() != ""

            reply_id = raw.get("reply_to_message_id")
            reply_to_str = str(reply_id) if reply_id is not None else None

            raw_meta: Dict[str, Any] = {}
            if raw.get("duration_seconds") is not None:
                raw_meta["duration_seconds"] = raw.get("duration_seconds")
            if raw.get("sticker_emoji") is not None:
                raw_meta["sticker_emoji"] = raw.get("sticker_emoji")
            if raw.get("reactions") is not None:
                raw_meta["reactions"] = raw.get("reactions")

            normalized.append(
                NormalizedMessage(
                    id=unique_id,
                    source_message_id=source_msg_id,
                    chat_id=raw_result.chat_id,
                    source_type=raw_result.source_format,
                    message_type=msg_type,
                    sender_id=sender_id,
                    sender_name=sender_name,
                    timestamp=ts,
                    timestamp_unix=int(ts.timestamp()),
                    local_date=ts.strftime("%Y-%m-%d"),
                    local_hour=ts.hour,
                    local_weekday=ts.weekday(),
                    text=extracted_text if msg_type == "message" else (clean_stripped or service_action or ""),
                    has_text=has_text,
                    char_count=char_count,
                    word_count=word_count,
                    media_type=media_type,
                    is_forwarded=is_forwarded,
                    forwarded_from=str(forwarded_from) if is_forwarded else None,
                    reply_to_message_id=reply_to_str,
                    service_action=service_action,
                    raw_metadata=raw_meta,
                )
            )

        return normalized, warnings
