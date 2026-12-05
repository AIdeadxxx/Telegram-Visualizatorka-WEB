from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Set, Tuple

from app.core.config import BrightMomentsConfig
from app.models.message import NormalizedMessage
from app.normalizer.text_normalizer import TextNormalizer


# Compact, extensible RU + UK sentiment lexicons (heuristic surface/lemma polarity)
POSITIVE_WORDS: Set[str] = {
    # RU
    "супер", "класс", "круто", "отлично", "прекрасно", "замечательно", "обожаю", "люблю",
    "рад", "рада", "рады", "счастье", "счастлив", "счастлива", "ура", "поздравляю", "молодец",
    "умница", "восторг", "восхитительно", "кайф", "огонь", "топ", "лучший", "лучшая", "спасибо",
    "благодарю", "обнимаю", "улыбка", "здорово", "успех", "победа", "весело", "шикарно", "мило",
    "великолепно", "чудесно", "горжусь", "мечта", "вдохновляет",
    # UK
    "чудово", "класно", "прекрасно", "супер", "дякую", "щиро", "вітаю", "молодець", "щастя",
    "щасливий", "щаслива", "радий", "рада", "люблю", "обожнюю", "неймовірно", "файно", "круто",
    "найкращий", "найкраща", "успіх", "перемога", "натхнення", "обіймаю", "гарно", "дивовижно",
}

NEGATIVE_WORDS: Set[str] = {
    # RU
    "ужас", "ужасно", "кошмар", "плохо", "отвратительно", "грустно", "печально", "обидно",
    "злость", "злюсь", "бесит", "раздражает", "ненавижу", "боль", "больно", "страшно", "тревожно",
    "проблема", "провал", "ошибка", "сорвались", "конфликт", "ссора", "устал", "устала", "тяжело",
    "плохой", "глупо", "стыдно", "жаль", "тоска", "депрессия", "сложно", "катастрофа", "достало",
    # UK
    "жах", "жахливо", "погано", "сумно", "боляче", "прикро", "бісить", "ненавиджу", "дратує",
    "страшно", "тривожно", "проблема", "провал", "помилка", "конфлікт", "сварка", "втомився",
    "втомилась", "важко", "складно", "катастрофа", "соромно", "шкода", "тужно", "дістало",
}

HUMOR_MARKERS_RE = re.compile(
    r"(?:аха+[ха]*|хах[ах]*|хпхп+|пхах+|ржу|лол|кек|ору+|lol|lmao|rofl|\)\)\)+)",
    re.IGNORECASE,
)

POSITIVE_EMOJIS: Set[str] = {"❤️", "💖", "🔥", "🎉", "🥳", "✨", "😍", "🥰", "🤩", "👏", "🙌", "💪", "👍", "😊", "😁"}
NEGATIVE_EMOJIS: Set[str] = {"😢", "😭", "💔", "😡", "🤬", "😠", "😞", "😔", "😩", "😫", "👎", "😰", "😨"}
HUMOR_EMOJIS: Set[str] = {"😂", "🤣", "😆", "😹", "💀", "🤡"}

NEGATIONS: Set[str] = {"не", "нет", "ни", "ні", "без", "никогда", "ніколи", "вовсе", "зовсім"}
INTENSIFIERS: Set[str] = {"очень", "дуже", "супер", "крайне", "нереально", "жутко", "пипец", "капец", "надзвичайно"}


def score_message_sentiment(
    text: str,
    custom_positive: Optional[Set[str]] = None,
    custom_negative: Optional[Set[str]] = None,
) -> Tuple[float, float, int]:
    """
    Return (polarity_score, humor_score, exclamation_count) for a single message.
    Polarity is clamped to [-1.0, 1.0]. Accounts for local negations and intensifiers.
    """
    pos_dict = POSITIVE_WORDS | (custom_positive or set())
    neg_dict = NEGATIVE_WORDS | (custom_negative or set())

    tokens = re.findall(r"[A-Za-zА-Яа-яЁёІіЇїЄєҐґ]+", text.lower())
    pos_hits = 0.0
    neg_hits = 0.0

    for i, tok in enumerate(tokens):
        negated = any(tokens[j] in NEGATIONS for j in range(max(0, i - 2), i))
        boost = 1.4 if any(tokens[j] in INTENSIFIERS for j in range(max(0, i - 2), i)) else 1.0

        if tok in pos_dict:
            if negated:
                neg_hits += 0.8 * boost
            else:
                pos_hits += 1.0 * boost
        elif tok in neg_dict:
            if negated:
                pos_hits += 0.5 * boost
            else:
                neg_hits += 1.0 * boost

    emojis = TextNormalizer.extract_emojis(text)
    humor_hits = len(HUMOR_MARKERS_RE.findall(text))
    for em in emojis:
        if em in POSITIVE_EMOJIS:
            pos_hits += 0.9
        elif em in NEGATIVE_EMOJIS:
            neg_hits += 0.9
        elif em in HUMOR_EMOJIS:
            humor_hits += 1

    exclamations = text.count("!")
    raw_polarity = pos_hits - neg_hits
    polarity = max(-1.0, min(1.0, raw_polarity / 3.0))
    humor_score = min(1.0, humor_hits / 2.5)
    return polarity, humor_score, exclamations


def detect_sentiment_peaks(
    messages: List[NormalizedMessage],
    config: BrightMomentsConfig,
    custom_positive: Optional[Set[str]] = None,
    custom_negative: Optional[Set[str]] = None,
) -> List[Dict[str, Any]]:
    """
    Detect emotional peaks across sliding message windows using lexicons + emojis + context.
    Produces heuristic categories: Positive Peak, Negative Peak, Excitement, Tension, Humor.
    """
    text_msgs = sorted(
        [m for m in messages if m.message_type == "message" and m.has_text],
        key=lambda m: (m.timestamp_unix, m.seq or 0),
    )
    if len(text_msgs) < 3:
        return []

    win_size = min(config.sentiment_window_messages, len(text_msgs))
    scored = [score_message_sentiment(m.text, custom_positive, custom_negative) for m in text_msgs]

    events: List[Dict[str, Any]] = []
    step = max(1, win_size // 2)

    for start in range(0, len(text_msgs) - win_size + 1, step):
        end = start + win_size
        chunk_msgs = text_msgs[start:end]
        # Only analyze windows that occur within a reasonable timeframe (<= 6 hours)
        if chunk_msgs[-1].timestamp_unix - chunk_msgs[0].timestamp_unix > 6 * 3600:
            continue

        chunk_scores = scored[start:end]
        avg_pol = sum(s[0] for s in chunk_scores) / win_size
        avg_hum = sum(s[1] for s in chunk_scores) / win_size
        total_excl = sum(s[2] for s in chunk_scores)

        category: Optional[str] = None
        intensity = 0.0
        reason = ""

        if avg_hum >= max(0.32, config.sentiment_threshold * 0.85):
            category = "Humor"
            intensity = min(1.0, avg_hum * 1.15)
            reason = (
                f"Высокая концентрация маркеров смеха/юмора в окне из {win_size} сообщений "
                f"(индекс юмора {avg_hum:.2f})."
            )
        elif avg_pol >= config.sentiment_threshold and total_excl >= 3:
            category = "Excitement"
            intensity = min(1.0, (avg_pol + min(0.4, total_excl * 0.05)))
            reason = (
                f"Положительная лексика ({avg_pol:+.2f}) в сочетании с восклицаниями ({total_excl} «!»)."
            )
        elif avg_pol >= config.sentiment_threshold:
            category = "Positive Peak"
            intensity = min(1.0, avg_pol)
            reason = (
                f"Выраженный сдвиг к позитивной лексике и эмодзи в окне (средний индекс {avg_pol:+.2f})."
            )
        elif avg_pol <= -config.sentiment_threshold and total_excl >= 3:
            category = "Tension"
            intensity = min(1.0, abs(avg_pol) + min(0.35, total_excl * 0.05))
            reason = (
                f"Негативно окрашенная лексика ({avg_pol:+.2f}) с повышенной восклицательностью ({total_excl} «!»)."
            )
        elif avg_pol <= -config.sentiment_threshold:
            category = "Negative Peak"
            intensity = min(1.0, abs(avg_pol))
            reason = (
                f"Преобладание негативной лексики/эмодзи в окне из {win_size} сообщений (индекс {avg_pol:+.2f})."
            )

        if category is not None:
            events.append(
                {
                    "signal_type": "sentiment_peak",
                    "label": f"Эмоциональный пик ({category})",
                    "title": f"{category} — эмоциональный фрагмент",
                    "category": "Emotional Peak",
                    "emotional_category": category,
                    "start_ts": chunk_msgs[0].timestamp_unix,
                    "end_ts": chunk_msgs[-1].timestamp_unix,
                    "messages": chunk_msgs,
                    "keywords": [category],
                    "raw_value": round(avg_pol if category != "Humor" else avg_hum, 3),
                    "normalized_score": round(intensity, 3),
                    "reason": f"{reason} (эвристическая словарная оценка, возможны сарказм или контекст).",
                }
            )

    return events
