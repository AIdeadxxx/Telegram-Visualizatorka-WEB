from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime, timedelta
from typing import Any, Dict, List, Literal, Set, Tuple

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

from app.analytics.sessions import compute_sessions
from app.core.config import BrightMomentsConfig
from app.models.analytics import RecurringPhraseItem
from app.models.message import NormalizedMessage
from app.normalizer.text_normalizer import TextNormalizer


def _period_key(msg: NormalizedMessage, grouping: str) -> str:
    dt = msg.timestamp
    if grouping == "day":
        return dt.strftime("%Y-%m-%d")
    if grouping == "month":
        return dt.strftime("%Y-%m")
    # Default: ISO week
    iso_year, iso_week, _ = dt.isocalendar()
    return f"{iso_year}-W{iso_week:02d}"


def analyze_tfidf_and_phrases(
    chat_id: str,
    messages: List[NormalizedMessage],
    config: BrightMomentsConfig,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], List[RecurringPhraseItem]]:
    """
    Compute TF-IDF period signatures (day/week/month/session) and recurring phrases.

    Returns:
    - tfidf_periods: per-period top TF-IDF terms & bigrams
    - candidate_events: high-uniqueness TF-IDF burst events for highlights merger
    - recurring_phrases: repeated phrases (single participant vs shared)
    """
    user_msgs = sorted(
        [m for m in messages if m.message_type == "message" and m.has_text],
        key=lambda m: (m.timestamp_unix, m.seq or 0),
    )
    if not user_msgs:
        return [], [], []

    normalizer = TextNormalizer(use_lemmatization=True, remove_stopwords=True, min_word_length=2)

    # Group messages into documents
    docs_msgs: Dict[str, List[NormalizedMessage]] = defaultdict(list)
    if config.tfidf_grouping == "session":
        sess_rep = compute_sessions(chat_id, user_msgs, gap_hours=config.session_gap_hours)
        sess_idx = 0
        for m in user_msgs:
            while (
                sess_idx + 1 < len(sess_rep.sessions)
                and m.timestamp_unix > sess_rep.sessions[sess_idx].end_ts
            ):
                sess_idx += 1
            if sess_idx < len(sess_rep.sessions):
                s = sess_rep.sessions[sess_idx]
                key = f"Сессия #{s.session_index} ({s.start_iso[:10]})"
                docs_msgs[key].append(m)
    else:
        for m in user_msgs:
            docs_msgs[_period_key(m, config.tfidf_grouping)].append(m)

    period_keys = sorted(docs_msgs.keys())
    doc_texts: List[str] = []
    valid_periods: List[str] = []

    # Also track recurring phrases (normalized 2-3 grams across messages)
    phrase_counts: Counter[str] = Counter()
    phrase_senders: Dict[str, Set[str]] = defaultdict(set)

    for pk in period_keys:
        tokens_all: List[str] = []
        for m in docs_msgs[pk]:
            toks = normalizer.tokenize(m.text, mode="normalized")
            tokens_all.extend(toks)

            if len(toks) >= 2:
                seen_in_msg: Set[str] = set()
                for n in (2, 3):
                    for i in range(len(toks) - n + 1):
                        ph = " ".join(toks[i : i + n])
                        if ph not in seen_in_msg:
                            seen_in_msg.add(ph)
                            phrase_counts[ph] += 1
                            phrase_senders[ph].add(m.sender_name)

        if len(tokens_all) >= 3:
            valid_periods.append(pk)
            doc_texts.append(" ".join(tokens_all))

    tfidf_periods: List[Dict[str, Any]] = []
    candidate_events: List[Dict[str, Any]] = []

    if len(doc_texts) >= 2:
        vectorizer = TfidfVectorizer(
            ngram_range=(1, 2),
            min_df=1,
            max_df=0.85,
            sublinear_tf=True,
            token_pattern=r"(?u)\b\w+\b",
        )
        try:
            matrix = vectorizer.fit_transform(doc_texts)
            feature_names = vectorizer.get_feature_names_out()
            period_strengths: List[float] = []
            period_top_terms: List[List[Dict[str, Any]]] = []

            for row_idx in range(matrix.shape[0]):
                row = matrix.getrow(row_idx)
                indices = row.indices
                scores = row.data
                if len(scores) == 0:
                    period_strengths.append(0.0)
                    period_top_terms.append([])
                    continue
                order = np.argsort(scores)[::-1][: config.tfidf_top_terms_per_period]
                terms = [
                    {"term": str(feature_names[indices[i]]), "score": round(float(scores[i]), 4)}
                    for i in order
                ]
                period_top_terms.append(terms)
                period_strengths.append(float(np.mean([t["score"] for t in terms[:3]])))

            mean_strength = float(np.mean(period_strengths)) if period_strengths else 0.0
            std_strength = float(np.std(period_strengths)) if period_strengths else 0.0

            for idx, pk in enumerate(valid_periods):
                terms = period_top_terms[idx]
                tfidf_periods.append({"period": pk, "terms": terms})

                if not terms:
                    continue
                z_tfidf = (
                    (period_strengths[idx] - mean_strength) / max(std_strength, 0.03)
                    if len(valid_periods) >= 3
                    else 1.0
                )
                if period_strengths[idx] >= 0.22 and (z_tfidf >= 0.8 or len(valid_periods) <= 4):
                    p_msgs = docs_msgs[pk]
                    top_kw = [t["term"] for t in terms[:5]]
                    # Pick messages in this period containing top TF-IDF terms as anchors
                    kw_set = set(top_kw)
                    matching_msgs = [
                        m
                        for m in p_msgs
                        if any(k in m.text.lower() for k in kw_set)
                    ] or p_msgs[:3]
                    anchor_slice = matching_msgs[:8]
                    norm_score = min(1.0, period_strengths[idx] / 0.55)

                    candidate_events.append(
                        {
                            "signal_type": "tfidf_uniqueness",
                            "label": "Уникальная лексика периода (TF-IDF)",
                            "title": f"Характерные темы периода {pk}",
                            "category": "Unique Vocabulary",
                            "start_ts": anchor_slice[0].timestamp_unix,
                            "end_ts": anchor_slice[-1].timestamp_unix,
                            "messages": anchor_slice,
                            "keywords": top_kw,
                            "raw_value": round(period_strengths[idx], 3),
                            "normalized_score": round(norm_score, 3),
                            "reason": (
                                f"В периоде {pk} необычно часто встречаются выражения: "
                                f"{', '.join(top_kw[:4])} (TF-IDF={period_strengths[idx]:.2f})."
                            ),
                        }
                    )
        except ValueError:
            # All terms pruned by max_df/empty vocabulary
            pass

    # Recurring phrases (potential inside jokes / shared expressions)
    recurring: List[RecurringPhraseItem] = []
    for phrase, cnt in phrase_counts.most_common(60):
        if cnt < 3:
            break
        senders = sorted(phrase_senders[phrase])
        if len(senders) == 1:
            scope: Literal["single_participant", "shared_both", "group_recurring"] = "single_participant"
            note = f"Частое личное выражение участника {senders[0]} (повторяемость не гарантирует статус мема)."
        elif len(senders) == 2:
            scope = "shared_both"
            note = "Выражение встречается у обоих участников — возможная общая фраза или локальная шутка."
        else:
            scope = "group_recurring"
            note = f"Повторяется у {len(senders)} участников — устойчивый паттерн переписки."

        recurring.append(
            RecurringPhraseItem(
                phrase=phrase,
                count=cnt,
                scope=scope,
                participants=senders,
                note=note,
            )
        )
        if len(recurring) >= 25:
            break

    return tfidf_periods, candidate_events, recurring
