import React, { useEffect, useMemo, useState } from "react";
import { Smile, Users, WholeWord } from "lucide-react";
import { EChartBox } from "@/charts/EChartBox";
import { BentoCard } from "@/components/BentoCard";
import { api } from "@/services/api";
import { useAppStore } from "@/store/useAppStore";
import type { TextAnalysisReport } from "@/types/analytics";
import { formatNumber } from "@/utils/format";

export const WordsPage: React.FC = () => {
  const { activeChatId, theme, language, t } = useAppStore();
  const [mode, setMode] = useState<"normalized" | "raw">("normalized");
  const [data, setData] = useState<TextAnalysisReport | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!activeChatId) return;
    setLoading(true);
    api
      .getTextAnalysis(activeChatId, mode)
      .then(setData)
      .finally(() => setLoading(false));
  }, [activeChatId, mode]);

  const topWordsChart = useMemo(() => {
    if (!data) return {};
    const isDark = theme === "dark";
    const items = data.top_words.slice(0, 15).reverse();
    return {
      tooltip: {
        trigger: "axis",
        backgroundColor: isDark ? "#181622" : "#FFFFFF",
        borderColor: isDark ? "#232030" : "#E4DFF0",
        textStyle: { color: isDark ? "#F4F3F8" : "#15121F", fontSize: 12 },
      },
      grid: { left: 110, right: 20, top: 10, bottom: 24 },
      xAxis: {
        type: "value",
        splitLine: { lineStyle: { color: isDark ? "#1C1928" : "#EFEAFD" } },
      },
      yAxis: {
        type: "category",
        data: items.map((i) => i.term),
        axisLabel: { color: isDark ? "#F4F3F8" : "#15121F", fontSize: 11 },
      },
      series: [
        {
          type: "bar",
          data: items.map((i) => i.count),
          itemStyle: { color: "#8B5CF6", borderRadius: [0, 6, 6, 0] },
        },
      ],
    };
  }, [data, theme]);

  if (loading || !data) {
    return (
      <div className="h-64 animate-pulse rounded-[14px] border border-[var(--border-subtle)] bg-[var(--bg-surface)]" />
    );
  }

  return (
    <div className="space-y-4">
      <BentoCard
        title={t.words.title}
        subtitle={t.words.subtitle(
          formatNumber(data.total_tokens, language),
          formatNumber(data.unique_tokens, language),
          data.lemmatizer_backend
        )}
        icon={<WholeWord className="h-4 w-4" />}
        action={
          <div className="inline-flex rounded-[10px] border border-[var(--border-subtle)] bg-[var(--bg-elevated)] p-0.5 text-xs">
            <button
              onClick={() => setMode("normalized")}
              className={`rounded-lg px-3 py-1 font-medium transition-colors ${
                mode === "normalized"
                  ? "bg-[var(--accent-tint)] text-[var(--accent-soft)]"
                  : "text-[var(--text-muted)]"
              }`}
            >
              {t.words.normalized}
            </button>
            <button
              onClick={() => setMode("raw")}
              className={`rounded-lg px-3 py-1 font-medium transition-colors ${
                mode === "raw"
                  ? "bg-[var(--accent-tint)] text-[var(--accent-soft)]"
                  : "text-[var(--text-muted)]"
              }`}
            >
              {t.words.raw}
            </button>
          </div>
        }
      >
        <EChartBox option={topWordsChart} height={340} />
      </BentoCard>

      {/* Bigrams, Trigrams, Emojis */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
        <BentoCard title={t.words.bigrams} icon={<WholeWord className="h-4 w-4" />}>
          <div className="space-y-2 text-xs">
            {data.top_bigrams.slice(0, 12).map((b) => (
              <div
                key={b.term}
                className="flex items-center justify-between rounded-lg bg-[var(--bg-elevated)] px-3 py-1.5"
              >
                <span className="truncate font-medium">{b.term}</span>
                <span className="font-mono text-[var(--accent-soft)]">
                  {formatNumber(b.count, language)}
                </span>
              </div>
            ))}
            {data.top_bigrams.length === 0 && (
              <div className="text-[var(--text-muted)]">{t.words.noBigrams}</div>
            )}
          </div>
        </BentoCard>

        <BentoCard title={t.words.trigrams} icon={<WholeWord className="h-4 w-4" />}>
          <div className="space-y-2 text-xs">
            {data.top_trigrams.slice(0, 12).map((trigram) => (
              <div
                key={trigram.term}
                className="flex items-center justify-between rounded-lg bg-[var(--bg-elevated)] px-3 py-1.5"
              >
                <span className="truncate font-medium">{trigram.term}</span>
                <span className="font-mono text-[var(--accent-soft)]">
                  {formatNumber(trigram.count, language)}
                </span>
              </div>
            ))}
            {data.top_trigrams.length === 0 && (
              <div className="text-[var(--text-muted)]">{t.words.noTrigrams}</div>
            )}
          </div>
        </BentoCard>

        <BentoCard title={t.words.emojis} icon={<Smile className="h-4 w-4" />}>
          <div className="flex flex-wrap gap-2">
            {data.top_emojis.slice(0, 24).map((e) => (
              <div
                key={e.term}
                className="flex items-center gap-1.5 rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-elevated)] px-2.5 py-1.5 text-sm"
              >
                <span>{e.term}</span>
                <span className="font-mono text-xs text-[var(--accent-soft)]">
                  {formatNumber(e.count, language)}
                </span>
              </div>
            ))}
            {data.top_emojis.length === 0 && (
              <div className="text-xs text-[var(--text-muted)]">{t.words.noEmojis}</div>
            )}
          </div>
        </BentoCard>
      </div>

      {/* Participant Vocabulary Comparison */}
      <BentoCard
        title={t.words.vocabTitle}
        subtitle={t.words.vocabSub}
        icon={<Users className="h-4 w-4" />}
      >
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          {data.participant_vocabularies.map((pv) => (
            <div
              key={pv.sender_id}
              className="rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-elevated)] p-4"
            >
              <div className="flex items-center justify-between">
                <h4 className="text-sm font-semibold">{pv.sender_name}</h4>
                <span className="rounded-md bg-[var(--accent-tint)] px-2 py-0.5 font-mono text-[11px] text-[var(--accent-soft)]">
                  {t.words.diversity} {(pv.lexical_diversity * 100).toFixed(1)}%
                </span>
              </div>
              <div className="mt-1 text-xs text-[var(--text-muted)]">
                {t.words.uniqueTerms(
                  formatNumber(pv.unique_terms, language),
                  formatNumber(pv.total_tokens, language)
                )}
              </div>

              <div className="mt-3">
                <div className="text-[11px] font-semibold uppercase tracking-wider text-[var(--text-muted)]">
                  {t.words.distinctive}
                </div>
                <div className="mt-1.5 flex flex-wrap gap-1.5">
                  {pv.distinctive_words.slice(0, 10).map((dw) => (
                    <span
                      key={dw.term}
                      className="rounded-md border border-[var(--border-accent)] bg-[var(--accent-tint)] px-2 py-0.5 text-[11px] text-[var(--accent-soft)]"
                    >
                      {dw.term} · {dw.count} ({dw.ratio}×)
                    </span>
                  ))}
                  {pv.distinctive_words.length === 0 && (
                    <span className="text-xs text-[var(--text-muted)]">
                      {t.words.noDistinctive}
                    </span>
                  )}
                </div>
              </div>
            </div>
          ))}
        </div>
      </BentoCard>
    </div>
  );
};
