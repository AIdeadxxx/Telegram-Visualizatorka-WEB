import React, { useEffect, useState } from "react";
import {
  Calendar,
  ExternalLink,
  Filter,
  Info,
  Repeat,
  Sparkles,
  Tag,
  X,
} from "lucide-react";
import { BentoCard } from "@/components/BentoCard";
import { api } from "@/services/api";
import { useAppStore } from "@/store/useAppStore";
import type { BrightMomentItem, BrightMomentsReport } from "@/types/analytics";
import { formatDateTime } from "@/utils/format";

export const BrightMomentsPage: React.FC = () => {
  const { activeChatId, activeChat, jumpToMessage } = useAppStore();
  const [report, setReport] = useState<BrightMomentsReport | null>(null);
  const [loading, setLoading] = useState(false);

  const [category, setCategory] = useState("");
  const [emotionalCategory, setEmotionalCategory] = useState("");
  const [participant, setParticipant] = useState("");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [minScore, setMinScore] = useState(0);
  const [sortBy, setSortBy] = useState<"score" | "date">("score");
  const [selected, setSelected] = useState<BrightMomentItem | null>(null);
  const [tab, setTab] = useState<"moments" | "tfidf" | "phrases">("moments");

  useEffect(() => {
    if (!activeChatId) return;
    setLoading(true);
    api
      .getBrightMoments(activeChatId, {
        category: category || undefined,
        emotional_category: emotionalCategory || undefined,
        participant: participant || undefined,
        date_from: dateFrom || undefined,
        date_to: dateTo || undefined,
        min_score: minScore > 0 ? minScore : undefined,
        sort_by: sortBy,
      })
      .then(setReport)
      .finally(() => setLoading(false));
  }, [
    activeChatId,
    category,
    emotionalCategory,
    participant,
    dateFrom,
    dateTo,
    minScore,
    sortBy,
  ]);

  if (!report && loading) {
    return (
      <div className="h-64 animate-pulse rounded-[14px] border border-[var(--border-subtle)] bg-[var(--bg-surface)]" />
    );
  }

  return (
    <div className="space-y-4">
      {/* Header + Subtabs */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="inline-flex rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-1 text-xs">
          <button
            onClick={() => setTab("moments")}
            className={`rounded-lg px-3.5 py-1.5 font-medium transition-colors ${
              tab === "moments"
                ? "bg-[var(--accent-pill)] text-[var(--accent-pill-text)] font-semibold"
                : "text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
            }`}
          >
            Яркие моменты ({report?.moments.length ?? 0})
          </button>
          <button
            onClick={() => setTab("tfidf")}
            className={`rounded-lg px-3.5 py-1.5 font-medium transition-colors ${
              tab === "tfidf"
                ? "bg-[var(--accent-pill)] text-[var(--accent-pill-text)] font-semibold"
                : "text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
            }`}
          >
            TF-IDF по периодам ({report?.tfidf_periods.length ?? 0})
          </button>
          <button
            onClick={() => setTab("phrases")}
            className={`rounded-lg px-3.5 py-1.5 font-medium transition-colors ${
              tab === "phrases"
                ? "bg-[var(--accent-pill)] text-[var(--accent-pill-text)] font-semibold"
                : "text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
            }`}
          >
            Повторяющиеся фразы ({report?.recurring_phrases.length ?? 0})
          </button>
        </div>

        {report && (
          <div className="flex items-center gap-1.5 rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] px-3 py-1.5 text-[11px] text-[var(--text-muted)]">
            <Info className="h-3.5 w-3.5 shrink-0 text-[var(--accent-soft)]" />
            <span>{report.disclaimer}</span>
          </div>
        )}
      </div>

      {tab === "moments" && (
        <>
          {/* Filter Bar */}
          <BentoCard title="Фильтры и сортировка" icon={<Filter className="h-4 w-4" />}>
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-6">
              <select
                value={category}
                onChange={(e) => setCategory(e.target.value)}
                className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-elevated)] px-2.5 py-2 text-xs"
              >
                <option value="">Все типы событий</option>
                <option value="Composite Highlight">Комбинированный сигнал</option>
                <option value="Activity Spike">Всплеск активности</option>
                <option value="Fast Exchange">Быстрые ответы</option>
                <option value="Rekindle">Возобновление после паузы</option>
                <option value="Long Message">Длинное сообщение</option>
                <option value="Expressive">Экспрессия / Эмодзи</option>
                <option value="Emotional Peak">Эмоциональный пик</option>
                <option value="Unique Vocabulary">Уникальная лексика (TF-IDF)</option>
              </select>

              <select
                value={emotionalCategory}
                onChange={(e) => setEmotionalCategory(e.target.value)}
                className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-elevated)] px-2.5 py-2 text-xs"
              >
                <option value="">Любая тональность</option>
                <option value="Positive Peak">Positive Peak</option>
                <option value="Negative Peak">Negative Peak</option>
                <option value="Excitement">Excitement</option>
                <option value="Tension">Tension</option>
                <option value="Humor">Humor</option>
              </select>

              <select
                value={participant}
                onChange={(e) => setParticipant(e.target.value)}
                className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-elevated)] px-2.5 py-2 text-xs"
              >
                <option value="">Все участники</option>
                {activeChat?.participants.map((p) => (
                  <option key={p.sender_id} value={p.sender_name}>
                    {p.sender_name}
                  </option>
                ))}
              </select>

              <input
                type="date"
                value={dateFrom}
                onChange={(e) => setDateFrom(e.target.value)}
                className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-elevated)] px-2.5 py-2 text-xs"
                title="Дата с"
              />
              <input
                type="date"
                value={dateTo}
                onChange={(e) => setDateTo(e.target.value)}
                className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-elevated)] px-2.5 py-2 text-xs"
                title="Дата по"
              />

              <div className="flex items-center gap-2">
                <select
                  value={sortBy}
                  onChange={(e) => setSortBy(e.target.value as "score" | "date")}
                  className="w-full rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-elevated)] px-2.5 py-2 text-xs"
                >
                  <option value="score">Сначала яркие (Score)</option>
                  <option value="date">Сначала новые (Дата)</option>
                </select>
              </div>
            </div>

            <div className="mt-3 flex items-center gap-3 text-xs text-[var(--text-secondary)]">
              <span>Мин. Score: {minScore}</span>
              <input
                type="range"
                min={0}
                max={90}
                step={5}
                value={minScore}
                onChange={(e) => setMinScore(Number(e.target.value))}
                className="accent-[var(--accent-primary)]"
              />
              {(category || emotionalCategory || participant || dateFrom || dateTo || minScore > 0) && (
                <button
                  onClick={() => {
                    setCategory("");
                    setEmotionalCategory("");
                    setParticipant("");
                    setDateFrom("");
                    setDateTo("");
                    setMinScore(0);
                  }}
                  className="text-[var(--accent-soft)] hover:underline"
                >
                  Сбросить фильтры
                </button>
              )}
            </div>
          </BentoCard>

          {/* Cards Grid */}
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            {report?.moments.map((m) => (
              <div
                key={m.id}
                onClick={() => setSelected(m)}
                className="cursor-pointer rounded-[14px] border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-5 transition-all hover:border-[var(--border-accent)] hover:bg-[var(--bg-elevated)]"
              >
                <div className="flex items-start justify-between gap-3">
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-1.5">
                      <span className="rounded-md bg-[var(--accent-tint)] px-2 py-0.5 text-[10px] font-semibold text-[var(--accent-soft)]">
                        {m.category}
                      </span>
                      {m.emotional_category && (
                        <span className="rounded-md border border-[var(--border-subtle)] bg-[var(--bg-elevated)] px-2 py-0.5 text-[10px] font-medium text-[var(--text-secondary)]">
                          {m.emotional_category}
                        </span>
                      )}
                    </div>
                    <h3 className="mt-2 truncate text-sm font-semibold text-[var(--text-primary)]">
                      {m.title}
                    </h3>
                  </div>

                  <div className="shrink-0 rounded-xl bg-[var(--accent-primary)] px-2.5 py-1 text-center text-white">
                    <div className="text-[9px] uppercase opacity-80">Score</div>
                    <div className="font-mono text-sm font-bold leading-none">{m.score}</div>
                  </div>
                </div>

                <div className="mt-2 flex items-center gap-1.5 text-[11px] text-[var(--text-muted)]">
                  <Calendar className="h-3.5 w-3.5" />
                  <span>{formatDateTime(m.start_iso)}</span>
                  <span>·</span>
                  <span className="truncate">{m.participants.join(", ")}</span>
                </div>

                <p className="mt-2.5 line-clamp-2 text-xs leading-relaxed text-[var(--text-secondary)]">
                  {m.reason}
                </p>

                {m.keywords.length > 0 && (
                  <div className="mt-3 flex flex-wrap gap-1.5">
                    {m.keywords.slice(0, 5).map((kw) => (
                      <span
                        key={kw}
                        className="rounded-md border border-[var(--border-subtle)] bg-[var(--bg-elevated)] px-2 py-0.5 text-[10px] text-[var(--text-secondary)]"
                      >
                        #{kw}
                      </span>
                    ))}
                  </div>
                )}

                {m.preview_messages.length > 0 && (
                  <div className="mt-3 space-y-1 rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-canvas)]/60 p-3 text-xs">
                    {m.preview_messages.slice(0, 2).map((pm) => (
                      <div key={pm.seq} className="truncate">
                        <span className="font-semibold text-[var(--accent-soft)]">
                          {pm.sender_name}:{" "}
                        </span>
                        <span className="text-[var(--text-secondary)]">
                          {pm.text || `[${pm.media_type ?? "медиа"}]`}
                        </span>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>

          {report && report.moments.length === 0 && (
            <BentoCard>
              <div className="py-10 text-center text-sm text-[var(--text-muted)]">
                По выбранным фильтрам яркие моменты не найдены. Попробуйте снизить порог Score или сбросить фильтры.
              </div>
            </BentoCard>
          )}
        </>
      )}

      {tab === "tfidf" && (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
          {report?.tfidf_periods.map((p) => (
            <BentoCard
              key={p.period}
              title={`Период: ${p.period}`}
              icon={<Tag className="h-4 w-4" />}
            >
              <div className="flex flex-wrap gap-1.5">
                {p.terms.map((t) => (
                  <span
                    key={t.term}
                    className="rounded-lg border border-[var(--border-accent)] bg-[var(--accent-tint)] px-2.5 py-1 text-xs text-[var(--accent-soft)]"
                  >
                    {t.term}{" "}
                    <span className="font-mono text-[10px] opacity-75">
                      {t.score.toFixed(2)}
                    </span>
                  </span>
                ))}
              </div>
            </BentoCard>
          ))}
        </div>
      )}

      {tab === "phrases" && (
        <BentoCard
          title="Повторяющиеся фразы и потенциальные локальные мемы"
          subtitle="Повторяемость сама по себе не доказывает наличие шутки; учитывается охват участников"
          icon={<Repeat className="h-4 w-4" />}
        >
          <div className="space-y-2.5">
            {report?.recurring_phrases.map((rp) => (
              <div
                key={rp.phrase}
                className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-elevated)] px-4 py-3 text-xs"
              >
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-semibold text-[var(--text-primary)]">
                      «{rp.phrase}»
                    </span>
                    <span className="rounded bg-[var(--accent-tint)] px-2 py-0.5 text-[10px] text-[var(--accent-soft)]">
                      {rp.scope === "shared_both"
                        ? "Общая фраза"
                        : rp.scope === "single_participant"
                        ? "Характерно для 1 участника"
                        : "Групповой паттерн"}
                    </span>
                  </div>
                  <div className="mt-1 text-[11px] text-[var(--text-muted)]">{rp.note}</div>
                </div>
                <div className="font-mono text-sm font-bold text-[var(--accent-soft)]">
                  {rp.count}×
                </div>
              </div>
            ))}
          </div>
        </BentoCard>
      )}

      {/* Detail Modal */}
      {selected && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4"
          onClick={() => setSelected(null)}
        >
          <div
            onClick={(e) => e.stopPropagation()}
            className="flex max-h-[90vh] w-full max-w-3xl flex-col rounded-2xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] shadow-2xl"
          >
            <div className="flex items-start justify-between gap-4 border-b border-[var(--border-subtle)] p-5">
              <div>
                <div className="flex items-center gap-2">
                  <Sparkles className="h-4 w-4 text-[var(--accent-soft)]" />
                  <span className="text-xs font-semibold text-[var(--accent-soft)]">
                    {selected.category}
                  </span>
                  {selected.emotional_category && (
                    <span className="rounded bg-[var(--bg-elevated)] px-2 py-0.5 text-[11px] text-[var(--text-secondary)]">
                      {selected.emotional_category}
                    </span>
                  )}
                  <span className="rounded bg-[var(--accent-primary)] px-2 py-0.5 font-mono text-[11px] font-bold text-white">
                    Score {selected.score}
                  </span>
                </div>
                <h2 className="mt-1.5 text-lg font-bold">{selected.title}</h2>
                <div className="mt-1 text-xs text-[var(--text-muted)]">
                  {formatDateTime(selected.start_iso)} — {formatDateTime(selected.end_iso)} ·
                  Участники: {selected.participants.join(", ")}
                </div>
              </div>
              <button
                onClick={() => setSelected(null)}
                className="rounded-lg p-1.5 text-[var(--text-secondary)] hover:bg-[var(--bg-hover)]"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            <div className="flex-1 overflow-y-auto p-5 space-y-5">
              {/* Signals breakdown */}
              <div className="rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-elevated)] p-4">
                <div className="text-xs font-semibold text-[var(--text-primary)]">
                  Сработавшие показатели и расчёт Score
                </div>
                <p className="mt-1 text-xs text-[var(--text-secondary)]">
                  {selected.score_explanation}
                </p>
                <div className="mt-3 space-y-2">
                  {selected.triggered_metrics.map((tm) => (
                    <div
                      key={tm.signal_type}
                      className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-2.5 text-xs"
                    >
                      <div className="flex items-center justify-between font-medium">
                        <span className="text-[var(--accent-soft)]">{tm.label}</span>
                        <span className="font-mono text-[11px] text-[var(--text-muted)]">
                          raw={tm.raw_value} · norm={tm.normalized_score} · вес={tm.weight}
                        </span>
                      </div>
                      <div className="mt-1 text-[var(--text-secondary)]">{tm.explanation}</div>
                    </div>
                  ))}
                </div>
              </div>

              {/* Context before + Event + Context after */}
              <div className="space-y-2">
                <div className="text-xs font-semibold text-[var(--text-primary)]">
                  Контекст переписки (до, событие и после)
                </div>

                {[...selected.context_before, ...selected.preview_messages, ...selected.context_after].map(
                  (msg) => (
                    <div
                      key={`${msg.seq}-${msg.is_event_message}`}
                      className={`rounded-xl border p-3 text-xs ${
                        msg.is_event_message
                          ? "border-[var(--border-accent)] bg-[var(--accent-tint)]"
                          : "border-[var(--border-subtle)] bg-[var(--bg-elevated)] opacity-80"
                      }`}
                    >
                      <div className="flex items-center justify-between text-[11px]">
                        <span className="font-semibold text-[var(--text-primary)]">
                          {msg.sender_name}
                          {msg.is_event_message && (
                            <span className="ml-2 rounded bg-[var(--accent-primary)] px-1.5 py-0.5 text-[9px] text-white">
                              Событие
                            </span>
                          )}
                        </span>
                        <span className="font-mono text-[var(--text-muted)]">
                          {formatDateTime(msg.timestamp_iso)}
                        </span>
                      </div>
                      <div className="mt-1 whitespace-pre-wrap text-[var(--text-secondary)]">
                        {msg.text || `[${msg.media_type ?? "вложение"}]`}
                      </div>
                    </div>
                  )
                )}
              </div>
            </div>

            <div className="flex items-center justify-end gap-2 border-t border-[var(--border-subtle)] p-4">
              <button
                onClick={() => setSelected(null)}
                className="rounded-xl border border-[var(--border-subtle)] px-4 py-2 text-xs text-[var(--text-secondary)] hover:bg-[var(--bg-hover)]"
              >
                Закрыть
              </button>
              <button
                onClick={() => {
                  const targetSeq =
                    selected.anchor_seq ?? selected.preview_messages[0]?.seq;
                  const targetSource = selected.source_message_ids[0];
                  setSelected(null);
                  jumpToMessage({
                    aroundSeq: targetSeq,
                    aroundSourceId: targetSource,
                  });
                }}
                className="inline-flex items-center gap-2 rounded-xl bg-[var(--accent-primary)] px-4 py-2 text-xs font-semibold text-white hover:opacity-90"
              >
                <span>Перейти к исходному сообщению</span>
                <ExternalLink className="h-3.5 w-3.5" />
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
