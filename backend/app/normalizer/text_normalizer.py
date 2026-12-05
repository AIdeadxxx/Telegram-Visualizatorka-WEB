from __future__ import annotations

import re
from functools import lru_cache
from typing import Dict, List, Optional, Tuple


URL_RE = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)
MENTION_RE = re.compile(r"@[A-Za-z0-9_]{2,}")
WORD_RE = re.compile(r"[A-Za-zА-Яа-яЁёІіЇїЄєҐґ]+(?:[-'][A-Za-zА-Яа-яЁёІіЇїЄєҐґ]+)*")
EMOJI_RE = re.compile(
    "["
    "\U0001F300-\U0001F9FF"
    "\U0001FA00-\U0001FAFF"
    "\U00002600-\U000027BF"
    "\U00002B50-\U00002B55"
    "\U0000231A-\U000023FF"
    "]",
    flags=re.UNICODE,
)

# Common Russian, Ukrainian, and English stopwords + conversational fillers
RU_STOPWORDS = {
    "и", "в", "во", "не", "что", "он", "на", "я", "с", "со", "как", "а", "то", "все", "всё",
    "она", "так", "его", "но", "да", "ты", "к", "у", "же", "вы", "за", "бы", "по", "только",
    "ее", "её", "мне", "было", "вот", "от", "меня", "еще", "ещё", "нет", "о", "из", "ему",
    "теперь", "когда", "даже", "ну", "вдруг", "ли", "если", "уже", "или", "ни", "быть", "был",
    "него", "до", "вас", "нибудь", "опять", "уж", "вам", "ведь", "там", "потом", "себя",
    "ничего", "ей", "может", "они", "тут", "где", "есть", "надо", "ней", "для", "мы", "тебя",
    "их", "чем", "была", "сам", "чтоб", "без", "будто", "чего", "раз", "тоже", "себе", "под",
    "будет", "ж", "тогда", "кто", "этот", "того", "потому", "этого", "какой", "совсем",
    "ним", "здесь", "этом", "один", "почти", "мой", "тем", "чтобы", "нее", "неё", "сейчас",
    "были", "куда", "зачем", "всех", "никогда", "можно", "при", "наконец", "два", "об",
    "другой", "хоть", "после", "над", "больше", "тот", "через", "эти", "нас", "про", "всего",
    "них", "какая", "много", "разве", "три", "эту", "моя", "впрочем", "хорошо", "свою",
    "этой", "перед", "иногда", "лучше", "чуть", "том", "нельзя", "такой", "им", "более",
    "всегда", "конечно", "всю", "между", "это", "просто", "вообще", "типа", "короче", "блин",
    "ладно", "давай", "окей", "ок", "ага", "угу", "ну", "эт", "че", "чё", "ща", "щас",
}

UK_STOPWORDS = {
    "і", "й", "та", "в", "у", "на", "з", "зі", "із", "до", "за", "по", "від", "про", "для",
    "не", "ні", "що", "це", "той", "та", "те", "ті", "я", "ти", "він", "вона", "воно", "ми",
    "ви", "вони", "мене", "тебе", "його", "її", "нас", "вас", "їх", "мені", "тобі", "йому",
    "їй", "нам", "вам", "їм", "як", "так", "але", "або", "чи", "бо", "якщо", "коли", "ще",
    "вже", "дуже", "тільки", "лише", "навіть", "тут", "там", "де", "куди", "звідки", "чому",
    "навіщо", "бути", "був", "була", "було", "були", "буде", "будуть", "є", "нема", "немає",
    "можна", "треба", "потрібно", "тре", "собі", "себе", "свій", "своя", "своє", "свої",
    "мій", "моя", "моє", "мої", "твій", "твоя", "твоє", "твої", "наш", "ваш", "їхній",
    "цей", "ця", "ці", "того", "цього", "тому", "цьому", "хто", "кого", "кому", "ким",
    "чого", "чому", "чим", "який", "яка", "яке", "які", "весь", "вся", "все", "всі",
    "теж", "також", "просто", "взагалі", "короче", "типу", "добре", "гаразд", "окей", "ага",
    "ну", "от", "ось", "такі", "таке", "така", "такий", "щоб", "щоби", "при", "під", "над",
    "між", "через", "після", "перед", "без", "ніж", "хоч", "хоча", "хіба", "невже", "мабуть",
}

EN_STOPWORDS = {
    "the", "a", "an", "and", "or", "but", "if", "then", "else", "for", "of", "to", "in",
    "on", "at", "by", "from", "with", "as", "is", "am", "are", "was", "were", "be", "been",
    "have", "has", "had", "do", "does", "did", "will", "would", "can", "could", "should",
    "i", "you", "he", "she", "it", "we", "they", "me", "him", "her", "us", "them", "my",
    "your", "his", "its", "our", "their", "this", "that", "these", "those", "not", "no", "yes",
    "ok", "okay", "just", "so", "too", "very", "here", "there", "what", "when", "where", "why",
}

ALL_STOPWORDS = RU_STOPWORDS | UK_STOPWORDS | EN_STOPWORDS

SLANG_CANONICAL_MAP: Dict[str, str] = {
    "прив": "привет",
    "приветик": "привет",
    "ку": "привет",
    "хай": "привет",
    "здоров": "привет",
    "спс": "спасибо",
    "пасиб": "спасибо",
    "пасиба": "спасибо",
    "дяк": "дякую",
    "дякс": "дякую",
    "пж": "пожалуйста",
    "плиз": "пожалуйста",
    "норм": "нормально",
    "оки": "окей",
    "ок": "окей",
    "кст": "кстати",
    "мб": "может быть",
    "хз": "не знаю",
    "ща": "сейчас",
    "щас": "сейчас",
    "шо": "что",
    "чё": "что",
    "че": "что",
    "ваще": "вообще",
    "канеш": "конечно",
    "инфа": "информация",
    "комп": "компьютер",
    "тел": "телефон",
    "др": "день рождения",
    "збс": "отлично",
    "имхо": "имхо",
    "го": "пошли",
    "завтра": "завтра",
}

UK_CHARS = set("іїєґІЇЄҐ")
RU_SPECIFIC_CHARS = set("ыэъёЫЭЪЁ")


class TextNormalizer:
    """RU/UK/EN tokenizer, cleaner, slang normalizer, and lemmatizer (pymorphy3 with fallback)."""

    def __init__(self, use_lemmatization: bool = True, remove_stopwords: bool = True, min_word_length: int = 2):
        self.use_lemmatization = use_lemmatization
        self.remove_stopwords = remove_stopwords
        self.min_word_length = min_word_length
        self._morph_ru = None
        self._morph_uk = None
        self.lemmatizer_backend = "heuristic"

        if use_lemmatization:
            self._init_lemmatizers()

    def _init_lemmatizers(self) -> None:
        try:
            import pymorphy3  # type: ignore

            try:
                self._morph_ru = pymorphy3.MorphAnalyzer(lang="ru")
            except Exception:
                self._morph_ru = None
            try:
                self._morph_uk = pymorphy3.MorphAnalyzer(lang="uk")
            except Exception:
                self._morph_uk = None

            if self._morph_ru and self._morph_uk:
                self.lemmatizer_backend = "pymorphy3 (ru+uk)"
            elif self._morph_ru:
                self.lemmatizer_backend = "pymorphy3 (ru) + uk_fallback"
            elif self._morph_uk:
                self.lemmatizer_backend = "pymorphy3 (uk) + ru_fallback"
        except Exception:
            self.lemmatizer_backend = "heuristic"

    @staticmethod
    def clean_text(text: str) -> str:
        cleaned = URL_RE.sub(" ", text)
        cleaned = MENTION_RE.sub(" ", cleaned)
        return cleaned

    @staticmethod
    def extract_emojis(text: str) -> List[str]:
        return EMOJI_RE.findall(text)

    @staticmethod
    def collapse_repeated_chars(token: str) -> str:
        # Collapse exaggerated elongated words like "привееетт" -> "привеет" / "привет"
        return re.sub(r"(.)\1{2,}", r"\1\1", token)

    @lru_cache(maxsize=50000)
    def lemmatize_token(self, token: str) -> str:
        if not self.use_lemmatization:
            return token

        # Normalize slang abbreviations first
        if token in SLANG_CANONICAL_MAP:
            mapped = SLANG_CANONICAL_MAP[token]
            if " " not in mapped:
                token = mapped

        has_uk = any(ch in UK_CHARS for ch in token)
        has_ru = any(ch in RU_SPECIFIC_CHARS for ch in token)

        if has_uk and self._morph_uk is not None:
            parsed = self._morph_uk.parse(token)
            if parsed:
                return parsed[0].normal_form
        if not has_uk and self._morph_ru is not None and any("а" <= ch <= "я" or ch == "ё" for ch in token):
            parsed = self._morph_ru.parse(token)
            if parsed:
                return parsed[0].normal_form
        if has_uk and self._morph_uk is None:
            return self._heuristic_stem(token)
        if not has_ru and self._morph_uk is not None and any("а" <= ch <= "я" for ch in token):
            # Try RU first if loaded, else UK
            if self._morph_ru is not None:
                return self._morph_ru.parse(token)[0].normal_form
            return self._morph_uk.parse(token)[0].normal_form

        return token

    @staticmethod
    def _heuristic_stem(token: str) -> str:
        if len(token) <= 4:
            return token
        for suffix in ("ями", "ами", "ого", "ему", "ими", "ою", "ею", "ій", "их", "ім", "ах", "ях", "ов", "ев", "ий", "ій", "ої", "у", "ю", "а", "я", "і", "и", "е"):
            if token.endswith(suffix) and len(token) - len(suffix) >= 3:
                return token[: -len(suffix)]
        return token

    def tokenize(self, text: str, mode: str = "normalized") -> List[str]:
        """Extract tokens in 'raw' (lowercased surface forms) or 'normalized' (lemmatized) mode."""
        cleaned = self.clean_text(text)
        raw_tokens = WORD_RE.findall(cleaned.lower())
        result: List[str] = []
        for tok in raw_tokens:
            tok = self.collapse_repeated_chars(tok)
            if len(tok) < self.min_word_length:
                continue
            if mode == "raw":
                if self.remove_stopwords and tok in ALL_STOPWORDS:
                    continue
                result.append(tok)
            else:
                if self.remove_stopwords and tok in ALL_STOPWORDS:
                    continue
                lemma = self.lemmatize_token(tok)
                if len(lemma) < self.min_word_length:
                    continue
                if self.remove_stopwords and lemma in ALL_STOPWORDS:
                    continue
                result.append(lemma)
        return result
