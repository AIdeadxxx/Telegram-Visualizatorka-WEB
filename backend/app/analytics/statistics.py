from __future__ import annotations

from collections import defaultdict
from typing import Dict, List, Optional, Set

from app.models.analytics import (
    ParticipantComparison,
    ParticipantStats,
    StatisticsReport,
)
from app.models.message import NormalizedMessage


def compute_statistics(chat_id: str, messages: List[NormalizedMessage]) -> StatisticsReport:
    """
    Compute global and per-participant conversation statistics.

    Rules:
    - Service messages are excluded from user message counts, word/char totals, and active days.
    - Media-only attachments (has_text == False) count toward total_user_messages and
      media_only_count, but NOT toward total_text_messages, word_count, char_count, or avg length.
    """
    user_msgs = [m for m in messages if m.message_type == "message"]
    service_msgs = [m for m in messages if m.message_type == "service"]

    total_user = len(user_msgs)
    total_text_msgs = 0
    total_media_only = 0
    total_words = 0
    total_chars = 0

    longest_chars = 0
    longest_preview = ""
    longest_source_id: Optional[str] = None
    longest_sender: Optional[str] = None

    active_dates_all: Set[str] = set()
    by_sender: Dict[str, Dict] = defaultdict(
        lambda: {
            "sender_name": "Unknown",
            "message_count": 0,
            "text_message_count": 0,
            "media_only_count": 0,
            "word_count": 0,
            "char_count": 0,
            "longest_chars": 0,
            "longest_id": None,
            "longest_source_id": None,
            "active_dates": set(),
            "forwarded_count": 0,
            "reply_count": 0,
            "media_breakdown": defaultdict(int),
        }
    )

    for m in user_msgs:
        sid = m.sender_id or f"name:{m.sender_name}"
        entry = by_sender[sid]
        entry["sender_name"] = m.sender_name or entry["sender_name"]
        entry["message_count"] += 1
        entry["active_dates"].add(m.local_date)
        active_dates_all.add(m.local_date)

        if m.is_forwarded:
            entry["forwarded_count"] += 1
        if m.reply_to_message_id is not None:
            entry["reply_count"] += 1
        if m.media_type:
            entry["media_breakdown"][m.media_type] += 1

        if m.has_text:
            total_text_msgs += 1
            total_words += m.word_count
            total_chars += m.char_count
            entry["text_message_count"] += 1
            entry["word_count"] += m.word_count
            entry["char_count"] += m.char_count

            if m.char_count > entry["longest_chars"]:
                entry["longest_chars"] = m.char_count
                entry["longest_id"] = m.id
                entry["longest_source_id"] = m.source_message_id

            if m.char_count > longest_chars:
                longest_chars = m.char_count
                longest_preview = m.text.strip()[:220]
                longest_source_id = m.source_message_id
                longest_sender = m.sender_name
        else:
            total_media_only += 1
            entry["media_only_count"] += 1

    participant_stats: List[ParticipantStats] = []
    for sid, entry in by_sender.items():
        mc = entry["message_count"]
        tmc = entry["text_message_count"]
        participant_stats.append(
            ParticipantStats(
                sender_id=sid,
                sender_name=entry["sender_name"],
                message_count=mc,
                percentage=round((mc / total_user) * 100, 2) if total_user > 0 else 0.0,
                text_message_count=tmc,
                media_only_count=entry["media_only_count"],
                word_count=entry["word_count"],
                char_count=entry["char_count"],
                avg_message_length_chars=round(entry["char_count"] / tmc, 2) if tmc > 0 else 0.0,
                avg_words_per_message=round(entry["word_count"] / tmc, 2) if tmc > 0 else 0.0,
                longest_message_chars=entry["longest_chars"],
                longest_message_id=entry["longest_id"],
                longest_message_source_id=entry["longest_source_id"],
                active_days=len(entry["active_dates"]),
                forwarded_count=entry["forwarded_count"],
                reply_count=entry["reply_count"],
                media_breakdown=dict(entry["media_breakdown"]),
            )
        )

    participant_stats.sort(key=lambda p: p.message_count, reverse=True)

    comparison = ParticipantComparison()
    if len(participant_stats) >= 2:
        p1, p2 = participant_stats[0], participant_stats[1]
        comparison = ParticipantComparison(
            leader_id=p1.sender_id,
            leader_name=p1.sender_name,
            message_diff=p1.message_count - p2.message_count,
            percentage_point_diff=round(p1.percentage - p2.percentage, 2),
            word_diff=p1.word_count - p2.word_count,
        )
    elif len(participant_stats) == 1:
        p1 = participant_stats[0]
        comparison = ParticipantComparison(
            leader_id=p1.sender_id,
            leader_name=p1.sender_name,
            message_diff=p1.message_count,
            percentage_point_diff=100.0,
            word_diff=p1.word_count,
        )

    sorted_user = sorted(user_msgs, key=lambda m: (m.timestamp_unix, m.seq or 0))
    first_iso = sorted_user[0].timestamp.isoformat() if sorted_user else None
    last_iso = sorted_user[-1].timestamp.isoformat() if sorted_user else None

    if sorted_user:
        span_days = max(1, (sorted_user[-1].timestamp.date() - sorted_user[0].timestamp.date()).days + 1)
    else:
        span_days = 0

    active_days_cnt = len(active_dates_all)

    return StatisticsReport(
        chat_id=chat_id,
        total_user_messages=total_user,
        total_text_messages=total_text_msgs,
        total_media_only_messages=total_media_only,
        total_service_messages=len(service_msgs),
        total_words=total_words,
        total_chars=total_chars,
        avg_message_length_chars=round(total_chars / total_text_msgs, 2) if total_text_msgs > 0 else 0.0,
        avg_words_per_message=round(total_words / total_text_msgs, 2) if total_text_msgs > 0 else 0.0,
        longest_message_chars=longest_chars,
        longest_message_preview=longest_preview,
        longest_message_source_id=longest_source_id,
        longest_message_sender=longest_sender,
        active_days=active_days_cnt,
        calendar_days_span=span_days,
        avg_messages_per_active_day=round(total_user / active_days_cnt, 2) if active_days_cnt > 0 else 0.0,
        avg_messages_per_calendar_day=round(total_user / span_days, 2) if span_days > 0 else 0.0,
        first_message_iso=first_iso,
        last_message_iso=last_iso,
        participants=participant_stats,
        comparison=comparison,
    )
