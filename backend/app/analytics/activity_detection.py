from __future__ import annotations

import re
from collections import defaultdict
from typing import Any, Dict, List

import numpy as np

from app.analytics.time_analysis import classify_period
from app.core.config import BrightMomentsConfig, TimeAnalysisConfig
from app.models.message import NormalizedMessage
from app.normalizer.text_normalizer import TextNormalizer


REPEATED_CHAR_RE = re.compile(r"(.)\1{3,}", re.IGNORECASE)


def detect_activity_anomalies(
    messages: List[NormalizedMessage],
    config: BrightMomentsConfig,
    time_cfg: TimeAnalysisConfig | None = None,
) -> List[Dict[str, Any]]:
    """
    Detect expressive activity anomalies in linear/near-linear time:
    1. Activity bursts in time windows compared against comparable time-of-day periods (Z-score + median).
    2. Conversation rekindling after a long silence pause.
    3. Fast alternating reply streaks.
    4. Unusually long messages (Z-score on character length).
    5. Expressive punctuation / CAPS / emoji / elongated character bursts.
    """
    user_msgs = sorted(
        [m for m in messages if m.message_type == "message"],
        key=lambda m: (m.timestamp_unix, m.seq or 0),
    )
    if len(user_msgs) < 4:
        return []

    t_cfg = time_cfg or TimeAnalysisConfig()
    events: List[Dict[str, Any]] = []

    # 1. Comparable time-of-day window burst detection
    win_sec = config.window_minutes * 60
    buckets: Dict[int, List[NormalizedMessage]] = defaultdict(list)
    for m in user_msgs:
        b_id = m.timestamp_unix // win_sec
        buckets[b_id].append(m)

    period_counts: Dict[str, List[int]] = defaultdict(list)
    bucket_period: Dict[int, str] = {}
    for b_id, b_msgs in buckets.items():
        pkey = classify_period(b_msgs[0].local_hour, t_cfg.periods)
        bucket_period[b_id] = pkey
        period_counts[pkey].append(len(b_msgs))

    period_stats: Dict[str, tuple[float, float, float]] = {}
    for pkey, counts in period_counts.items():
        arr = np.array(counts, dtype=float)
        mean_v = float(np.mean(arr))
        std_v = float(np.std(arr))
        med_v = float(np.median(arr))
        period_stats[pkey] = (mean_v, std_v, med_v)

    for b_id, b_msgs in buckets.items():
        cnt = len(b_msgs)
        if cnt < 5:
            continue
        pkey = bucket_period[b_id]
        mean_v, std_v, med_v = period_stats[pkey]
        if len(period_counts[pkey]) < 3:
            continue
        z = (cnt - mean_v) / max(std_v, 1.0)
        if z >= config.z_score_threshold and cnt >= max(6, med_v * 2.0):
            norm_score = min(1.0, z / (config.z_score_threshold * 2.0))
            events.append(
                {
                    "signal_type": "activity_spike",
                    "label": "Всплеск интенсивности (Z-score)",
                    "title": f"Всплеск активности ({cnt} сообщ. за {config.window_minutes} мин)",
                    "category": "Activity Spike",
                    "start_ts": b_msgs[0].timestamp_unix,
                    "end_ts": b_msgs[-1].timestamp_unix,
                    "messages": b_msgs,
                    "keywords": [],
                    "raw_value": round(z, 2),
                    "normalized_score": round(norm_score, 3),
                    "reason": (
                        f"{cnt} сообщений за {config.window_minutes} мин — отклонение Z={z:.2f} "
                        f"относительно сопоставимого времени суток «{pkey}» (среднее {mean_v:.1f}, медиана {med_v:.1f})."
                    ),
                }
            )

    # 2. Rekindle after long pause
    pause_sec = config.pause_rekindle_hours * 3600
    for idx in range(1, len(user_msgs)):
        prev_m = user_msgs[idx - 1]
        curr_m = user_msgs[idx]
        gap = curr_m.timestamp_unix - prev_m.timestamp_unix
        if gap >= pause_sec:
            # Check if at least 2 messages follow within 2 hours to confirm real rekindle
            tail = [curr_m]
            for j in range(idx + 1, min(len(user_msgs), idx + 8)):
                if user_msgs[j].timestamp_unix - curr_m.timestamp_unix <= 7200:
                    tail.append(user_msgs[j])
                else:
                    break
            if len(tail) >= 2:
                gap_hours = gap / 3600.0
                norm_score = min(1.0, gap_hours / (config.pause_rekindle_hours * 4.0))
                events.append(
                    {
                        "signal_type": "rekindle_after_pause",
                        "label": "Возобновление после паузы",
                        "title": f"Возобновление общения после паузы ({gap_hours / 24:.1f} дн.)",
                        "category": "Rekindle",
                        "start_ts": tail[0].timestamp_unix,
                        "end_ts": tail[-1].timestamp_unix,
                        "messages": tail,
                        "keywords": [],
                        "raw_value": round(gap_hours, 1),
                        "normalized_score": round(max(0.35, norm_score), 3),
                        "reason": (
                            f"Общение возобновилось после паузы {gap_hours:.1f} ч "
                            f"({gap_hours / 24:.1f} дн.), начавшись с сообщения {curr_m.sender_name}."
                        ),
                    }
                )

    # 3. Fast alternating reply streaks
    streak: List[NormalizedMessage] = [user_msgs[0]]
    for curr in user_msgs[1:]:
        prev = streak[-1]
        delta = curr.timestamp_unix - prev.timestamp_unix
        if delta <= config.fast_reply_threshold_sec and curr.sender_id != prev.sender_id:
            streak.append(curr)
        else:
            if len(streak) >= config.min_fast_reply_streak:
                norm_score = min(1.0, len(streak) / (config.min_fast_reply_streak * 2.2))
                events.append(
                    {
                        "signal_type": "fast_replies",
                        "label": "Серия быстрых ответов",
                        "title": f"Блиц-диалог ({len(streak)} быстрых реплик)",
                        "category": "Fast Exchange",
                        "start_ts": streak[0].timestamp_unix,
                        "end_ts": streak[-1].timestamp_unix,
                        "messages": list(streak),
                        "keywords": [],
                        "raw_value": float(len(streak)),
                        "normalized_score": round(norm_score, 3),
                        "reason": (
                            f"Серия из {len(streak)} чередующихся ответов с интервалом "
                            f"≤ {config.fast_reply_threshold_sec} сек."
                        ),
                    }
                )
            streak = [curr]
    if len(streak) >= config.min_fast_reply_streak:
        norm_score = min(1.0, len(streak) / (config.min_fast_reply_streak * 2.2))
        events.append(
            {
                "signal_type": "fast_replies",
                "label": "Серия быстрых ответов",
                "title": f"Блиц-диалог ({len(streak)} быстрых реплик)",
                "category": "Fast Exchange",
                "start_ts": streak[0].timestamp_unix,
                "end_ts": streak[-1].timestamp_unix,
                "messages": list(streak),
                "keywords": [],
                "raw_value": float(len(streak)),
                "normalized_score": round(norm_score, 3),
                "reason": (
                    f"Серия из {len(streak)} чередующихся ответов с интервалом "
                    f"≤ {config.fast_reply_threshold_sec} сек."
                ),
            }
        )

    # 4. Unusually long messages & 5. Expressive punctuation / CAPS / emoji
    text_msgs = [m for m in user_msgs if m.has_text]
    if len(text_msgs) >= 5:
        lengths = np.array([m.char_count for m in text_msgs], dtype=float)
        mean_len = float(np.mean(lengths))
        std_len = float(np.std(lengths))

        for m in text_msgs:
            z_len = (m.char_count - mean_len) / max(std_len, 25.0)
            if m.char_count >= config.min_long_message_chars and z_len >= config.long_message_z_threshold:
                norm_score = min(1.0, z_len / (config.long_message_z_threshold * 2.0))
                events.append(
                    {
                        "signal_type": "long_message",
                        "label": "Необычно длинное сообщение",
                        "title": f"Развёрнутое сообщение от {m.sender_name} ({m.char_count} симв.)",
                        "category": "Long Message",
                        "start_ts": m.timestamp_unix,
                        "end_ts": m.timestamp_unix,
                        "messages": [m],
                        "keywords": [],
                        "raw_value": round(z_len, 2),
                        "normalized_score": round(norm_score, 3),
                        "reason": (
                            f"Длина {m.char_count} симв. (Z={z_len:.2f} при среднем {mean_len:.0f} симв.)."
                        ),
                    }
                )

            # Expressive punctuation, CAPS, emojis, repeated chars
            emojis_cnt = len(TextNormalizer.extract_emojis(m.text))
            excl_cnt = m.text.count("!")
            alpha_chars = [ch for ch in m.text if ch.isalpha()]
            caps_cnt = sum(1 for ch in alpha_chars if ch.isupper())
            caps_ratio = (caps_cnt / len(alpha_chars)) if len(alpha_chars) >= config.min_caps_length else 0.0
            has_elongated = bool(REPEATED_CHAR_RE.search(m.text))

            expr_triggers: List[str] = []
            expr_strength = 0.0
            if emojis_cnt >= config.min_emoji_burst:
                expr_triggers.append(f"{emojis_cnt} эмодзи")
                expr_strength += min(0.5, emojis_cnt / (config.min_emoji_burst * 2.0))
            if excl_cnt >= config.min_exclamation_burst:
                expr_triggers.append(f"{excl_cnt} «!»")
                expr_strength += min(0.5, excl_cnt / (config.min_exclamation_burst * 2.0))
            if caps_ratio >= config.caps_ratio_threshold:
                expr_triggers.append(f"CAPS {int(caps_ratio * 100)}%")
                expr_strength += 0.45
            if has_elongated and (emojis_cnt >= 2 or excl_cnt >= 2 or len(m.text) >= 12):
                expr_triggers.append("растянутые символы")
                expr_strength += 0.25

            if expr_triggers and expr_strength >= 0.4:
                events.append(
                    {
                        "signal_type": "expressive_punctuation",
                        "label": "Экспрессивное оформление",
                        "title": f"Экспрессия от {m.sender_name}",
                        "category": "Expressive",
                        "start_ts": m.timestamp_unix,
                        "end_ts": m.timestamp_unix,
                        "messages": [m],
                        "keywords": expr_triggers,
                        "raw_value": round(expr_strength, 2),
                        "normalized_score": round(min(1.0, expr_strength), 3),
                        "reason": f"Обнаружены маркеры экспрессии: {', '.join(expr_triggers)}.",
                    }
                )

    return events
