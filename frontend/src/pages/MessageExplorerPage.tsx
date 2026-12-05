import React, { useCallback, useEffect, useRef, useState } from "react";
import { useVirtualizer } from "@tanstack/react-virtual";
import {
  ChevronLeft,
  ChevronRight,
  CornerUpLeft,
  Forward,
  Paperclip,
  RotateCcw,
  Search,
} from "lucide-react";
import { BentoCard } from "@/components/BentoCard";
import { api } from "@/services/api";
import { useAppStore } from "@/store/useAppStore";
import type { ExplorerMessage } from "@/types/analytics";
import { formatDateTime, formatNumber } from "@/utils/format";

const PAGE_SIZE = 100;

export const MessageExplorerPage: React.FC = () => {
  const { activeChatId, activeChat, explorerTarget } = useAppStore();

  const [messages, setMessages] = useState<ExplorerMessage[]>([]);
  const [total, setTotal] = useState(0);
  const [offset, setOffset] = useState(0);
  const [highlightSeq, setHighlightSeq] = useState<number | null>(null);
  const [loading, setLoading] = useState(false);

  // Filters
  const [q, setQ] = useState("");
  const [senderId, setSenderId] = useState("");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [contentType, setContentType] = useState("");
  const [includeService, setIncludeService] = useState(false);
  const [contextMode, setContextMode] = useState(false);

  const parentRef = useRef<HTMLDivElement | null>(null);

  const fetchPage = useCallback(
    async (opts: {
      nextOffset?: number;
      aroundSeq?: number;
      aroundSourceId?: string;
      overrideQ?: string;
    }) => {
      if (!activeChatId) return;
      setLoading(true);
      try {
        const res = await api.getMessages(activeChatId, {
          q: opts.overrideQ !== undefined ? opts.overrideQ : q || undefined,
          sender_id: senderId || undefined,
          date_from: dateFrom || undefined,
          date_to: dateTo || undefined,
          content_type: contentType || undefined,
          include_service: includeService,
          around_seq: opts.aroundSeq,
          around_source_id: opts.aroundSourceId,
          limit: PAGE_SIZE,
          offset: opts.nextOffset ?? 0,
        });
        setMessages(res.items);
        setTotal(res.total);
        setOffset(res.offset);
        setHighlightSeq(res.highlight_seq);
        setContextMode(res.highlight_seq !== null);
      } finally {
        setLoading(false);
      }
    },
    [activeChatId, q, senderId, dateFrom, dateTo, contentType, includeService]
  );

  // Respond to external deep-links from Bright Moments / Statistics / Top Search
  useEffect(() => {
    if (!activeChatId) return;
    if (explorerTarget) {
      if (explorerTarget.searchQuery) {
        setQ(explorerTarget.searchQuery);
        void fetchPage({ nextOffset: 0, overrideQ: explorerTarget.searchQuery });
        return;
      }
      if (explorerTarget.aroundSeq || explorerTarget.aroundSourceId) {
        void fetchPage({
          aroundSeq: explorerTarget.aroundSeq,
          aroundSourceId: explorerTarget.aroundSourceId,
        });
        return;
      }
    }
    void fetchPage({ nextOffset: 0 });
  }, [activeChatId, explorerTarget]); // eslint-disable-line react-hooks/exhaustive-deps

  const rowVirtualizer = useVirtualizer({
    count: messages.length,
    getScrollElement: () => parentRef.current,
    estimateSize: () => 96,
    overscan: 10,
  });

  useEffect(() => {
    if (highlightSeq === null || messages.length === 0) return;
    const idx = messages.findIndex((m) => m.seq === highlightSeq);
    if (idx >= 0) {
      rowVirtualizer.scrollToIndex(idx, { align: "center" });
    }
  }, [highlightSeq, messages, rowVirtualizer]);

  const handleApplyFilters = (e: React.FormEvent) => {
    e.preventDefault();
    setHighlightSeq(null);
    setContextMode(false);
    void fetchPage({ nextOffset: 0 });
  };

  const handleReset = () => {
    setQ("");
    setSenderId("");
    setDateFrom("");
    setDateTo("");
    setContentType("");
    setIncludeService(false);
    setHighlightSeq(null);
    setContextMode(false);
    void fetchPage({ nextOffset: 0, overrideQ: "" });
  };

  return (
    <div className="space-y-4">
      <BentoCard
        title="Message Explorer — Поиск и просмотр истории"
        subtitle={`Загружается окнами по ${PAGE_SIZE} сообщений с виртуализацией DOM · Найдено: ${formatNumber(
          total
        )}`}
        icon={<Search className="h-4 w-4" />}
        action={
          contextMode && (
            <button
              onClick={handleReset}
              className="inline-flex items-center gap-1.5 rounded-lg bg-[var(--accent-tint)] px-3 py-1.5 text-xs font-semibold text-[var(--accent-soft)]"
            >
              <RotateCcw className="h-3.5 w-3.5" />
              <span>Выйти из режима контекста</span>
            </button>
          )
        }
      >
        <form onSubmit={handleApplyFilters} className="grid grid-cols-1 gap-2.5 sm:grid-cols-2 lg:grid-cols-6">
          <div className="relative lg:col-span-2">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-[var(--text-muted)]" />
            <input
              value={q}
              onChange={(e) => setQ(e.target.value)}
              placeholder="Поиск по тексту сообщений..."
              className="w-full rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-elevated)] py-2 pl-8 pr-3 text-xs text-[var(--text-primary)]"
            />
          </div>

          <select
            value={senderId}
            onChange={(e) => setSenderId(e.target.value)}
            className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-elevated)] px-2.5 py-2 text-xs"
          >
            <option value="">Все авторы</option>
            {activeChat?.participants.map((p) => (
              <option key={p.sender_id} value={p.sender_id}>
                {p.sender_name}
              </option>
            ))}
          </select>

          <select
            value={contentType}
            onChange={(e) => setContentType(e.target.value)}
            className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-elevated)] px-2.5 py-2 text-xs"
          >
            <option value="">Любой тип</option>
            <option value="text">Только текст</option>
            <option value="media">С вложением</option>
            <option value="photo">Фото</option>
            <option value="video">Видео</option>
            <option value="voice_message">Голосовые</option>
            <option value="document">Документы</option>
            <option value="sticker">Стикеры</option>
            <option value="forwarded">Пересланные</option>
            <option value="reply">Ответы (Reply)</option>
          </select>

          <input
            type="date"
            value={dateFrom}
            onChange={(e) => setDateFrom(e.target.value)}
            className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-elevated)] px-2.5 py-2 text-xs"
            title="С даты"
          />

          <div className="flex items-center gap-2">
            <input
              type="date"
              value={dateTo}
              onChange={(e) => setDateTo(e.target.value)}
              className="w-full rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-elevated)] px-2.5 py-2 text-xs"
              title="По дату"
            />
            <button
              type="submit"
              className="shrink-0 rounded-lg bg-[var(--accent-primary)] px-3.5 py-2 text-xs font-semibold text-white hover:opacity-90"
            >
              Найти
            </button>
          </div>
        </form>

        <div className="mt-3 flex flex-wrap items-center justify-between gap-2 text-xs text-[var(--text-secondary)]">
          <label className="inline-flex items-center gap-2 cursor-pointer">
            <input
              type="checkbox"
              checked={includeService}
              onChange={(e) => setIncludeService(e.target.checked)}
              className="accent-[var(--accent-primary)]"
            />
            <span>Показывать служебные события Telegram</span>
          </label>

          {!contextMode && total > PAGE_SIZE && (
            <div className="flex items-center gap-2">
              <button
                disabled={offset === 0 || loading}
                onClick={() => void fetchPage({ nextOffset: Math.max(0, offset - PAGE_SIZE) })}
                className="inline-flex items-center gap-1 rounded-lg border border-[var(--border-subtle)] px-2.5 py-1 hover:bg-[var(--bg-hover)] disabled:opacity-40"
              >
                <ChevronLeft className="h-3.5 w-3.5" /> Назад
              </button>
              <span className="font-mono text-[11px]">
                {offset + 1}–{Math.min(offset + PAGE_SIZE, total)} из {formatNumber(total)}
              </span>
              <button
                disabled={offset + PAGE_SIZE >= total || loading}
                onClick={() => void fetchPage({ nextOffset: offset + PAGE_SIZE })}
                className="inline-flex items-center gap-1 rounded-lg border border-[var(--border-subtle)] px-2.5 py-1 hover:bg-[var(--bg-hover)] disabled:opacity-40"
              >
                Вперёд <ChevronRight className="h-3.5 w-3.5" />
              </button>
            </div>
          )}
        </div>
      </BentoCard>

      {/* Virtualized Message Feed */}
      <div
        ref={parentRef}
        className="h-[62vh] overflow-y-auto rounded-[14px] border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-4"
      >
        {loading && messages.length === 0 ? (
          <div className="py-12 text-center text-xs text-[var(--text-muted)]">Загрузка сообщений…</div>
        ) : messages.length === 0 ? (
          <div className="py-12 text-center text-xs text-[var(--text-muted)]">
            Сообщений по заданным фильтрам не найдено.
          </div>
        ) : (
          <div
            style={{
              height: `${rowVirtualizer.getTotalSize()}px`,
              width: "100%",
              position: "relative",
            }}
          >
            {rowVirtualizer.getVirtualItems().map((virtualRow) => {
              const m = messages[virtualRow.index];
              const isHighlighted = highlightSeq === m.seq;
              return (
                <div
                  key={m.id}
                  data-index={virtualRow.index}
                  ref={rowVirtualizer.measureElement}
                  style={{
                    position: "absolute",
                    top: 0,
                    left: 0,
                    width: "100%",
                    transform: `translateY(${virtualRow.start}px)`,
                  }}
                  className="pb-2.5"
                >
                  <div
                    className={`rounded-xl border p-3.5 text-xs transition-colors ${
                      isHighlighted
                        ? "border-[var(--accent-primary)] bg-[var(--accent-tint)] ring-1 ring-[var(--accent-primary)]"
                        : m.message_type === "service"
                        ? "border-dashed border-[var(--border-subtle)] bg-[var(--bg-canvas)]/50 text-[var(--text-muted)]"
                        : "border-[var(--border-subtle)] bg-[var(--bg-elevated)]"
                    }`}
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex items-center gap-2">
                        <span className="font-semibold text-[var(--accent-soft)]">
                          {m.sender_name}
                        </span>
                        <span className="font-mono text-[10px] text-[var(--text-muted)]">
                          #{m.source_message_id}
                        </span>
                        {m.is_forwarded && (
                          <span className="inline-flex items-center gap-1 rounded bg-[var(--bg-surface)] px-1.5 py-0.5 text-[10px] text-[var(--text-secondary)]">
                            <Forward className="h-3 w-3" /> Переслано: {m.forwarded_from}
                          </span>
                        )}
                        {m.media_type && (
                          <span className="inline-flex items-center gap-1 rounded bg-[var(--accent-tint)] px-1.5 py-0.5 text-[10px] text-[var(--accent-soft)]">
                            <Paperclip className="h-3 w-3" /> {m.media_type}
                          </span>
                        )}
                      </div>

                      <div className="flex items-center gap-2">
                        <span className="font-mono text-[11px] text-[var(--text-muted)]">
                          {formatDateTime(m.timestamp_iso)}
                        </span>
                        {!contextMode && (
                          <button
                            onClick={() => void fetchPage({ aroundSeq: m.seq })}
                            className="text-[11px] text-[var(--accent-soft)] hover:underline"
                          >
                            Контекст
                          </button>
                        )}
                      </div>
                    </div>

                    {m.reply_preview && (
                      <button
                        onClick={() => void fetchPage({ aroundSeq: m.reply_preview!.seq })}
                        className="mt-2 flex w-full items-center gap-2 rounded-lg border-l-2 border-[var(--accent-primary)] bg-[var(--bg-surface)] px-2.5 py-1.5 text-left text-[11px] hover:bg-[var(--bg-hover)]"
                      >
                        <CornerUpLeft className="h-3 w-3 shrink-0 text-[var(--accent-soft)]" />
                        <span className="font-semibold text-[var(--text-primary)]">
                          {m.reply_preview.sender_name}:
                        </span>
                        <span className="truncate text-[var(--text-muted)]">
                          {m.reply_preview.text || `[${m.reply_preview.media_type ?? "медиа"}]`}
                        </span>
                      </button>
                    )}

                    <div className="mt-2 whitespace-pre-wrap leading-relaxed text-[var(--text-primary)]">
                      {m.text || (m.media_type ? `[Вложение: ${m.media_type}]` : "[Пустое сообщение]")}
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
};
