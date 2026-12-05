from __future__ import annotations

import hashlib
from typing import Any, Dict, List, Optional, Set

from app.analytics.activity_detection import detect_activity_anomalies
from app.analytics.sentiment import detect_sentiment_peaks
from app.analytics.tfidf_analyzer import analyze_tfidf_and_phrases
from app.core.config import BrightMomentsConfig, TimeAnalysisConfig
from app.models.analytics import (
    BrightMomentItem,
    BrightMomentsReport,
    ContextMessageItem,
    SignalContribution,
)
from app.models.message import NormalizedMessage


def _to_context_item(msg: NormalizedMessage, is_event: bool) -> ContextMessageItem:
    return ContextMessageItem(
        seq=msg.seq if msg.seq is not None else 0,
        source_message_id=msg.source_message_id,
        sender_id=msg.sender_id,
        sender_name=msg.sender_name,
        timestamp_iso=msg.timestamp.isoformat(),
        text=msg.text,
        media_type=msg.media_type,
        is_event_message=is_event,
    )


def _events_overlap(a: Dict[str, Any], b: Dict[str, Any], overlap_sec: int) -> bool:
    return not (a["end_ts"] + overlap_sec < b["start_ts"] or b["end_ts"] + overlap_sec < a["start_ts"])


def compute_bright_moments(
    chat_id: str,
    messages: List[NormalizedMessage],
    config: BrightMomentsConfig,
    time_cfg: Optional[TimeAnalysisConfig] = None,
) -> BrightMomentsReport:
    """
    Run TF-IDF, activity anomaly detection, and sentiment peak detection,
    then merge overlapping signals into deduplicated BrightMoment cards with
    correlation-dampened Score (0..100) and before/after message context.
    """
    user_msgs = sorted(
        [m for m in messages if m.message_type == "message"],
        key=lambda m: (m.timestamp_unix, m.seq or 0),
    )

    if not user_msgs:
        return BrightMomentsReport(
            chat_id=chat_id,
            total_detected=0,
            tfidf_grouping=config.tfidf_grouping,
            moments=[],
            tfidf_periods=[],
            recurring_phrases=[],
        )

    # Index positions by message ID for O(1) context extraction
    msg_index_map: Dict[str, int] = {m.id: i for i, m in enumerate(user_msgs)}

    tfidf_periods, tfidf_events, recurring_phrases = analyze_tfidf_and_phrases(
        chat_id, user_msgs, config
    )
    activity_events = detect_activity_anomalies(user_msgs, config, time_cfg=time_cfg)
    sentiment_events = detect_sentiment_peaks(user_msgs, config)

    all_candidates = activity_events + sentiment_events + tfidf_events
    all_candidates.sort(key=lambda e: (e["start_ts"], e["end_ts"]))

    overlap_sec = config.merge_overlap_minutes * 60
    clusters: List[List[Dict[str, Any]]] = []

    for ev in all_candidates:
        placed = False
        for cluster in clusters:
            # Check overlap against cluster bounding interval
            c_start = min(item["start_ts"] for item in cluster)
            c_end = max(item["end_ts"] for item in cluster)
            if not (ev["end_ts"] + overlap_sec < c_start or c_end + overlap_sec < ev["start_ts"]):
                cluster.append(ev)
                placed = True
                break
        if not placed:
            clusters.append([ev])

    weights_map = config.signal_weights.model_dump()
    max_possible_weight = max(1.0, sum(sorted(weights_map.values(), reverse=True)[:3]))

    moments: List[BrightMomentItem] = []

    for cluster in clusters:
        # Deduplicate signals by signal_type (keep strongest occurrence per signal type)
        best_by_type: Dict[str, Dict[str, Any]] = {}
        merged_msgs_map: Dict[str, NormalizedMessage] = {}
        keywords: List[str] = []
        seen_kw: Set[str] = set()
        emotional_cat: Optional[str] = None

        for ev in cluster:
            stype = ev["signal_type"]
            if stype not in best_by_type or ev["normalized_score"] > best_by_type[stype]["normalized_score"]:
                best_by_type[stype] = ev
            if ev.get("emotional_category") and emotional_cat is None:
                emotional_cat = ev["emotional_category"]
            for m in ev["messages"]:
                merged_msgs_map[m.id] = m
            for kw in ev.get("keywords", []):
                if kw not in seen_kw:
                    seen_kw.add(kw)
                    keywords.append(kw)

        unique_signals = list(best_by_type.values())
        # Compute weighted & correlation-dampened score
        contributions: List[SignalContribution] = []
        weighted_parts = []
        for ev in unique_signals:
            w = float(weights_map.get(ev["signal_type"], 0.7))
            ns = float(ev["normalized_score"])
            weighted_parts.append((w * ns, ev, w, ns))

        weighted_parts.sort(key=lambda x: x[0], reverse=True)
        damp = config.correlation_dampening
        raw_total = 0.0
        for rank, (part_val, ev, w, ns) in enumerate(weighted_parts):
            factor = damp ** rank
            raw_total += part_val * factor
            contributions.append(
                SignalContribution(
                    signal_type=ev["signal_type"],
                    label=ev["label"],
                    raw_value=float(ev["raw_value"]),
                    normalized_score=round(ns, 3),
                    weight=w,
                    explanation=ev["reason"],
                )
            )

        # Normalize into 0..100 technical expressiveness score
        score_100 = round(min(100.0, (raw_total / (max_possible_weight * 0.55)) * 100.0), 1)

        cluster_msgs = sorted(
            merged_msgs_map.values(),
            key=lambda m: (m.timestamp_unix, m.seq or 0),
        )
        if not cluster_msgs:
            continue

        start_ts = cluster_msgs[0].timestamp_unix
        end_ts = cluster_msgs[-1].timestamp_unix
        start_iso = cluster_msgs[0].timestamp.isoformat()
        end_iso = cluster_msgs[-1].timestamp.isoformat()
        participants = sorted({m.sender_name for m in cluster_msgs})

        # Determine primary title & category
        primary_ev = weighted_parts[0][1]
        if len(unique_signals) > 1:
            category = "Composite Highlight"
            title = f"{primary_ev['title']} (+{len(unique_signals) - 1} сигнал.)"
        else:
            category = primary_ev["category"]
            title = primary_ev["title"]

        reason = " ".join(c.explanation for c in contributions)
        score_expl = (
            f"Итоговый Score {score_100}/100 рассчитан из {len(contributions)} уникальных сигналов "
            f"с коэффициентом демпфирования корреляции γ={damp}."
        )

        # Extract context before & after
        first_idx = msg_index_map.get(cluster_msgs[0].id, 0)
        last_idx = msg_index_map.get(cluster_msgs[-1].id, first_idx)
        ctx_n = config.context_window_messages

        before_slice = user_msgs[max(0, first_idx - ctx_n) : first_idx]
        after_slice = user_msgs[last_idx + 1 : min(len(user_msgs), last_idx + 1 + ctx_n)]

        anchor_msg = cluster_msgs[0]
        uid_seed = f"{chat_id}:{start_ts}:{end_ts}:{category}"
        moment_id = hashlib.sha1(uid_seed.encode("utf-8")).hexdigest()[:12]

        moments.append(
            BrightMomentItem(
                id=moment_id,
                title=title,
                category=category,
                emotional_category=emotional_cat,
                score=score_100,
                start_ts=start_ts,
                end_ts=end_ts,
                start_iso=start_iso,
                end_iso=end_iso,
                participants=participants,
                reason=reason,
                keywords=keywords[:8],
                triggered_metrics=contributions,
                score_explanation=score_expl,
                preview_messages=[_to_context_item(m, True) for m in cluster_msgs[:6]],
                context_before=[_to_context_item(m, False) for m in before_slice],
                context_after=[_to_context_item(m, False) for m in after_slice],
                source_message_ids=[m.source_message_id for m in cluster_msgs],
                anchor_seq=anchor_msg.seq,
            )
        )

    moments.sort(key=lambda m: (m.score, m.start_ts), reverse=True)
    top_moments = moments[: config.top_n]

    return BrightMomentsReport(
        chat_id=chat_id,
        total_detected=len(moments),
        tfidf_grouping=config.tfidf_grouping,
        moments=top_moments,
        tfidf_periods=tfidf_periods,
        recurring_phrases=recurring_phrases,
    )
