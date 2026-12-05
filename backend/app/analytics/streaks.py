from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from typing import Dict, List, Optional, Set

from app.models.analytics import StreakInterval, StreakSummary, StreaksReport
from app.models.message import NormalizedMessage


def _build_streak_summary(
    mode: str,
    description: str,
    active_dates_sorted: List[date],
) -> StreakSummary:
    if not active_dates_sorted:
        return StreakSummary(
            mode=mode,  # type: ignore[arg-type]
            description=description,
            current_streak=0,
            max_streak=0,
            active_days=0,
            longest_break_days=0,
            history=[],
        )

    intervals: List[StreakInterval] = []
    run_start = active_dates_sorted[0]
    run_prev = active_dates_sorted[0]

    longest_break = 0
    longest_break_start: Optional[str] = None
    longest_break_end: Optional[str] = None

    for curr in active_dates_sorted[1:]:
        diff = (curr - run_prev).days
        if diff == 1:
            run_prev = curr
        else:
            length = (run_prev - run_start).days + 1
            intervals.append(
                StreakInterval(
                    start_date=run_start.isoformat(),
                    end_date=run_prev.isoformat(),
                    length_days=length,
                )
            )
            gap_days = diff - 1
            if gap_days > longest_break:
                longest_break = gap_days
                longest_break_start = (run_prev + timedelta(days=1)).isoformat()
                longest_break_end = (curr - timedelta(days=1)).isoformat()
            run_start = curr
            run_prev = curr

    intervals.append(
        StreakInterval(
            start_date=run_start.isoformat(),
            end_date=run_prev.isoformat(),
            length_days=(run_prev - run_start).days + 1,
        )
    )

    max_streak = max(iv.length_days for iv in intervals)
    # Current streak relative to the last recorded conversation day (or history tail)
    current_streak = intervals[-1].length_days if intervals else 0

    return StreakSummary(
        mode=mode,  # type: ignore[arg-type]
        description=description,
        current_streak=current_streak,
        max_streak=max_streak,
        active_days=len(active_dates_sorted),
        longest_break_days=longest_break,
        longest_break_start=longest_break_start,
        longest_break_end=longest_break_end,
        history=sorted(intervals, key=lambda x: (x.length_days, x.end_date), reverse=True),
    )


def compute_streaks(
    chat_id: str,
    messages: List[NormalizedMessage],
    tz_offset_minutes: Optional[int] = None,
) -> StreaksReport:
    """
    Calculate communication streaks from user messages only (service messages excluded).

    Two independent streak variants:
    1. shared_any: Day is active if >= 1 participant sent a user message.
    2. joint_all: Day is active if all primary participants (or >= 2 participants in large groups,
       or both in 1-on-1 dialogs) sent at least one user message on that day.
    """
    user_msgs = [m for m in messages if m.message_type == "message"]

    if not user_msgs:
        empty_any = _build_streak_summary(
            "shared_any",
            "Хотя бы один участник отправил сообщение за день",
            [],
        )
        empty_joint = _build_streak_summary(
            "joint_all",
            "Оба (все) участника обменялись сообщениями за день",
            [],
        )
        return StreaksReport(
            chat_id=chat_id,
            shared_any=empty_any,
            joint_all=empty_joint,
            calendar_days=[],
        )

    all_senders: Set[str] = set()
    day_senders: Dict[date, Set[str]] = defaultdict(set)
    day_counts: Dict[date, int] = defaultdict(int)

    for m in user_msgs:
        if tz_offset_minutes is not None:
            dt = datetime.fromtimestamp(m.timestamp_unix, tz=timezone.utc).astimezone(
                timezone(timedelta(minutes=tz_offset_minutes))
            )
            d = dt.date()
        else:
            d = m.timestamp.date()

        sid = m.sender_id or f"name:{m.sender_name}"
        all_senders.add(sid)
        day_senders[d].add(sid)
        day_counts[d] += 1

    required_joint_count = 2 if len(all_senders) >= 2 else 1
    if len(all_senders) == 2:
        joint_desc = "Оба участника отправили хотя бы по 1 сообщению за день"
        joint_dates = sorted(d for d, sids in day_senders.items() if len(sids) == 2)
    else:
        joint_desc = (
            "Минимум 2 участника обменялись сообщениями за день"
            if required_joint_count == 2
            else "Участник отправил сообщение за день"
        )
        joint_dates = sorted(
            d for d, sids in day_senders.items() if len(sids) >= required_joint_count
        )

    any_dates = sorted(day_counts.keys())

    shared_any = _build_streak_summary(
        "shared_any",
        "Хотя бы один участник отправил сообщение за день",
        any_dates,
    )
    joint_all = _build_streak_summary("joint_all", joint_desc, joint_dates)

    joint_set = set(joint_dates)
    calendar_days = [
        {
            "date": d.isoformat(),
            "count": day_counts[d],
            "senders_count": len(day_senders[d]),
            "is_joint": d in joint_set,
        }
        for d in any_dates
    ]

    return StreaksReport(
        chat_id=chat_id,
        shared_any=shared_any,
        joint_all=joint_all,
        calendar_days=calendar_days,
    )
