from __future__ import annotations

from datetime import datetime, timezone

from app.analytics.activity_detection import detect_activity_anomalies
from app.analytics.highlights import compute_bright_moments
from app.analytics.sentiment import detect_sentiment_peaks, score_message_sentiment
from app.analytics.tfidf_analyzer import analyze_tfidf_and_phrases
from app.core.config import BrightMomentsConfig
from app.models.message import NormalizedMessage


def _msg(
    seq: int,
    sender: str,
    ts_unix: int,
    text: str,
) -> NormalizedMessage:
    dt = datetime.fromtimestamp(ts_unix, tz=timezone.utc)
    return NormalizedMessage(
        id=f"c1:{seq}",
        source_message_id=str(seq),
        chat_id="c1",
        message_type="message",
        sender_id=f"u_{sender}",
        sender_name=sender,
        timestamp=dt,
        timestamp_unix=ts_unix,
        local_date=dt.strftime("%Y-%m-%d"),
        local_hour=dt.hour,
        local_weekday=dt.weekday(),
        text=text,
        has_text=bool(text.strip()),
        char_count=len(text.strip()),
        word_count=len(text.split()),
        seq=seq,
    )


def test_tfidf_and_recurring_phrases():
    base = 1704067200  # 2024-01-01 00:00 UTC
    msgs = []
    seq = 1
    # Week 1: normal topic + shared recurring phrase "кофе утром"
    for day in range(5):
        ts = base + day * 86400 + 36000
        msgs.append(_msg(seq, "Alice", ts, "Пью кофе утром и иду работать над проектом"))
        seq += 1
        msgs.append(_msg(seq, "Bob", ts + 60, "Я тоже люблю кофе утром перед работой"))
        seq += 1

    # Week 3: distinct topic "нейросеть космос телескоп"
    w3 = base + 14 * 86400 + 36000
    for i in range(6):
        msgs.append(_msg(seq, "Alice", w3 + i * 120, "Телескоп сфотографировал космос и галактику сегодня!"))
        seq += 1

    cfg = BrightMomentsConfig(tfidf_grouping="week")
    periods, events, recurring = analyze_tfidf_and_phrases("c1", msgs, cfg)

    assert len(periods) >= 2
    assert any(r.phrase == "кофе утром" and r.scope == "shared_both" for r in recurring)
    # Week 3 should surface telescope/cosmos terms
    w3_terms = " ".join(t["term"] for p in periods[-1:] for t in p["terms"])
    assert "телескоп" in w3_terms or "космос" in w3_terms


def test_activity_spike_fast_replies_rekindle_and_long_message():
    base = 1704067200  # 2024-01-01 00:00 UTC
    msgs = []
    seq = 1
    # Establish baseline: 2 messages per 30-min evening window across 5 days
    for d in range(5):
        t = base + d * 86400 + 19 * 3600
        msgs.append(_msg(seq, "Alice", t, "Как прошёл день?"))
        seq += 1
        msgs.append(_msg(seq, "Bob", t + 300, "Спокойно, всё хорошо."))
        seq += 1

    # Day 10 (after 5-day pause = 120h >= 72h): Rekindle + 12 rapid alternating messages in 2 minutes!
    spike_t = base + 10 * 86400 + 19 * 3600
    for i in range(12):
        sender = "Alice" if i % 2 == 0 else "Bob"
        msgs.append(_msg(seq, sender, spike_t + i * 8, f"УРА!!! Супер новость #{i} 🔥🎉🥳"))
        seq += 1

    # Also add an unusually long message
    long_text = "Очень подробная история про поездку, " * 25
    msgs.append(_msg(seq, "Alice", spike_t + 500, long_text))

    cfg = BrightMomentsConfig(z_score_threshold=1.8, pause_rekindle_hours=72, min_fast_reply_streak=6)
    anomalies = detect_activity_anomalies(msgs, cfg)
    signal_types = {a["signal_type"] for a in anomalies}

    assert "activity_spike" in signal_types
    assert "rekindle_after_pause" in signal_types
    assert "fast_replies" in signal_types
    assert "long_message" in signal_types


def test_sentiment_negation_and_categories():
    pos, _, _ = score_message_sentiment("Это просто супер, я очень счастлив и рад!")
    neg_by_negation, _, _ = score_message_sentiment("Это не хорошо и совсем не круто, ужасно")
    _, humor, _ = score_message_sentiment("Ахахахах ржу не могу 😂😂😂")

    assert pos > 0.4
    assert neg_by_negation < 0.0
    assert humor > 0.6

    base = 1704067200
    msgs = [
        _msg(i, "Alice" if i % 2 == 0 else "Bob", base + i * 20, "Ура! Поздравляю, это супер успех и восторг!!!")
        for i in range(1, 9)
    ]
    cfg = BrightMomentsConfig(sentiment_window_messages=6, sentiment_threshold=0.3)
    peaks = detect_sentiment_peaks(msgs, cfg)
    assert len(peaks) >= 1
    assert peaks[0]["emotional_category"] in ("Excitement", "Positive Peak")


def test_bright_moments_merging_dedup_and_context():
    base = 1704067200
    msgs = []
    seq = 1
    # Quiet baseline
    for d in range(4):
        t = base + d * 86400 + 19 * 3600
        msgs.append(_msg(seq, "Alice", t, "Обычное сообщение"))
        seq += 1
        msgs.append(_msg(seq, "Bob", t + 120, "Да, спокойно"))
        seq += 1

    # Context before + overlapping spike + fast replies + excitement + rekindle
    t_event = base + 8 * 86400 + 19 * 3600
    for i in range(10):
        sender = "Alice" if i % 2 == 0 else "Bob"
        msgs.append(
            _msg(seq, sender, t_event + i * 10, "УРА!! Победа!! Супер круто, поздравляю 🎉🔥🥳")
        )
        seq += 1

    # Context after
    msgs.append(_msg(seq, "Alice", t_event + 3600, "Фух, выдыхаем"))

    cfg = BrightMomentsConfig(z_score_threshold=1.5, context_window_messages=3)
    report = compute_bright_moments("c1", msgs, cfg)

    assert report.total_detected >= 1
    top = report.moments[0]
    assert top.score > 0
    assert len(top.triggered_metrics) >= 2  # merged multiple overlapping signals!
    # Ensure no duplicate signal types in merged card
    stypes = [m.signal_type for m in top.triggered_metrics]
    assert len(stypes) == len(set(stypes))
    assert len(top.context_before) > 0
    assert len(top.context_after) > 0
    assert "Score" in top.score_explanation
