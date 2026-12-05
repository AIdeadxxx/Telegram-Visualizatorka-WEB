export type NavSection =
  | "overview"
  | "statistics"
  | "activity"
  | "sessions"
  | "words"
  | "bright-moments"
  | "explorer"
  | "settings";

export interface ParticipantInfo {
  sender_id: string;
  sender_name: string;
  message_count: number;
  percentage: number;
}

export interface ChatMetadata {
  id: string;
  name: string;
  chat_type: string;
  source_format: string;
  imported_at: string;
  first_message_ts: number | null;
  last_message_ts: number | null;
  first_message_iso: string | null;
  last_message_iso: string | null;
  total_messages: number;
  service_messages: number;
  participants: ParticipantInfo[];
  warnings_count: number;
  import_warnings: string[];
}

export interface JobStatus {
  job_id: string;
  chat_id: string | null;
  status: "pending" | "running" | "completed" | "cancelled" | "failed";
  stage: number;
  total_stages: number;
  stage_label: string;
  progress_percent: number;
  error: string | null;
  warnings: string[];
}

export interface ParticipantStats {
  sender_id: string;
  sender_name: string;
  message_count: number;
  percentage: number;
  text_message_count: number;
  media_only_count: number;
  word_count: number;
  char_count: number;
  avg_message_length_chars: number;
  avg_words_per_message: number;
  longest_message_chars: number;
  longest_message_id: string | null;
  longest_message_source_id: string | null;
  active_days: number;
  forwarded_count: number;
  reply_count: number;
  media_breakdown: Record<string, number>;
}

export interface StatisticsReport {
  chat_id: string;
  total_user_messages: number;
  total_text_messages: number;
  total_media_only_messages: number;
  total_service_messages: number;
  total_words: number;
  total_chars: number;
  avg_message_length_chars: number;
  avg_words_per_message: number;
  longest_message_chars: number;
  longest_message_preview: string;
  longest_message_source_id: string | null;
  longest_message_sender: string | null;
  active_days: number;
  calendar_days_span: number;
  avg_messages_per_active_day: number;
  avg_messages_per_calendar_day: number;
  first_message_iso: string | null;
  last_message_iso: string | null;
  participants: ParticipantStats[];
  comparison: {
    leader_id: string | null;
    leader_name: string | null;
    message_diff: number;
    percentage_point_diff: number;
    word_diff: number;
  };
}

export interface SessionItem {
  session_index: number;
  start_ts: number;
  end_ts: number;
  start_iso: string;
  end_iso: string;
  duration_seconds: number;
  message_count: number;
  word_count: number;
  avg_interval_seconds: number;
  initiator_id: string | null;
  initiator_name: string;
  participant_counts: Record<string, number>;
}

export interface SessionsReport {
  chat_id: string;
  gap_threshold_hours: number;
  total_sessions: number;
  longest_session: SessionItem | null;
  shortest_session: SessionItem | null;
  avg_duration_seconds: number;
  median_duration_seconds: number;
  longest_pause_seconds: number;
  longest_pause_start_iso: string | null;
  longest_pause_end_iso: string | null;
  sessions: SessionItem[];
}

export interface PeriodOfDayStats {
  key: string;
  label: string;
  message_count: number;
  percentage: number;
  sessions_started: number;
  avg_session_duration_seconds: number;
  participant_counts: Record<string, number>;
  most_active_weekday: string | null;
}

export interface TimeAnalysisReport {
  chat_id: string;
  timezone_offset_minutes: number | null;
  periods: PeriodOfDayStats[];
  hourly_distribution: { hour: number; label: string; count: number }[];
  weekday_distribution: { weekday: number; label: string; count: number }[];
  heatmap_7x24: number[][];
  monthly_distribution: { month: string; count: number }[];
  daily_timeline: { date: string; count: number; by_sender: Record<string, number> }[];
}

export interface StreakSummary {
  mode: "shared_any" | "joint_all";
  description: string;
  current_streak: number;
  max_streak: number;
  active_days: number;
  longest_break_days: number;
  longest_break_start: string | null;
  longest_break_end: string | null;
  history: { start_date: string; end_date: string; length_days: number }[];
}

export interface StreaksReport {
  chat_id: string;
  shared_any: StreakSummary;
  joint_all: StreakSummary;
  calendar_days: { date: string; count: number; senders_count: number; is_joint: boolean }[];
}

export interface WordFreqItem {
  term: string;
  count: number;
  share: number;
}

export interface TextAnalysisReport {
  chat_id: string;
  mode: "raw" | "normalized";
  lemmatizer_backend: string;
  total_tokens: number;
  unique_tokens: number;
  top_words: WordFreqItem[];
  top_bigrams: WordFreqItem[];
  top_trigrams: WordFreqItem[];
  top_emojis: WordFreqItem[];
  repeated_expressions: WordFreqItem[];
  participant_vocabularies: {
    sender_id: string;
    sender_name: string;
    unique_terms: number;
    total_tokens: number;
    lexical_diversity: number;
    top_words: WordFreqItem[];
    distinctive_words: { term: string; count: number; ratio: number }[];
  }[];
}

export interface ContextMessageItem {
  seq: number;
  source_message_id: string;
  sender_id: string | null;
  sender_name: string;
  timestamp_iso: string;
  text: string;
  media_type: string | null;
  is_event_message: boolean;
}

export interface SignalContribution {
  signal_type: string;
  label: string;
  raw_value: number;
  normalized_score: number;
  weight: number;
  explanation: string;
}

export interface BrightMomentItem {
  id: string;
  title: string;
  category: string;
  emotional_category: string | null;
  score: number;
  start_ts: number;
  end_ts: number;
  start_iso: string;
  end_iso: string;
  participants: string[];
  reason: string;
  keywords: string[];
  triggered_metrics: SignalContribution[];
  score_explanation: string;
  preview_messages: ContextMessageItem[];
  context_before: ContextMessageItem[];
  context_after: ContextMessageItem[];
  source_message_ids: string[];
  anchor_seq: number | null;
}

export interface RecurringPhraseItem {
  phrase: string;
  count: number;
  scope: "single_participant" | "shared_both" | "group_recurring";
  participants: string[];
  note: string;
}

export interface BrightMomentsReport {
  chat_id: string;
  total_detected: number;
  tfidf_grouping: string;
  moments: BrightMomentItem[];
  tfidf_periods: { period: string; terms: { term: string; score: number }[] }[];
  recurring_phrases: RecurringPhraseItem[];
  disclaimer: string;
}

export interface OverviewPayload {
  chat: ChatMetadata;
  statistics: StatisticsReport;
  sessions_summary: {
    total_sessions: number;
    avg_duration_seconds: number;
    median_duration_seconds: number;
    longest_session: SessionItem | null;
    longest_pause_seconds: number;
  };
  periods: PeriodOfDayStats[];
  daily_timeline: { date: string; count: number; by_sender: Record<string, number> }[];
  monthly_distribution: { month: string; count: number }[];
  streaks: {
    shared_any: StreakSummary;
    joint_all: StreakSummary;
  };
  top_words: WordFreqItem[];
  top_emojis: WordFreqItem[];
  top_bright_moments: BrightMomentItem[];
}

export interface ExplorerMessage {
  seq: number;
  id: string;
  source_message_id: string;
  message_type: "message" | "service";
  sender_id: string | null;
  sender_name: string;
  timestamp_iso: string;
  timestamp_unix: number;
  local_date: string;
  text: string;
  has_text: boolean;
  char_count: number;
  word_count: number;
  media_type: string | null;
  is_forwarded: boolean;
  forwarded_from: string | null;
  reply_to_message_id: string | null;
  service_action: string | null;
  reply_preview?: {
    source_message_id: string;
    sender_name: string;
    text: string;
    media_type: string | null;
    seq: number;
  };
}

export interface ExplorerResponse {
  items: ExplorerMessage[];
  total: number;
  offset: number;
  limit: number;
  highlight_seq: number | null;
}

export interface AnalyzerConfig {
  sessions: {
    default_gap_hours: number;
    preset_gap_hours: number[];
  };
  time_analysis: {
    periods: Record<string, { start_hour: number; end_hour: number; label: string }>;
    timezone_offset_minutes: number | null;
  };
  text_analysis: {
    top_words_limit: number;
    top_ngrams_limit: number;
    top_emojis_limit: number;
    min_word_length: number;
    use_lemmatization: boolean;
    remove_stopwords: boolean;
    languages: string[];
  };
  bright_moments: {
    window_minutes: number;
    session_gap_hours: number;
    z_score_threshold: number;
    min_long_message_chars: number;
    long_message_z_threshold: number;
    fast_reply_threshold_sec: number;
    min_fast_reply_streak: number;
    pause_rekindle_hours: number;
    min_emoji_burst: number;
    min_exclamation_burst: number;
    caps_ratio_threshold: number;
    min_caps_length: number;
    context_window_messages: number;
    top_n: number;
    merge_overlap_minutes: number;
    tfidf_grouping: "day" | "week" | "month" | "session";
    tfidf_top_terms_per_period: number;
    sentiment_window_messages: number;
    sentiment_threshold: number;
    signal_weights: Record<string, number>;
    correlation_dampening: number;
  };
  performance: {
    import_batch_size: number;
    explorer_default_page_size: number;
  };
}
