import React, { useEffect, useMemo, useState } from "react";
import { BarChart3, ExternalLink, FileText, Image, MessageSquare, Users } from "lucide-react";
import { EChartBox } from "@/charts/EChartBox";
import { BentoCard } from "@/components/BentoCard";
import { StatCard } from "@/components/StatCard";
import { api } from "@/services/api";
import { useAppStore } from "@/store/useAppStore";
import type { StatisticsReport } from "@/types/analytics";
import { formatDateShort, formatNumber } from "@/utils/format";

export const StatisticsPage: React.FC = () => {
  const { activeChatId, jumpToMessage, theme, language, t } = useAppStore();
  const [data, setData] = useState<StatisticsReport | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!activeChatId) return;
    setLoading(true);
    api
      .getStatistics(activeChatId)
      .then(setData)
      .finally(() => setLoading(false));
  }, [activeChatId]);

  const compareChart = useMemo(() => {
    if (!data) return {};
    const isDark = theme === "dark";
    const names = data.participants.slice(0, 8).map((p) => p.sender_name);
    return {
      tooltip: {
        trigger: "axis",
        backgroundColor: isDark ? "#181622" : "#FFFFFF",
        borderColor: isDark ? "#232030" : "#E4DFF0",
        textStyle: { color: isDark ? "#F4F3F8" : "#15121F", fontSize: 12 },
      },
      legend: {
        top: 0,
        textStyle: { color: isDark ? "#9E98B3" : "#5E5673", fontSize: 11 },
      },
      grid: { left: 52, right: 20, top: 36, bottom: 28 },
      xAxis: {
        type: "category",
        data: names,
        axisLabel: { color: isDark ? "#9E98B3" : "#5E5673", fontSize: 11 },
      },
      yAxis: {
        type: "value",
        splitLine: { lineStyle: { color: isDark ? "#1C1928" : "#EFEAFD" } },
      },
      series: [
        {
          name: t.statistics.seriesMessages,
          type: "bar",
          barMaxWidth: 34,
          itemStyle: { color: "#8B5CF6", borderRadius: [6, 6, 0, 0] },
          data: data.participants.slice(0, 8).map((p) => p.message_count),
        },
        {
          name: t.statistics.seriesWords,
          type: "bar",
          barMaxWidth: 34,
          itemStyle: { color: "#C4B5FD", borderRadius: [6, 6, 0, 0] },
          data: data.participants.slice(0, 8).map((p) => p.word_count),
        },
      ],
    };
  }, [data, theme, t.statistics.seriesMessages, t.statistics.seriesWords]);

  if (loading || !data) {
    return (
      <div className="h-64 animate-pulse rounded-[14px] border border-[var(--border-subtle)] bg-[var(--bg-surface)]" />
    );
  }

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          title={t.statistics.textMsgs}
          value={formatNumber(data.total_text_messages, language)}
          icon={<MessageSquare className="h-4 w-4" />}
          badgeText={`${formatNumber(data.total_chars, language)} ${t.statistics.charsSuffix}`}
          badgeTone="purple"
          subtext={`${t.statistics.avgPrefix} ${data.avg_message_length_chars} ${t.statistics.charsSuffix}`}
        />
        <StatCard
          title={t.statistics.mediaOnly}
          value={formatNumber(data.total_media_only_messages, language)}
          icon={<Image className="h-4 w-4" />}
          badgeText={t.statistics.notInWords}
          badgeTone="neutral"
          subtext={t.statistics.serviceSuffix(data.total_service_messages)}
        />
        <StatCard
          title={t.statistics.avgWords}
          value={data.avg_words_per_message}
          icon={<FileText className="h-4 w-4" />}
          badgeText={t.statistics.totalWordsSuffix(formatNumber(data.total_words, language))}
          badgeTone="purple"
        />
        <StatCard
          title={t.statistics.spanTitle}
          value={`${formatNumber(data.calendar_days_span, language)} ${t.overview.daysShort}`}
          icon={<Users className="h-4 w-4" />}
          badgeText={`${data.avg_messages_per_calendar_day} ${t.statistics.perCalendar}`}
          badgeTone="positive"
          subtext={`${formatDateShort(data.first_message_iso, language)} — ${formatDateShort(
            data.last_message_iso,
            language
          )}`}
        />
      </div>

      {/* Longest message highlight */}
      {data.longest_message_chars > 0 && (
        <BentoCard
          title={t.statistics.longestTitle(formatNumber(data.longest_message_chars, language))}
          subtitle={`${t.statistics.authorPrefix} ${data.longest_message_sender ?? "—"}`}
          icon={<FileText className="h-4 w-4" />}
          action={
            data.longest_message_source_id && (
              <button
                onClick={() =>
                  jumpToMessage({ aroundSourceId: data.longest_message_source_id! })
                }
                className="inline-flex items-center gap-1.5 rounded-lg bg-[var(--accent-tint)] px-3 py-1.5 text-xs font-semibold text-[var(--accent-soft)] hover:opacity-90"
              >
                <span>{t.statistics.openInChat}</span>
                <ExternalLink className="h-3.5 w-3.5" />
              </button>
            )
          }
        >
          <p className="rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-elevated)] p-3.5 text-xs leading-relaxed text-[var(--text-secondary)]">
            {data.longest_message_preview}
            {data.longest_message_chars > 220 ? "…" : ""}
          </p>
        </BentoCard>
      )}

      {/* Participant comparison chart */}
      <BentoCard
        title={t.statistics.compareTitle}
        subtitle={
          data.comparison.leader_name
            ? t.statistics.compareSub(
                formatNumber(data.comparison.message_diff, language),
                data.comparison.percentage_point_diff
              )
            : undefined
        }
        icon={<BarChart3 className="h-4 w-4" />}
      >
        <EChartBox option={compareChart} height={280} />
      </BentoCard>

      {/* Participant table */}
      <BentoCard title={t.statistics.tableTitle} icon={<Users className="h-4 w-4" />}>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-[var(--border-subtle)] text-[var(--text-muted)]">
                <th className="py-2.5 pr-4 font-medium">{t.statistics.cols.participant}</th>
                <th className="py-2.5 pr-4 font-medium">{t.statistics.cols.messages}</th>
                <th className="py-2.5 pr-4 font-medium">{t.statistics.cols.share}</th>
                <th className="py-2.5 pr-4 font-medium">{t.statistics.cols.words}</th>
                <th className="py-2.5 pr-4 font-medium">{t.statistics.cols.avgLen}</th>
                <th className="py-2.5 pr-4 font-medium">{t.statistics.cols.maxMsg}</th>
                <th className="py-2.5 pr-4 font-medium">{t.statistics.cols.activeDays}</th>
                <th className="py-2.5 pr-4 font-medium">{t.statistics.cols.repliesFwd}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--border-subtle)]">
              {data.participants.map((p) => (
                <tr key={p.sender_id} className="hover:bg-[var(--bg-elevated)]">
                  <td className="py-3 pr-4 font-semibold text-[var(--text-primary)]">
                    {p.sender_name}
                  </td>
                  <td className="py-3 pr-4 font-mono">{formatNumber(p.message_count, language)}</td>
                  <td className="py-3 pr-4">
                    <span className="rounded bg-[var(--accent-tint)] px-2 py-0.5 font-mono text-[var(--accent-soft)]">
                      {p.percentage}%
                    </span>
                  </td>
                  <td className="py-3 pr-4 font-mono">{formatNumber(p.word_count, language)}</td>
                  <td className="py-3 pr-4 font-mono">
                    {p.avg_message_length_chars} {t.statistics.charsSuffix}
                  </td>
                  <td className="py-3 pr-4 font-mono">
                    {formatNumber(p.longest_message_chars, language)}
                  </td>
                  <td className="py-3 pr-4 font-mono">{formatNumber(p.active_days, language)}</td>
                  <td className="py-3 pr-4 font-mono text-[var(--text-secondary)]">
                    {formatNumber(p.reply_count, language)} /{" "}
                    {formatNumber(p.forwarded_count, language)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </BentoCard>
    </div>
  );
};
