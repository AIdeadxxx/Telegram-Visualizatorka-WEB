from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

from app.analytics.sessions import compute_sessions
from app.analytics.statistics import compute_statistics
from app.analytics.streaks import compute_streaks
from app.analytics.text_analysis import compute_text_analysis
from app.analytics.time_analysis import compute_time_analysis
from app.core.config import AnalyzerConfig
from app.database.repository import ChatRepository
from app.normalizer.message_normalizer import MessageNormalizer
from app.parser.base import ChatParserError
from app.parser.telegram_json import TelegramDesktopJsonParser


def _ts(iso: str) -> str:
    dt = datetime.fromisoformat(iso).replace(tzinfo=timezone.utc)
    return str(int(dt.timestamp()))


def _build_synthetic_export() -> dict:
    # UTC timestamps; tests pass tz_offset_minutes=0 for deterministic hour/date assertions.
    messages = [
        # Day 1: 2024-12-31 (crosses year/month boundary later)
        {
            "id": 1,
            "type": "service",
            "date": "2024-12-31T08:00:00",
            "date_unixtime": _ts("2024-12-31T08:00:00"),
            "actor": "Alice",
            "actor_id": "user1",
            "action": "pin_message",
            "text": "",
        },
        {
            "id": 2,
            "type": "message",
            "date": "2024-12-31T09:00:00",
            "date_unixtime": _ts("2024-12-31T09:00:00"),
            "from": "Alice",
            "from_id": "user1",
            "text": "Привет! С новым роком, друзі 🚀",
        },
        # Identical timestamp as id=2, should keep order and be in same session
        {
            "id": 3,
            "type": "message",
            "date": "2024-12-31T09:00:00",
            "date_unixtime": _ts("2024-12-31T09:00:00"),
            "from": "Bob",
            "from_id": "user2",
            "text": "Дякую! Приветы всем в чате 🎉",
            "reply_to_message_id": 2,
        },
        # Photo without caption -> counts as user message & media, NOT as text message
        {
            "id": 4,
            "type": "message",
            "date": "2024-12-31T09:10:00",
            "date_unixtime": _ts("2024-12-31T09:10:00"),
            "from": "Alice",
            "from_id": "user1",
            "photo": "(File not included)",
            "text": "",
        },
        # Empty message (e.g., unsupported/blank)
        {
            "id": 5,
            "type": "message",
            "date": "2024-12-31T09:15:00",
            "date_unixtime": _ts("2024-12-31T09:15:00"),
            "from": "Alice",
            "from_id": "user1",
            "text": "",
        },
        # Crossing midnight into 2025-01-01 00:30 (Night period, 15h15m after 09:15 -> new session)
        {
            "id": 6,
            "type": "message",
            "date": "2025-01-01T00:30:00",
            "date_unixtime": _ts("2025-01-01T00:30:00"),
            "from": "Bob",
            "from_id": "user2",
            "text": [{"type": "plain", "text": "З Новим роком! "}, {"type": "link", "text": "https://example.com"}],
        },
        # 2025-01-01 01:00 -> same night session (duration = 1800 sec = 30 min)
        {
            "id": 7,
            "type": "message",
            "date": "2025-01-01T01:00:00",
            "date_unixtime": _ts("2025-01-01T01:00:00"),
            "from": "Alice",
            "from_id": "user1",
            "media_type": "voice_message",
            "text": "",
        },
        # Day 2 (2025-01-02): ONLY Alice writes (shared_any continues, joint_all breaks!)
        {
            "id": 8,
            "type": "message",
            "date": "2025-01-02T14:00:00",
            "date_unixtime": _ts("2025-01-02T14:00:00"),
            "from": "Alice",
            "from_id": "user1",
            "text": "Добрий день, як справи сьогодні?",
        },
        # Day 3 (2025-01-03): ONLY service message -> NOT an active day!
        {
            "id": 9,
            "type": "service",
            "date": "2025-01-03T12:00:00",
            "date_unixtime": _ts("2025-01-03T12:00:00"),
            "actor": "Alice",
            "actor_id": "user1",
            "action": "edit_group_title",
            "text": "",
        },
        # Day 5 (2025-01-05): Gap of 2 days (Jan 3, Jan 4) for shared_any; 3 days (Jan 2, 3, 4) for joint_all
        {
            "id": 10,
            "type": "message",
            "date": "2025-01-05T19:00:00",
            "date_unixtime": _ts("2025-01-05T19:00:00"),
            "from": "Alice",
            "from_id": "user1",
            "text": "Понедельник скоро, планируем задачи и задачи.",
        },
        {
            "id": 11,
            "type": "message",
            "date": "2025-01-05T19:05:00",
            "date_unixtime": _ts("2025-01-05T19:05:00"),
            "from": "Bob",
            "from_id": "user2",
            "text": "Так, погоджуюсь, задачі важливі!",
            "forwarded_from": "Channel X",
        },
    ]
    return {
        "name": "Alice & Bob",
        "type": "personal_chat",
        "id": 999111,
        "messages": messages,
    }


def test_parse_normalize_statistics_and_attachments():
    parser = TelegramDesktopJsonParser()
    payload = json.dumps(_build_synthetic_export()).encode("utf-8")
    raw = parser.parse_files([("result.json", payload)])

    normalizer = MessageNormalizer()
    msgs, warnings = normalizer.normalize(raw, tz_offset_minutes=0)
    assert len(warnings) == 0
    assert len(msgs) == 11

    stats = compute_statistics(raw.chat_id, msgs)
    # 9 user messages (ids 2,3,4,5,6,7,8,10,11) and 2 service messages (ids 1,9)
    assert stats.total_user_messages == 9
    assert stats.total_service_messages == 2
    # Attachments/empty without text: ids 4 (photo), 5 (empty), 7 (voice) -> 3 non-text, 6 text
    assert stats.total_text_messages == 6
    assert stats.total_media_only_messages == 3

    # Alice sent ids 2, 4, 5, 7, 8, 10 -> 6 messages; Bob sent ids 3, 6, 11 -> 3 messages
    alice = next(p for p in stats.participants if p.sender_name == "Alice")
    bob = next(p for p in stats.participants if p.sender_name == "Bob")
    assert alice.message_count == 6
    assert bob.message_count == 3
    assert alice.percentage == pytest.approx(66.67, abs=0.05)
    assert bob.percentage == pytest.approx(33.33, abs=0.05)
    assert stats.comparison.message_diff == 3
    assert alice.media_only_count == 3
    assert alice.text_message_count == 3
    assert bob.forwarded_count == 1
    assert bob.reply_count == 1
    # Active days: Dec 31, Jan 1, Jan 2, Jan 5 = 4 (Jan 3 service-only excluded!)
    assert stats.active_days == 4


def test_sessions_calculation():
    parser = TelegramDesktopJsonParser()
    raw = parser.parse_files([("result.json", json.dumps(_build_synthetic_export()).encode("utf-8"))])
    msgs, _ = MessageNormalizer().normalize(raw, tz_offset_minutes=0)

    rep = compute_sessions(raw.chat_id, msgs, gap_hours=4.0)
    # 4 sessions:
    # S1: 2024-12-31 09:00 -> 09:15 (900s, 4 msgs)
    # S2: 2025-01-01 00:30 -> 01:00 (1800s, 2 msgs)
    # S3: 2025-01-02 14:00 -> 14:00 (0s, 1 msg)
    # S4: 2025-01-05 19:00 -> 19:05 (300s, 2 msgs)
    assert rep.total_sessions == 4
    assert rep.longest_session is not None
    assert rep.longest_session.duration_seconds == 1800
    assert rep.shortest_session is not None
    assert rep.shortest_session.duration_seconds == 0
    assert rep.avg_duration_seconds == pytest.approx((900 + 1800 + 0 + 300) / 4, abs=0.01)
    assert rep.median_duration_seconds == pytest.approx(600.0, abs=0.01)


def test_time_analysis_periods_and_tz():
    parser = TelegramDesktopJsonParser()
    raw = parser.parse_files([("result.json", json.dumps(_build_synthetic_export()).encode("utf-8"))])
    msgs, _ = MessageNormalizer().normalize(raw, tz_offset_minutes=0)
    cfg = AnalyzerConfig()

    rep = compute_time_analysis(
        raw.chat_id,
        msgs,
        periods_cfg=cfg.time_analysis.periods,
        session_gap_hours=4.0,
        tz_offset_minutes=0,
    )
    periods = {p.key: p for p in rep.periods}
    # Morning (06-11): ids 2,3,4,5 = 4 msgs
    # Day (12-17): id 8 = 1 msg
    # Evening (18-23): ids 10,11 = 2 msgs
    # Night (00-05): ids 6,7 = 2 msgs
    assert periods["morning"].message_count == 4
    assert periods["day"].message_count == 1
    assert periods["evening"].message_count == 2
    assert periods["night"].message_count == 2
    assert sum(sum(row) for row in rep.heatmap_7x24) == 9
    assert len(rep.monthly_distribution) == 2

    # Shift timezone by +120 minutes -> Jan 1 00:30 UTC becomes 02:30 (still night),
    # Dec 31 09:00..09:15 (4 msgs) becomes 11:00..11:15 (still morning), Jan 5 19:00 becomes 21:00 (evening)
    rep_tz = compute_time_analysis(
        raw.chat_id,
        msgs,
        periods_cfg=cfg.time_analysis.periods,
        session_gap_hours=4.0,
        tz_offset_minutes=120,
    )
    assert rep_tz.hourly_distribution[11]["count"] == 4


def test_streaks_shared_vs_joint():
    parser = TelegramDesktopJsonParser()
    raw = parser.parse_files([("result.json", json.dumps(_build_synthetic_export()).encode("utf-8"))])
    msgs, _ = MessageNormalizer().normalize(raw, tz_offset_minutes=0)

    streaks = compute_streaks(raw.chat_id, msgs, tz_offset_minutes=0)
    # shared_any active dates: Dec 31, Jan 1, Jan 2 (3 days), break (Jan 3, Jan 4 = 2 days), Jan 5 (1 day)
    assert streaks.shared_any.active_days == 4
    assert streaks.shared_any.max_streak == 3
    assert streaks.shared_any.current_streak == 1
    assert streaks.shared_any.longest_break_days == 2

    # joint_all active dates: Dec 31, Jan 1 (2 days), break (Jan 2, Jan 3, Jan 4 = 3 days), Jan 5 (1 day)
    assert streaks.joint_all.active_days == 3
    assert streaks.joint_all.max_streak == 2
    assert streaks.joint_all.current_streak == 1
    assert streaks.joint_all.longest_break_days == 3


def test_text_analysis_ru_uk_and_modes():
    parser = TelegramDesktopJsonParser()
    raw = parser.parse_files([("result.json", json.dumps(_build_synthetic_export()).encode("utf-8"))])
    msgs, _ = MessageNormalizer().normalize(raw, tz_offset_minutes=0)
    cfg = AnalyzerConfig()

    rep_norm = compute_text_analysis(raw.chat_id, msgs, cfg.text_analysis, mode="normalized")
    rep_raw = compute_text_analysis(raw.chat_id, msgs, cfg.text_analysis, mode="raw")
    assert rep_norm.mode == "normalized"
    assert rep_raw.mode == "raw"
    # URL https://example.com must be stripped
    all_terms = {w.term for w in rep_raw.top_words}
    assert "https" not in all_terms
    assert "example" not in all_terms
    emojis = {e.term for e in rep_norm.top_emojis}
    assert "🚀" in emojis and "🎉" in emojis


def test_multifile_import_dedup_and_invalid_json(tmp_path: Path):
    export_a = _build_synthetic_export()
    part1 = dict(export_a, messages=export_a["messages"][:6])
    part2 = dict(export_a, messages=export_a["messages"][4:])  # overlaps id 5 & 6

    parser = TelegramDesktopJsonParser()
    merged = parser.parse_files([
        ("part1.json", json.dumps(part1).encode("utf-8")),
        ("part2.json", json.dumps(part2).encode("utf-8")),
    ])
    assert len(merged.messages) == 11

    with pytest.raises(ChatParserError):
        parser.parse_files([("broken.json", b"{not valid json")])

    # Corrupted timestamp warning without crash
    bad_ts_export = {
        "name": "Bad TS",
        "type": "personal_chat",
        "id": 55,
        "messages": [
            {"id": 1, "type": "message", "from": "A", "text": "missing ts"},
            {"id": 2, "type": "message", "from": "A", "date_unixtime": "1700000000", "text": "ok"},
        ],
    }
    raw_bad = parser.parse_files([("bad.json", json.dumps(bad_ts_export).encode("utf-8"))])
    msgs, warnings = MessageNormalizer().normalize(raw_bad)
    assert len(msgs) == 1
    assert len(warnings) == 1

    # SQLite repository persistence, search, jump, delete
    db_file = tmp_path / "test.db"
    repo = ChatRepository(db_path=db_file)
    msgs_full, _ = MessageNormalizer().normalize(merged, tz_offset_minutes=0)
    meta = repo.save_chat_and_messages(
        chat_id=merged.chat_id,
        name=merged.chat_name,
        chat_type=merged.chat_type,
        source_format=merged.source_format,
        messages=msgs_full,
        warnings=[],
        file_hash="abc123",
    )
    assert meta.total_messages == 9
    res = repo.query_messages(merged.chat_id, q="задач", limit=10)
    assert res["total"] == 2
    jump = repo.query_messages(merged.chat_id, around_source_id="6", limit=6)
    assert jump["highlight_seq"] is not None
    assert repo.delete_chat(merged.chat_id) is True
    assert repo.list_chats() == []
