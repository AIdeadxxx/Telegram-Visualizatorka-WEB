from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Dict, List, Literal, Optional
from pydantic import BaseModel, Field


PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_CONFIG_PATH = PROJECT_ROOT / "config" / "analyzer.default.json"
USER_CONFIG_PATH = PROJECT_ROOT / "data" / "analyzer.user.json"
DB_PATH = PROJECT_ROOT / "data" / "telegram_analyzer.db"


class SessionsConfig(BaseModel):
    default_gap_hours: float = Field(default=4.0, ge=0.25, le=72.0)
    preset_gap_hours: List[float] = Field(default_factory=lambda: [2.0, 4.0, 6.0, 12.0])


class PeriodDef(BaseModel):
    start_hour: int = Field(ge=0, le=23)
    end_hour: int = Field(ge=0, le=23)
    label: str


class TimeAnalysisConfig(BaseModel):
    periods: Dict[str, PeriodDef] = Field(
        default_factory=lambda: {
            "morning": PeriodDef(start_hour=6, end_hour=11, label="Утро (06:00–11:59)"),
            "day": PeriodDef(start_hour=12, end_hour=17, label="День (12:00–17:59)"),
            "evening": PeriodDef(start_hour=18, end_hour=23, label="Вечер (18:00–23:59)"),
            "night": PeriodDef(start_hour=0, end_hour=5, label="Ночь (00:00–05:59)"),
        }
    )
    timezone_offset_minutes: Optional[int] = None


class TextAnalysisConfig(BaseModel):
    top_words_limit: int = Field(default=50, ge=5, le=200)
    top_ngrams_limit: int = Field(default=30, ge=5, le=100)
    top_emojis_limit: int = Field(default=25, ge=5, le=100)
    min_word_length: int = Field(default=2, ge=1, le=10)
    use_lemmatization: bool = True
    remove_stopwords: bool = True
    languages: List[str] = Field(default_factory=lambda: ["ru", "uk", "en"])


class SignalWeights(BaseModel):
    activity_spike: float = Field(default=1.0, ge=0.0, le=5.0)
    fast_replies: float = Field(default=0.85, ge=0.0, le=5.0)
    rekindle_after_pause: float = Field(default=0.9, ge=0.0, le=5.0)
    long_message: float = Field(default=0.75, ge=0.0, le=5.0)
    expressive_punctuation: float = Field(default=0.65, ge=0.0, le=5.0)
    tfidf_uniqueness: float = Field(default=0.8, ge=0.0, le=5.0)
    sentiment_peak: float = Field(default=0.9, ge=0.0, le=5.0)


class BrightMomentsConfig(BaseModel):
    window_minutes: int = Field(default=30, ge=5, le=240)
    session_gap_hours: float = Field(default=4.0, ge=0.5, le=48.0)
    z_score_threshold: float = Field(default=2.2, ge=1.0, le=6.0)
    min_long_message_chars: int = Field(default=350, ge=50, le=5000)
    long_message_z_threshold: float = Field(default=2.5, ge=1.0, le=6.0)
    fast_reply_threshold_sec: int = Field(default=20, ge=3, le=180)
    min_fast_reply_streak: int = Field(default=6, ge=3, le=50)
    pause_rekindle_hours: float = Field(default=72.0, ge=12.0, le=720.0)
    min_emoji_burst: int = Field(default=5, ge=2, le=50)
    min_exclamation_burst: int = Field(default=4, ge=2, le=50)
    caps_ratio_threshold: float = Field(default=0.65, ge=0.3, le=1.0)
    min_caps_length: int = Field(default=10, ge=4, le=100)
    context_window_messages: int = Field(default=6, ge=1, le=30)
    top_n: int = Field(default=40, ge=5, le=200)
    merge_overlap_minutes: int = Field(default=20, ge=0, le=180)
    tfidf_grouping: Literal["day", "week", "month", "session"] = "week"
    tfidf_top_terms_per_period: int = Field(default=8, ge=2, le=30)
    sentiment_window_messages: int = Field(default=8, ge=3, le=30)
    sentiment_threshold: float = Field(default=0.35, ge=0.1, le=1.0)
    signal_weights: SignalWeights = Field(default_factory=SignalWeights)
    correlation_dampening: float = Field(default=0.7, ge=0.1, le=1.0)


class PerformanceConfig(BaseModel):
    import_batch_size: int = Field(default=2000, ge=100, le=10000)
    explorer_default_page_size: int = Field(default=100, ge=20, le=500)


class AnalyzerConfig(BaseModel):
    sessions: SessionsConfig = Field(default_factory=SessionsConfig)
    time_analysis: TimeAnalysisConfig = Field(default_factory=TimeAnalysisConfig)
    text_analysis: TextAnalysisConfig = Field(default_factory=TextAnalysisConfig)
    bright_moments: BrightMomentsConfig = Field(default_factory=BrightMomentsConfig)
    performance: PerformanceConfig = Field(default_factory=PerformanceConfig)

    def config_hash(self) -> str:
        payload = json.dumps(self.model_dump(), sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def load_config(path: Optional[Path] = None) -> AnalyzerConfig:
    target = path or (USER_CONFIG_PATH if USER_CONFIG_PATH.exists() else DEFAULT_CONFIG_PATH)
    if target.exists():
        raw = json.loads(target.read_text(encoding="utf-8"))
        return AnalyzerConfig.model_validate(raw)
    return AnalyzerConfig()


def save_user_config(cfg: AnalyzerConfig, path: Optional[Path] = None) -> AnalyzerConfig:
    target = path or USER_CONFIG_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps(cfg.model_dump(), indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    return cfg
