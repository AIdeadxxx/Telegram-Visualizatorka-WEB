from __future__ import annotations

import time
from datetime import datetime, timezone

from app.analytics.highlights import compute_bright_moments
from app.analytics.sessions import compute_sessions
from app.analytics.statistics import compute_statistics
from app.analytics.streaks import compute_streaks
from app.analytics.time_analysis import compute_time_analysis
from app.core.config import AnalyzerConfig
from app.models.message import NormalizedMessage


def test_large_archive_20k_messages_performance():
    base = 1700000000
    msgs = []
    for i in range(20000):
        ts = base + i * 90  # ~21 days of messages
        dt = datetime.fromtimestamp(ts, tz=timezone.utc)
        sender = "Alice" if i % 2 == 0 else "Bob"
        text = f"Сообщение номер {i} про разработку и тестирование системы"
        msgs.append(
            NormalizedMessage(
                id=f"big:{i}",
                source_message_id=str(i),
                chat_id="big",
                message_type="message",
                sender_id=f"u_{sender}",
                sender_name=sender,
                timestamp=dt,
                timestamp_unix=ts,
                local_date=dt.strftime("%Y-%m-%d"),
                local_hour=dt.hour,
                local_weekday=dt.weekday(),
                text=text,
                has_text=True,
                char_count=len(text),
                word_count=7,
                seq=i,
            )
        )

    cfg = AnalyzerConfig()
    t0 = time.perf_counter()
    stats = compute_statistics("big", msgs)
    sessions = compute_sessions("big", msgs, gap_hours=4.0)
    time_rep = compute_time_analysis("big", msgs, cfg.time_analysis.periods)
    streaks = compute_streaks("big", msgs)
    bm = compute_bright_moments("big", msgs, cfg.bright_moments)
    elapsed = time.perf_counter() - t0

    assert stats.total_user_messages == 20000
    assert sessions.total_sessions >= 1
    assert sum(sum(r) for r in time_rep.heatmap_7x24) == 20000
    assert streaks.joint_all.active_days >= 20
    assert bm.chat_id == "big"
    # Ensure 20k messages process rapidly (< 10s even on cold start)
    assert elapsed < 10.0
