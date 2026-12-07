import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import App from "@/App";
import { api } from "@/services/api";

vi.mock("@/charts/EChartBox", () => ({
  EChartBox: ({ height }: { height?: number }) => (
    <div data-testid="echart-box" style={{ height }} />
  ),
}));

describe("Telegram Analyzer UI", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    const store = new Map<string, string>();
    Object.defineProperty(window, "localStorage", {
      configurable: true,
      value: {
        getItem: (key: string) => store.get(key) ?? null,
        setItem: (key: string, value: string) => {
          store.set(key, String(value));
        },
        removeItem: (key: string) => {
          store.delete(key);
        },
        clear: () => {
          store.clear();
        },
      },
    });
  });

  it("renders empty onboarding state when no chats are loaded", async () => {
    vi.spyOn(api, "listChats").mockResolvedValueOnce([]);
    render(<App />);
    await waitFor(() => {
      expect(screen.getByText(/Добро пожаловать в Telegram Analyzer/i)).toBeInTheDocument();
    });
    expect(screen.getByText(/Импортировать Telegram JSON/i)).toBeInTheDocument();
  });

  it("renders Overview Bento KPIs when a chat is selected", async () => {
    vi.spyOn(api, "listChats").mockResolvedValueOnce([
      {
        id: "chat1",
        name: "Alice & Bob",
        chat_type: "personal_chat",
        source_format: "telegram_json",
        imported_at: "2026-01-01T00:00:00Z",
        first_message_ts: 1700000000,
        last_message_ts: 1700100000,
        first_message_iso: "2023-11-14T22:13:20Z",
        last_message_iso: "2023-11-16T02:00:00Z",
        total_messages: 120,
        service_messages: 2,
        participants: [
          { sender_id: "u1", sender_name: "Alice", message_count: 72, percentage: 60 },
          { sender_id: "u2", sender_name: "Bob", message_count: 48, percentage: 40 },
        ],
        warnings_count: 0,
        import_warnings: [],
      },
    ]);

    vi.spyOn(api, "getOverview").mockResolvedValueOnce({
      chat: {
        id: "chat1",
        name: "Alice & Bob",
        chat_type: "personal_chat",
        source_format: "telegram_json",
        imported_at: "2026-01-01T00:00:00Z",
        first_message_ts: 1700000000,
        last_message_ts: 1700100000,
        first_message_iso: "2023-11-14T22:13:20Z",
        last_message_iso: "2023-11-16T02:00:00Z",
        total_messages: 120,
        service_messages: 2,
        participants: [],
        warnings_count: 0,
        import_warnings: [],
      },
      statistics: {
        chat_id: "chat1",
        total_user_messages: 120,
        total_text_messages: 110,
        total_media_only_messages: 10,
        total_service_messages: 2,
        total_words: 840,
        total_chars: 4500,
        avg_message_length_chars: 40.9,
        avg_words_per_message: 7.6,
        longest_message_chars: 320,
        longest_message_preview: "Test",
        longest_message_source_id: "12",
        longest_message_sender: "Alice",
        active_days: 5,
        calendar_days_span: 6,
        avg_messages_per_active_day: 24,
        avg_messages_per_calendar_day: 20,
        first_message_iso: null,
        last_message_iso: null,
        participants: [
          {
            sender_id: "u1",
            sender_name: "Alice",
            message_count: 72,
            percentage: 60,
            text_message_count: 68,
            media_only_count: 4,
            word_count: 500,
            char_count: 2700,
            avg_message_length_chars: 39.7,
            avg_words_per_message: 7.35,
            longest_message_chars: 320,
            longest_message_id: "chat1:12",
            longest_message_source_id: "12",
            active_days: 5,
            forwarded_count: 1,
            reply_count: 4,
            media_breakdown: {},
          },
          {
            sender_id: "u2",
            sender_name: "Bob",
            message_count: 48,
            percentage: 40,
            text_message_count: 42,
            media_only_count: 6,
            word_count: 340,
            char_count: 1800,
            avg_message_length_chars: 42.8,
            avg_words_per_message: 8.1,
            longest_message_chars: 150,
            longest_message_id: "chat1:15",
            longest_message_source_id: "15",
            active_days: 4,
            forwarded_count: 0,
            reply_count: 2,
            media_breakdown: {},
          },
        ],
        comparison: {
          leader_id: "u1",
          leader_name: "Alice",
          message_diff: 24,
          percentage_point_diff: 20,
          word_diff: 160,
        },
      },
      sessions_summary: {
        total_sessions: 7,
        avg_duration_seconds: 1200,
        median_duration_seconds: 900,
        longest_session: null,
        longest_pause_seconds: 18000,
      },
      periods: [
        {
          key: "morning",
          label: "Утро",
          message_count: 40,
          percentage: 33.3,
          sessions_started: 2,
          avg_session_duration_seconds: 900,
          participant_counts: {},
          most_active_weekday: "Пн",
        },
      ],
      daily_timeline: [{ date: "2023-11-15", count: 50, by_sender: { Alice: 30, Bob: 20 } }],
      monthly_distribution: [{ month: "2023-11", count: 120 }],
      streaks: {
        shared_any: {
          mode: "shared_any",
          description: "desc",
          current_streak: 4,
          max_streak: 4,
          active_days: 5,
          longest_break_days: 1,
          longest_break_start: null,
          longest_break_end: null,
          history: [],
        },
        joint_all: {
          mode: "joint_all",
          description: "desc",
          current_streak: 3,
          max_streak: 3,
          active_days: 4,
          longest_break_days: 1,
          longest_break_start: null,
          longest_break_end: null,
          history: [],
        },
      },
      top_words: [{ term: "привет", count: 15, share: 3.1 }],
      top_emojis: [],
      top_bright_moments: [],
    });

    render(<App />);
    await waitFor(() => {
      expect(screen.getByText("Всего сообщений")).toBeInTheDocument();
    });
    expect(screen.getByText("Сравнение участников")).toBeInTheDocument();
    expect(screen.getByText("Alice")).toBeInTheDocument();
    expect(screen.getByText("привет")).toBeInTheDocument();
  });

  it("navigates to Bright Moments and opens moment details", async () => {
    vi.spyOn(api, "listChats").mockResolvedValueOnce([
      {
        id: "chat1",
        name: "Alice & Bob",
        chat_type: "personal_chat",
        source_format: "telegram_json",
        imported_at: "2026-01-01T00:00:00Z",
        first_message_ts: 1700000000,
        last_message_ts: 1700100000,
        first_message_iso: "2023-11-14T22:13:20Z",
        last_message_iso: "2023-11-16T02:00:00Z",
        total_messages: 120,
        service_messages: 2,
        participants: [{ sender_id: "u1", sender_name: "Alice", message_count: 120, percentage: 100 }],
        warnings_count: 0,
        import_warnings: [],
      },
    ]);
    vi.spyOn(api, "getOverview").mockResolvedValue({
      chat: {
        id: "chat1",
        name: "Alice & Bob",
        chat_type: "personal_chat",
        source_format: "telegram_json",
        imported_at: "2026-01-01T00:00:00Z",
        first_message_ts: null,
        last_message_ts: null,
        first_message_iso: null,
        last_message_iso: null,
        total_messages: 120,
        service_messages: 2,
        participants: [],
        warnings_count: 0,
        import_warnings: [],
      },
      statistics: {
        chat_id: "chat1",
        total_user_messages: 120,
        total_text_messages: 120,
        total_media_only_messages: 0,
        total_service_messages: 0,
        total_words: 500,
        total_chars: 2500,
        avg_message_length_chars: 20,
        avg_words_per_message: 4,
        longest_message_chars: 100,
        longest_message_preview: "Hi",
        longest_message_source_id: "1",
        longest_message_sender: "Alice",
        active_days: 5,
        calendar_days_span: 5,
        avg_messages_per_active_day: 24,
        avg_messages_per_calendar_day: 24,
        first_message_iso: null,
        last_message_iso: null,
        participants: [],
        comparison: {
          leader_id: null,
          leader_name: null,
          message_diff: 0,
          percentage_point_diff: 0,
          word_diff: 0,
        },
      },
      sessions_summary: {
        total_sessions: 3,
        avg_duration_seconds: 600,
        median_duration_seconds: 600,
        longest_session: null,
        longest_pause_seconds: 3600,
      },
      periods: [],
      daily_timeline: [],
      monthly_distribution: [],
      streaks: {
        shared_any: {
          mode: "shared_any",
          description: "",
          current_streak: 2,
          max_streak: 2,
          active_days: 5,
          longest_break_days: 0,
          longest_break_start: null,
          longest_break_end: null,
          history: [],
        },
        joint_all: {
          mode: "joint_all",
          description: "",
          current_streak: 2,
          max_streak: 2,
          active_days: 5,
          longest_break_days: 0,
          longest_break_start: null,
          longest_break_end: null,
          history: [],
        },
      },
      top_words: [],
      top_emojis: [],
      top_bright_moments: [],
    });
    vi.spyOn(api, "getBrightMoments").mockResolvedValue({
      chat_id: "chat1",
      total_detected: 1,
      tfidf_grouping: "week",
      moments: [
        {
          id: "m1",
          title: "Всплеск активности (15 сообщ.)",
          category: "Activity Spike",
          emotional_category: "Excitement",
          score: 84.5,
          start_ts: 1700000000,
          end_ts: 1700000300,
          start_iso: "2023-11-14T22:13:20Z",
          end_iso: "2023-11-14T22:18:20Z",
          participants: ["Alice"],
          reason: "Высокий Z-score=3.1",
          keywords: ["победа"],
          triggered_metrics: [
            {
              signal_type: "activity_spike",
              label: "Всплеск интенсивности",
              raw_value: 3.1,
              normalized_score: 0.85,
              weight: 1.0,
              explanation: "Z=3.1",
            },
          ],
          score_explanation: "Итоговый Score 84.5/100",
          preview_messages: [
            {
              seq: 10,
              source_message_id: "10",
              sender_id: "u1",
              sender_name: "Alice",
              timestamp_iso: "2023-11-14T22:14:00Z",
              text: "Ура, победа!",
              media_type: null,
              is_event_message: true,
            },
          ],
          context_before: [],
          context_after: [],
          source_message_ids: ["10"],
          anchor_seq: 10,
        },
      ],
      tfidf_periods: [],
      recurring_phrases: [],
      disclaimer: "Эвристическая оценка",
    });

    render(<App />);
    await waitFor(() => expect(screen.getByText("Яркие моменты")).toBeInTheDocument());
    fireEvent.click(screen.getByText("Яркие моменты"));

    await waitFor(() => {
      expect(screen.getByText("Всплеск активности (15 сообщ.)")).toBeInTheDocument();
      expect(screen.getByText("Мин. балл: 0")).toBeInTheDocument();
      expect(screen.getByText("Балл")).toBeInTheDocument();
      expect(screen.getAllByText("Всплеск активности").length).toBeGreaterThanOrEqual(2);
      expect(screen.getAllByText("Воодушевление").length).toBeGreaterThanOrEqual(2);
    });
    fireEvent.click(screen.getByText("Всплеск активности (15 сообщ.)"));
    await waitFor(() => {
      expect(screen.getByText("Перейти к исходному сообщению")).toBeInTheDocument();
      expect(screen.getByText("Балл 84.5")).toBeInTheDocument();
    });
  });

  it("switches UI language between Russian and English in Settings and updates pages", async () => {
    vi.spyOn(api, "listChats").mockResolvedValue([
      {
        id: "chat1",
        name: "Alice & Bob",
        chat_type: "personal_chat",
        source_format: "telegram_json",
        imported_at: "2026-01-01T00:00:00Z",
        first_message_ts: 1700000000,
        last_message_ts: 1700100000,
        first_message_iso: "2023-11-14T22:13:20Z",
        last_message_iso: "2023-11-16T02:00:00Z",
        total_messages: 120,
        service_messages: 2,
        participants: [
          { sender_id: "u1", sender_name: "Alice", message_count: 120, percentage: 100 },
        ],
        warnings_count: 0,
        import_warnings: [],
      },
    ]);
    vi.spyOn(api, "getConfig").mockResolvedValue({
      sessions: { default_gap_hours: 4, preset_gap_hours: [2, 4, 6, 12] },
      time_analysis: { periods: {}, timezone_offset_minutes: null },
      text_analysis: {
        top_words_limit: 50,
        top_ngrams_limit: 20,
        top_emojis_limit: 24,
        min_word_length: 2,
        use_lemmatization: true,
        remove_stopwords: true,
        languages: ["ru", "uk", "en"],
      },
      bright_moments: {
        window_minutes: 30,
        session_gap_hours: 4,
        z_score_threshold: 2.2,
        min_long_message_chars: 180,
        long_message_z_threshold: 2.0,
        fast_reply_threshold_sec: 20,
        min_fast_reply_streak: 5,
        pause_rekindle_hours: 24,
        min_emoji_burst: 4,
        min_exclamation_burst: 4,
        caps_ratio_threshold: 0.7,
        min_caps_length: 12,
        context_window_messages: 3,
        top_n: 40,
        merge_overlap_minutes: 20,
        tfidf_grouping: "week",
        tfidf_top_terms_per_period: 8,
        sentiment_window_messages: 5,
        sentiment_threshold: 1.5,
        signal_weights: {},
        correlation_dampening: 0.85,
      },
      performance: {
        import_batch_size: 2000,
        explorer_default_page_size: 100,
      },
    });
    vi.spyOn(api, "getOverview").mockResolvedValue({
      chat: {
        id: "chat1",
        name: "Alice & Bob",
        chat_type: "personal_chat",
        source_format: "telegram_json",
        imported_at: "2026-01-01T00:00:00Z",
        first_message_ts: null,
        last_message_ts: null,
        first_message_iso: null,
        last_message_iso: null,
        total_messages: 120,
        service_messages: 0,
        participants: [],
        warnings_count: 0,
        import_warnings: [],
      },
      statistics: {
        chat_id: "chat1",
        total_user_messages: 120,
        total_text_messages: 120,
        total_media_only_messages: 0,
        total_service_messages: 0,
        total_words: 500,
        total_chars: 2500,
        avg_message_length_chars: 20,
        avg_words_per_message: 4,
        longest_message_chars: 100,
        longest_message_preview: "Hi",
        longest_message_source_id: "1",
        longest_message_sender: "Alice",
        active_days: 5,
        calendar_days_span: 5,
        avg_messages_per_active_day: 24,
        avg_messages_per_calendar_day: 24,
        first_message_iso: null,
        last_message_iso: null,
        participants: [],
        comparison: {
          leader_id: null,
          leader_name: null,
          message_diff: 0,
          percentage_point_diff: 0,
          word_diff: 0,
        },
      },
      sessions_summary: {
        total_sessions: 3,
        avg_duration_seconds: 600,
        median_duration_seconds: 600,
        longest_session: null,
        longest_pause_seconds: 3600,
      },
      periods: [],
      daily_timeline: [],
      monthly_distribution: [],
      streaks: {
        shared_any: {
          mode: "shared_any",
          description: "",
          current_streak: 2,
          max_streak: 2,
          active_days: 5,
          longest_break_days: 0,
          longest_break_start: null,
          longest_break_end: null,
          history: [],
        },
        joint_all: {
          mode: "joint_all",
          description: "",
          current_streak: 2,
          max_streak: 2,
          active_days: 5,
          longest_break_days: 0,
          longest_break_start: null,
          longest_break_end: null,
          history: [],
        },
      },
      top_words: [],
      top_emojis: [],
      top_bright_moments: [],
    });
    vi.spyOn(api, "getTextAnalysis").mockResolvedValue({
      chat_id: "chat1",
      mode: "normalized",
      lemmatizer_backend: "pymorphy3",
      total_tokens: 100,
      unique_tokens: 40,
      top_words: [{ term: "hello", count: 10, share: 10 }],
      top_bigrams: [],
      top_trigrams: [],
      top_emojis: [],
      repeated_expressions: [],
      participant_vocabularies: [],
    });
    vi.spyOn(api, "getMessages").mockResolvedValue({
      total: 0,
      offset: 0,
      limit: 100,
      highlight_seq: null,
      items: [],
    });

    render(<App />);
    await waitFor(() => expect(screen.getByText("Настройки")).toBeInTheDocument());
    expect(screen.getByText("Тёмная тема")).toBeInTheDocument();
    expect(screen.getByText("Чаты")).toBeInTheDocument();

    fireEvent.click(screen.getByText("Настройки"));
    await waitFor(() => {
      expect(screen.getByText("Язык интерфейса / Language")).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole("button", { name: "English" }));
    await waitFor(() => {
      expect(screen.getByText("Interface Language / Язык интерфейса")).toBeInTheDocument();
      expect(screen.getByText("Save settings")).toBeInTheDocument();
      expect(screen.getByText("Dark mode")).toBeInTheDocument();
      expect(screen.getByText("Chats")).toBeInTheDocument();
      expect(screen.getByText("Overview")).toBeInTheDocument();
    });

    fireEvent.click(screen.getByText("Words & Phrases"));
    await waitFor(() => {
      expect(screen.getByText("Word & Phrase Frequency Analysis")).toBeInTheDocument();
      expect(screen.getByText("Popular bigrams")).toBeInTheDocument();
    });

    fireEvent.click(screen.getByText("Message Explorer"));
    await waitFor(() => {
      expect(screen.getByText("Message Explorer — Search & History")).toBeInTheDocument();
      expect(screen.getByText("No messages match the current filters.")).toBeInTheDocument();
    });
  });
});
