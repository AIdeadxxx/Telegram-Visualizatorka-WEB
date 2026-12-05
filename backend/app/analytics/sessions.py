from __future__ import annotations

import statistics as py_stats
from collections import defaultdict
from typing import Dict, List

from app.models.analytics import SessionItem, SessionsReport
from app.models.message import NormalizedMessage


def compute_sessions(
    chat_id: str,
    messages: List[NormalizedMessage],
    gap_hours: float = 4.0,
) -> SessionsReport:
    """
    Split chronologically ordered user messages into conversation sessions.

    Formula:
    - A new session begins whenever (curr.timestamp_unix - prev.timestamp_unix) > gap_hours * 3600.
    - Session duration = last_msg.timestamp_unix - first_msg.timestamp_unix (not sum of intervals).
    - Average interval = duration / (message_count - 1) for sessions with >= 2 messages.
    """
    user_msgs = sorted(
        [m for m in messages if m.message_type == "message"],
        key=lambda m: (m.timestamp_unix, m.seq or 0),
    )

    if not user_msgs:
        return SessionsReport(
            chat_id=chat_id,
            gap_threshold_hours=gap_hours,
            total_sessions=0,
            avg_duration_seconds=0.0,
            median_duration_seconds=0.0,
            longest_pause_seconds=0,
            sessions=[],
        )

    gap_seconds = int(gap_hours * 3600)
    groups: List[List[NormalizedMessage]] = [[user_msgs[0]]]

    for msg in user_msgs[1:]:
        prev = groups[-1][-1]
        if (msg.timestamp_unix - prev.timestamp_unix) > gap_seconds:
            groups.append([msg])
        else:
            groups[-1].append(msg)

    sessions: List[SessionItem] = []
    durations: List[int] = []

    for idx, grp in enumerate(groups, start=1):
        first = grp[0]
        last = grp[-1]
        duration = max(0, last.timestamp_unix - first.timestamp_unix)
        durations.append(duration)
        cnt = len(grp)
        avg_interval = round(duration / (cnt - 1), 2) if cnt >= 2 else 0.0
        total_words = sum(m.word_count for m in grp if m.has_text)

        p_counts: Dict[str, int] = defaultdict(int)
        for m in grp:
            p_counts[m.sender_name] += 1

        sessions.append(
            SessionItem(
                session_index=idx,
                start_ts=first.timestamp_unix,
                end_ts=last.timestamp_unix,
                start_iso=first.timestamp.isoformat(),
                end_iso=last.timestamp.isoformat(),
                duration_seconds=duration,
                message_count=cnt,
                word_count=total_words,
                avg_interval_seconds=avg_interval,
                initiator_id=first.sender_id,
                initiator_name=first.sender_name,
                participant_counts=dict(p_counts),
            )
        )

    longest_session = max(sessions, key=lambda s: (s.duration_seconds, s.message_count))
    shortest_session = min(sessions, key=lambda s: (s.duration_seconds, s.message_count))

    longest_pause = 0
    longest_pause_start: str | None = None
    longest_pause_end: str | None = None
    for prev_s, next_s in zip(sessions, sessions[1:]):
        pause = max(0, next_s.start_ts - prev_s.end_ts)
        if pause > longest_pause:
            longest_pause = pause
            longest_pause_start = prev_s.end_iso
            longest_pause_end = next_s.start_iso

    return SessionsReport(
        chat_id=chat_id,
        gap_threshold_hours=gap_hours,
        total_sessions=len(sessions),
        longest_session=longest_session,
        shortest_session=shortest_session,
        avg_duration_seconds=round(sum(durations) / len(durations), 2),
        median_duration_seconds=round(float(py_stats.median(durations)), 2),
        longest_pause_seconds=longest_pause,
        longest_pause_start_iso=longest_pause_start,
        longest_pause_end_iso=longest_pause_end,
        sessions=sessions,
    )
