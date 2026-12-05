from __future__ import annotations

from collections import Counter, defaultdict
from typing import Dict, List, Literal

from app.core.config import TextAnalysisConfig
from app.models.analytics import (
    ParticipantVocabulary,
    TextAnalysisReport,
    WordFreqItem,
)
from app.models.message import NormalizedMessage
from app.normalizer.text_normalizer import TextNormalizer


def compute_text_analysis(
    chat_id: str,
    messages: List[NormalizedMessage],
    config: TextAnalysisConfig,
    mode: Literal["raw", "normalized"] = "normalized",
) -> TextAnalysisReport:
    """
    Compute word frequencies, bigrams, trigrams, emojis, repeated expressions,
    and per-participant vocabulary comparison.

    - Only messages with `message_type == 'message'` and `has_text == True` are analyzed
      for words/phrases (media-only attachments do not pollute text metrics).
    - Emojis are extracted from all user messages with text.
    """
    normalizer = TextNormalizer(
        use_lemmatization=(config.use_lemmatization and mode == "normalized"),
        remove_stopwords=config.remove_stopwords,
        min_word_length=config.min_word_length,
    )

    word_counts: Counter[str] = Counter()
    bigram_counts: Counter[str] = Counter()
    trigram_counts: Counter[str] = Counter()
    emoji_counts: Counter[str] = Counter()
    repeated_expr_counts: Counter[str] = Counter()

    sender_names: Dict[str, str] = {}
    sender_word_counts: Dict[str, Counter[str]] = defaultdict(Counter)
    sender_total_tokens: Dict[str, int] = defaultdict(int)

    for m in messages:
        if m.message_type != "message" or not m.has_text:
            continue

        sid = m.sender_id or f"name:{m.sender_name}"
        sender_names[sid] = m.sender_name

        emojis = normalizer.extract_emojis(m.text)
        if emojis:
            emoji_counts.update(emojis)

        tokens = normalizer.tokenize(m.text, mode=mode)
        if not tokens:
            continue

        word_counts.update(tokens)
        sender_word_counts[sid].update(tokens)
        sender_total_tokens[sid] += len(tokens)

        if len(tokens) >= 2:
            for a, b in zip(tokens, tokens[1:]):
                bigram_counts[f"{a} {b}"] += 1
        if len(tokens) >= 3:
            for a, b, c in zip(tokens, tokens[1:], tokens[2:]):
                trigram_counts[f"{a} {b} {c}"] += 1

        # Short repeated normalized utterances (2..5 words)
        if 2 <= len(tokens) <= 5:
            expr = " ".join(tokens)
            repeated_expr_counts[expr] += 1

    total_tokens = sum(word_counts.values())
    unique_tokens = len(word_counts)

    def to_items(counter: Counter[str], limit: int, denom: int) -> List[WordFreqItem]:
        return [
            WordFreqItem(
                term=term,
                count=cnt,
                share=round((cnt / denom) * 100, 2) if denom > 0 else 0.0,
            )
            for term, cnt in counter.most_common(limit)
        ]

    top_words = to_items(word_counts, config.top_words_limit, total_tokens)
    top_bigrams = to_items(bigram_counts, config.top_ngrams_limit, max(1, sum(bigram_counts.values())))
    top_trigrams = to_items(trigram_counts, config.top_ngrams_limit, max(1, sum(trigram_counts.values())))
    top_emojis = to_items(emoji_counts, config.top_emojis_limit, max(1, sum(emoji_counts.values())))

    repeated_filtered = Counter({k: v for k, v in repeated_expr_counts.items() if v >= 2})
    repeated_expressions = to_items(repeated_filtered, 25, max(1, len(messages)))

    vocabularies: List[ParticipantVocabulary] = []
    for sid, p_counter in sender_word_counts.items():
        p_total = sender_total_tokens[sid]
        p_unique = len(p_counter)
        # Distinctive terms via smoothed relative rate ratio vs rest of chat
        distinctive: List[Dict] = []
        rest_total = max(1, total_tokens - p_total)
        for term, cnt in p_counter.most_common(120):
            if cnt < 2:
                continue
            rest_cnt = word_counts[term] - cnt
            rate_self = (cnt + 0.5) / (p_total + 10.0)
            rate_rest = (rest_cnt + 0.5) / (rest_total + 10.0)
            ratio = rate_self / rate_rest
            if ratio > 1.35:
                distinctive.append(
                    {
                        "term": term,
                        "count": cnt,
                        "ratio": round(ratio, 2),
                    }
                )
        distinctive.sort(key=lambda d: (d["ratio"], d["count"]), reverse=True)

        vocabularies.append(
            ParticipantVocabulary(
                sender_id=sid,
                sender_name=sender_names[sid],
                unique_terms=p_unique,
                total_tokens=p_total,
                lexical_diversity=round(p_unique / p_total, 4) if p_total > 0 else 0.0,
                top_words=to_items(p_counter, 20, p_total),
                distinctive_words=distinctive[:15],
            )
        )

    vocabularies.sort(key=lambda v: v.total_tokens, reverse=True)

    return TextAnalysisReport(
        chat_id=chat_id,
        mode=mode,
        lemmatizer_backend=normalizer.lemmatizer_backend,
        total_tokens=total_tokens,
        unique_tokens=unique_tokens,
        top_words=top_words,
        top_bigrams=top_bigrams,
        top_trigrams=top_trigrams,
        top_emojis=top_emojis,
        repeated_expressions=repeated_expressions,
        participant_vocabularies=vocabularies,
    )
