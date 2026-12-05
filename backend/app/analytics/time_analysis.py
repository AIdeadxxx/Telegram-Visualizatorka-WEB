from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional

from app.analytics.sessions import compute_sessions
from app.core.config import PeriodDef
from app.models.analytics import PeriodOfDayStats, TimeAnalysisReport
from app.models.message import NormalizedMessage


WEEKDAY_NAMES_RU = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]


def _resolve_local_dt(msg: NormalizedMessage, tz_offset_minutes: Optional[int]) -> datetime:
    if tz_offset_minutes is None:
        return msg.timestamp
    target_tz = timezone(timedelta(minutes=tz_offset_minutes))
    return datetime.fromtimestamp(msg.timestamp_unix, tz=timezone.utc).astimezone(target_tz)


def classify_period(hour: int, periods_cfg: Dict[str, PeriodDef]) -> str:
    for key, p in periods_cfg.items():
        if p.start_hour <= p.end_hour:
            if p.start_hour <= hour <= p.end_hour:
                return key
        else:
            if hour >= p.start_hour or hour <= p.end_hour:
                return key
    return "day"


def compute_time_analysis(
    chat_id: str,
    messages: List[NormalizedMessage],
    periods_cfg: Dict[str, PeriodDef],
    session_gap_hours: float = 4.0,
    tz_offset_minutes: Optional[int] = None,
) -> TimeAnalysisReport:
    """
    Analyze message distribution across:
    - 4 day periods (morning/day/evening/night)
    - 24 hours of day
    - 7 days of week
    - 7x24 heatmap
    - Monthly and daily timelines
    """
    user_msgs = sorted(
        [m for m in messages if m.message_type == "message"],
        key=lambda m: (m.timestamp_unix, m.seq or 0),
    )

    total = len(user_msgs)
    hourly_counts = [0] * 24
    weekday_counts = [0] * 7
    heatmap = [[0 for _ in range(24)] for _ in range(7)]
    monthly_counts: Dict[str, int] = defaultdict(int)
    daily_counts: Dict[str, int] = defaultdict(int)
    daily_by_sender: Dict[str, Dict[str, int]] = defaultdict(lambda: defaultdict(int))

    period_msgs: Dict[str, int] = defaultdict(int)
    period_participants: Dict[str, Dict[str, int]] = defaultdict(lambda: defaultdict(int))
    period_weekdays: Dict[str, Dict[int, int]] = defaultdict(lambda: defaultdict(int))

    for m in user_msgs:
        dt = _resolve_local_dt(m, tz_offset_minutes)
        hr = dt.hour
        wd = dt.weekday()
        day_str = dt.strftime("%Y-%m-%d")
        month_str = dt.strftime("%Y-%m")

        hourly_counts[hr] += 1
        weekday_counts[wd] += 1
        heatmap[wd][hr] += 1
        monthly_counts[month_str] += 1
        daily_counts[day_str] += 1
        daily_by_sender[day_str][m.sender_name] += 1

        pkey = classify_period(hr, periods_cfg)
        period_msgs[pkey] += 1
        period_participants[pkey][m.sender_name] += 1
        period_weekdays[pkey][wd] += 1

    # Associate sessions to the period of their starting message
    sessions_report = compute_sessions(chat_id, user_msgs, gap_hours=session_gap_hours)
    period_session_durations: Dict[str, List[int]] = defaultdict(list)

    for s in sessions_report.sessions:
        if tz_offset_minutes is not None:
            sdt = datetime.fromtimestamp(s.start_ts, tz=timezone.utc).astimezone(
                timezone(timedelta(minutes=tz_offset_minutes))
            )
        else:
            sdt = datetime.fromisoformat(s.start_iso)
        pkey = classify_period(sdt.hour, periods_cfg)
        period_session_durations[pkey].append(s.duration_seconds)

    ordered_keys = ["morning", "day", "evening", "night"]
    period_stats: List[PeriodOfDayStats] = []
    for key in ordered_keys:
        if key not in periods_cfg:
            continue
        pdef = periods_cfg[key]
        cnt = period_msgs.get(key, 0)
        durs = period_session_durations.get(key, [])
        wd_map = period_weekdays.get(key, {})
        top_wd = WEEKDAY_NAMES_RU[max(wd_map, key=wd_map.get)] if wd_map else None

        period_stats.append(
            PeriodOfDayStats(
                key=key,
                label=pdef.label,
                message_count=cnt,
                percentage=round((cnt / total) * 100, 2) if total > 0 else 0.0,
                sessions_started=len(durs),
                avg_session_duration_seconds=round(sum(durs) / len(durs), 2) if durs else 0.0,
                participant_counts=dict(period_participants.get(key, {})),
                most_active_weekday=top_wd,
            )
        )

    hourly_dist = [{"hour": h, "label": f"{h:02d}:00", "count": hourly_counts[h]} for h in range(24)]
    weekday_dist = [
        {"weekday": wd, "label": WEEKDAY_NAMES_RU[wd], "count": weekday_counts[wd]} for wd in range(7)
    ]
    monthly_dist = [
        {"month": m_key, "count": monthly_counts[m_key]} for m_key in sorted(monthly_counts.keys())
    ]
    daily_timeline = [
        {
            "date": d_key,
            "count": daily_counts[d_key],
            "by_sender": dict(daily_by_sender[d_key]),
        }
        for d_key in sorted(daily_counts.keys())
    ]

    return TimeAnalysisReport(
        chat_id=chat_id,
        timezone_offset_minutes=tz_offset_minutes,
        periods=period_stats,
        hourly_distribution=hourly_dist,
        weekday_distribution=weekday_dist,
        heatmap_7x24=heatmap,
        monthly_distribution=monthly_dist,
        daily_timeline=daily_timeline,
    )
