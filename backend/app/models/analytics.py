from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field


class ParticipantStats(BaseModel):
    sender_id: str
    sender_name: str
    message_count: int
    percentage: float
    text_message_count: int
    media_only_count: int
    word_count: int
    char_count: int
    avg_message_length_chars: float
    avg_words_per_message: float
    longest_message_chars: int
    longest_message_id: Optional[str] = None
    longest_message_source_id: Optional[str] = None
    active_days: int
    forwarded_count: int
    reply_count: int
    media_breakdown: Dict[str, int] = Field(default_factory=dict)


class ParticipantComparison(BaseModel):
    leader_id: Optional[str] = None
    leader_name: Optional[str] = None
    message_diff: int = 0
    percentage_point_diff: float = 0.0
    word_diff: int = 0


class StatisticsReport(BaseModel):
    chat_id: str
    total_user_messages: int
    total_text_messages: int
    total_media_only_messages: int
    total_service_messages: int
    total_words: int
    total_chars: int
    avg_message_length_chars: float
    avg_words_per_message: float
    longest_message_chars: int
    longest_message_preview: str = ""
    longest_message_source_id: Optional[str] = None
    longest_message_sender: Optional[str] = None
    active_days: int
    calendar_days_span: int
    avg_messages_per_active_day: float
    avg_messages_per_calendar_day: float
    first_message_iso: Optional[str] = None
    last_message_iso: Optional[str] = None
    participants: List[ParticipantStats]
    comparison: ParticipantComparison


class SessionItem(BaseModel):
    session_index: int
    start_ts: int
    end_ts: int
    start_iso: str
    end_iso: str
    duration_seconds: int
    message_count: int
    word_count: int
    avg_interval_seconds: float
    initiator_id: Optional[str] = None
    initiator_name: str
    participant_counts: Dict[str, int] = Field(default_factory=dict)


class SessionsReport(BaseModel):
    chat_id: str
    gap_threshold_hours: float
    total_sessions: int
    longest_session: Optional[SessionItem] = None
    shortest_session: Optional[SessionItem] = None
    avg_duration_seconds: float
    median_duration_seconds: float
    longest_pause_seconds: int
    longest_pause_start_iso: Optional[str] = None
    longest_pause_end_iso: Optional[str] = None
    sessions: List[SessionItem]


class PeriodOfDayStats(BaseModel):
    key: str
    label: str
    message_count: int
    percentage: float
    sessions_started: int
    avg_session_duration_seconds: float
    participant_counts: Dict[str, int] = Field(default_factory=dict)
    most_active_weekday: Optional[str] = None


class TimeAnalysisReport(BaseModel):
    chat_id: str
    timezone_offset_minutes: Optional[int] = None
    periods: List[PeriodOfDayStats]
    hourly_distribution: List[Dict[str, Any]]
    weekday_distribution: List[Dict[str, Any]]
    heatmap_7x24: List[List[int]]
    monthly_distribution: List[Dict[str, Any]]
    daily_timeline: List[Dict[str, Any]]


class StreakInterval(BaseModel):
    start_date: str
    end_date: str
    length_days: int


class StreakSummary(BaseModel):
    mode: Literal["shared_any", "joint_all"]
    description: str
    current_streak: int
    max_streak: int
    active_days: int
    longest_break_days: int
    longest_break_start: Optional[str] = None
    longest_break_end: Optional[str] = None
    history: List[StreakInterval]


class StreaksReport(BaseModel):
    chat_id: str
    shared_any: StreakSummary
    joint_all: StreakSummary
    calendar_days: List[Dict[str, Any]]


class WordFreqItem(BaseModel):
    term: str
    count: int
    share: float = 0.0


class ParticipantVocabulary(BaseModel):
    sender_id: str
    sender_name: str
    unique_terms: int
    total_tokens: int
    lexical_diversity: float
    top_words: List[WordFreqItem]
    distinctive_words: List[Dict[str, Any]]


class TextAnalysisReport(BaseModel):
    chat_id: str
    mode: Literal["raw", "normalized"]
    lemmatizer_backend: str
    total_tokens: int
    unique_tokens: int
    top_words: List[WordFreqItem]
    top_bigrams: List[WordFreqItem]
    top_trigrams: List[WordFreqItem]
    top_emojis: List[WordFreqItem]
    repeated_expressions: List[WordFreqItem]
    participant_vocabularies: List[ParticipantVocabulary]


class ContextMessageItem(BaseModel):
    seq: int
    source_message_id: str
    sender_id: Optional[str] = None
    sender_name: str
    timestamp_iso: str
    text: str
    media_type: Optional[str] = None
    is_event_message: bool = False


class SignalContribution(BaseModel):
    signal_type: str
    label: str
    raw_value: float
    normalized_score: float
    weight: float
    explanation: str


class BrightMomentItem(BaseModel):
    id: str
    title: str
    category: str
    emotional_category: Optional[str] = None
    score: float
    start_ts: int
    end_ts: int
    start_iso: str
    end_iso: str
    participants: List[str]
    reason: str
    keywords: List[str]
    triggered_metrics: List[SignalContribution]
    score_explanation: str
    preview_messages: List[ContextMessageItem]
    context_before: List[ContextMessageItem]
    context_after: List[ContextMessageItem]
    source_message_ids: List[str]
    anchor_seq: Optional[int] = None


class RecurringPhraseItem(BaseModel):
    phrase: str
    count: int
    scope: Literal["single_participant", "shared_both", "group_recurring"]
    participants: List[str]
    note: str


class BrightMomentsReport(BaseModel):
    chat_id: str
    total_detected: int
    tfidf_grouping: str
    moments: List[BrightMomentItem]
    tfidf_periods: List[Dict[str, Any]]
    recurring_phrases: List[RecurringPhraseItem]
    disclaimer: str = (
        "Оценки выразительности и тональности рассчитаны локальными алгоритмами по "
        "статистическим и словарным признакам текста. Это техническая эвристика, а не "
        "оценка реальных чувств или намерений участников."
    )


class JobStatus(BaseModel):
    job_id: str
    chat_id: Optional[str] = None
    status: Literal["pending", "running", "completed", "cancelled", "failed"]
    stage: int
    total_stages: int = 7
    stage_label: str
    progress_percent: float
    error: Optional[str] = None
    warnings: List[str] = Field(default_factory=list)
