import React, { useEffect, useMemo, useState } from "react";
import {
  Activity,
  Clock3,
  Flame,
  MessageSquare,
  Sparkles,
  TrendingUp,
  Users,
  WholeWord,
} from "lucide-react";
import { EChartBox } from "@/charts/EChartBox";
import { BentoCard } from "@/components/BentoCard";
import { StatCard } from "@/components/StatCard";
import { api } from "@/services/api";
import { useAppStore } from "@/store/useAppStore";
import type { OverviewPayload } from "@/types/analytics";
import { formatDuration, formatNumber } from "@/utils/format";

const PURPLE_SHADES = ["#DDD6FE", "#C4B5FD", "#A78BFA", "#8B5CF6", "#6D28D9", "#4C1D95"];

export const OverviewPage: React.FC = () => {
  const { activeChatId, setActiveSection, jumpToMessage, theme, language, t } = useAppStore();
  const [data, setData] = useState<OverviewPayload | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [timeframe, setTimeframe] = useState<"daily" | "monthly">("daily");

  useEffect(() => {
    if (!activeChatId) return;
    let cancelled = false;
    setLoading(true);
    setError(null);
    api
      .getOverview(activeChatId)
      .then((res) => {
        if (!cancelled) setData(res);
      })
      .catch((e) => {
        if (!cancelled) setError(e instanceof Error ? e.message : t.overview.loadError);
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [activeChatId, t.overview.loadError]);

  const timelineOption = useMemo(() => {
    if (!data) return {};
    const isDark = theme === "dark";
    const seriesData =
      timeframe === "daily"
        ? data.daily_timeline.map((d) => ({ label: d.date, value: d.count }))
        : data.monthly_distribution.map((m) => ({ label: m.month, value: m.count }));

    return {
      tooltip: {
        trigger: "axis",
        backgroundColor: isDark ? "#181622" : "#FFFFFF",
        borderColor: isDark ? "#232030" : "#E4DFF0",
        textStyle: { color: isDark ? "#F4F3F8" : "#15121F", fontSize: 12 },
        axisPointer: {
          type: "line",
          lineStyle: { color: "#A78BFA", type: "dashed" },
        },
      },
      grid: { left: 48, right: 20, top: 20, bottom: 28 },
      xAxis: {
        type: "category",
        data: seriesData.map((s) => s.label),
        axisLine: { lineStyle: { color: isDark ? "#232030" : "#E4DFF0" } },
        axisTick: { show: false },
        axisLabel: { color: isDark ? "#6B6580" : "#8B849E", fontSize: 11 },
      },
      yAxis: {
        type: "value",
        splitLine: { lineStyle: { color: isDark ? "#1C1928" : "#EFEAFD" } },
        axisLabel: { color: isDark ? "#6B6580" : "#8B849E", fontSize: 11 },
      },
      series: [
        {
          name: t.overview.messagesSeries,
          type: "line",
          smooth: 0.3,
          showSymbol: seriesData.length < 35,
          symbolSize: 6,
          data: seriesData.map((s) => s.value),
          lineStyle: { width: 2.5, color: "#A78BFA" },
          itemStyle: { color: "#8B5CF6" },
          areaStyle: {
            color: {
              type: "linear",
              x: 0,
              y: 0,
              x2: 0,
              y2: 1,
              colorStops: [
                { offset: 0, color: "rgba(139, 92, 246, 0.34)" },
                { offset: 1, color: "rgba(139, 92, 246, 0.01)" },
              ],
            },
          },
        },
      ],
    };
  }, [data, timeframe, theme, t.overview.messagesSeries]);

  const donutOption = useMemo(() => {
    if (!data) return {};
    const isDark = theme === "dark";
    const total = data.statistics.total_user_messages;
    return {
      tooltip: {
        trigger: "item",
        backgroundColor: isDark ? "#181622" : "#FFFFFF",
        borderColor: isDark ? "#232030" : "#E4DFF0",
        textStyle: { color: isDark ? "#F4F3F8" : "#15121F", fontSize: 12 },
        formatter: "{b}: {c} ({d}%)",
      },
      series: [
        {
          name: t.overview.dayPeriodsTitle,
          type: "pie",
          radius: ["54%", "76%"],
          center: ["50%", "52%"],
          avoidLabelOverlap: true,
          itemStyle: {
            borderRadius: 6,
            borderColor: isDark ? "#111017" : "#FFFFFF",
            borderWidth: 2,
          },
          label: {
            color: isDark ? "#9E98B3" : "#5E5673",
            fontSize: 11,
            formatter: (p: { name: string; value: number }) =>
              `${p.name.split(" ")[0]}\n${formatNumber(p.value, language)}`,
          },
          labelLine: {
            lineStyle: { color: isDark ? "#38324D" : "#D4CCE6" },
          },
          data: data.periods.map((p, idx) => ({
            name: t.periods[p.key] ?? p.label,
            value: p.message_count,
            itemStyle: { color: PURPLE_SHADES[idx % PURPLE_SHADES.length] },
          })),
        },
      ],
      graphic: [
        {
          type: "text",
          left: "center",
          top: "45%",
          style: {
            text: formatNumber(total, language),
            fill: isDark ? "#F4F3F8" : "#15121F",
            fontSize: 18,
            fontWeight: 700,
          },
        },
        {
          type: "text",
          left: "center",
          top: "56%",
          style: {
            text: t.overview.donutTotal,
            fill: isDark ? "#6B6580" : "#8B849E",
            fontSize: 11,
          },
        },
      ],
    };
  }, [data, theme, language, t]);

  if (loading) {
    return (
      <div className="grid grid-cols-1 gap-4 md:grid-cols-4">
        {[1, 2, 3, 4].map((i) => (
          <div
            key={i}
            className="h-32 animate-pulse rounded-[14px] border border-[var(--border-subtle)] bg-[var(--bg-surface)]"
          />
        ))}
      </div>
    );
  }

  if (error) {
    return (
      <div className="rounded-xl border border-[var(--status-negative)]/40 bg-[var(--status-negative-bg)] p-4 text-sm text-[var(--status-negative)]">
        {error}
      </div>
    );
  }

  if (!data) return null;

  const { statistics: stats, sessions_summary: sess, streaks, top_words } = data;
  const maxWordCount = Math.max(1, top_words[0]?.count ?? 1);

  return (
    <div className="space-y-4">
      {/* Row 1: 4 KPI Stat Cards */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          title={t.overview.totalMessages}
          value={formatNumber(stats.total_user_messages, language)}
          icon={<MessageSquare className="h-4 w-4" />}
          badgeText={`${formatNumber(stats.total_words, language)} ${t.overview.wordsSuffix}`}
          badgeTone="purple"
          subtext={t.overview.serviceSuffix(stats.total_service_messages)}
          onClick={() => setActiveSection("statistics")}
        />
        <StatCard
          title={t.overview.activeDays}
          value={formatNumber(stats.active_days, language)}
          icon={<Activity className="h-4 w-4" />}
          badgeText={`${stats.avg_messages_per_active_day} ${t.overview.perDaySuffix}`}
          badgeTone="positive"
          subtext={t.overview.ofCalendar(formatNumber(stats.calendar_days_span, language))}
          onClick={() => setActiveSection("activity")}
        />
        <StatCard
          title={t.overview.maxStreak}
          value={`${streaks.joint_all.max_streak} ${t.overview.daysShort}`}
          icon={<Flame className="h-4 w-4" />}
          badgeText={t.overview.currentStreak(streaks.joint_all.current_streak)}
          badgeTone="positive"
          subtext={t.overview.sharedStreak(streaks.shared_any.max_streak)}
          onClick={() => setActiveSection("activity")}
        />
        <StatCard
          title={t.overview.sessionsTitle}
          value={formatNumber(sess.total_sessions, language)}
          icon={<Clock3 className="h-4 w-4" />}
          badgeText={t.overview.localBadge}
          badgeTone="purple"
          subtext={`${t.overview.avgDurationPrefix} ${formatDuration(sess.avg_duration_seconds, language)}`}
          onClick={() => setActiveSection("sessions")}
        />
      </div>

      {/* Row 2: Main Activity Chart */}
      <BentoCard
        title={t.overview.analysisTitle}
        subtitle={t.overview.analysisSub}
        icon={<TrendingUp className="h-4 w-4" />}
        action={
          <div className="inline-flex rounded-[10px] border border-[var(--border-subtle)] bg-[var(--bg-elevated)] p-0.5 text-xs">
            <button
              onClick={() => setTimeframe("daily")}
              className={`rounded-lg px-3 py-1 font-medium transition-colors ${
                timeframe === "daily"
                  ? "bg-[var(--accent-tint)] text-[var(--accent-soft)]"
                  : "text-[var(--text-muted)] hover:text-[var(--text-primary)]"
              }`}
            >
              {t.overview.dailyBtn}
            </button>
            <button
              onClick={() => setTimeframe("monthly")}
              className={`rounded-lg px-3 py-1 font-medium transition-colors ${
                timeframe === "monthly"
                  ? "bg-[var(--accent-tint)] text-[var(--accent-soft)]"
                  : "text-[var(--text-muted)] hover:text-[var(--text-primary)]"
              }`}
            >
              {t.overview.monthlyBtn}
            </button>
          </div>
        }
      >
        <EChartBox option={timelineOption} height={270} />
      </BentoCard>

      {/* Row 3: 3 Equal Bento Cards */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
        {/* Card 1: Participant Comparison */}
        <BentoCard
          title={t.overview.participantsTitle}
          subtitle={
            stats.comparison.leader_name
              ? t.overview.participantsLeader(
                  stats.comparison.leader_name,
                  formatNumber(stats.comparison.message_diff, language)
                )
              : t.overview.participantsSubDefault
          }
          icon={<Users className="h-4 w-4" />}
          action={
            <button
              onClick={() => setActiveSection("statistics")}
              className="text-xs font-medium text-[var(--accent-soft)] hover:underline"
            >
              {t.overview.moreDetails}
            </button>
          }
        >
          <div className="text-2xl font-bold tabular-nums text-[var(--text-primary)]">
            {formatNumber(stats.total_user_messages, language)}
          </div>
          <div className="mt-3 flex h-5 w-full gap-1 overflow-hidden rounded-lg">
            {stats.participants.slice(0, 6).map((p, idx) => (
              <div
                key={p.sender_id}
                style={{
                  width: `${Math.max(4, p.percentage)}%`,
                  backgroundColor: PURPLE_SHADES[idx % PURPLE_SHADES.length],
                }}
                title={`${p.sender_name}: ${p.percentage}%`}
                className="h-full rounded-sm transition-all"
              />
            ))}
          </div>

          <div className="mt-4 space-y-2.5">
            {stats.participants.slice(0, 5).map((p, idx) => (
              <div key={p.sender_id} className="flex items-center justify-between text-xs">
                <div className="flex items-center gap-2 min-w-0">
                  <span
                    className="h-2 w-4 shrink-0 rounded-full"
                    style={{ backgroundColor: PURPLE_SHADES[idx % PURPLE_SHADES.length] }}
                  />
                  <span className="truncate font-medium text-[var(--text-primary)]">
                    {p.sender_name}
                  </span>
                </div>
                <div className="shrink-0 font-mono text-[var(--text-secondary)]">
                  {formatNumber(p.message_count, language)}{" "}
                  <span className="text-[var(--text-muted)]">({p.percentage}%)</span>
                </div>
              </div>
            ))}
          </div>
        </BentoCard>

        {/* Card 2: Top Words */}
        <BentoCard
          title={t.overview.topWordsTitle}
          subtitle={t.overview.topWordsSub}
          icon={<WholeWord className="h-4 w-4" />}
          action={
            <button
              onClick={() => setActiveSection("words")}
              className="text-xs font-medium text-[var(--accent-soft)] hover:underline"
            >
              {t.overview.vocabularyLink}
            </button>
          }
        >
          <div className="space-y-3">
            {top_words.slice(0, 6).map((w, idx) => {
              const pct = Math.max(8, Math.round((w.count / maxWordCount) * 100));
              return (
                <div key={w.term} className="space-y-1">
                  <div className="flex items-center justify-between text-xs">
                    <span className="truncate font-medium text-[var(--text-primary)]">
                      {w.term}
                    </span>
                    <span className="font-mono text-[var(--text-secondary)]">
                      {formatNumber(w.count, language)}{" "}
                      <span className="text-[var(--text-muted)]">({w.share}%)</span>
                    </span>
                  </div>
                  <div className="h-2 w-full overflow-hidden rounded-full bg-[var(--bg-elevated)]">
                    <div
                      className="h-full rounded-full transition-all"
                      style={{
                        width: `${pct}%`,
                        backgroundColor: PURPLE_SHADES[idx % PURPLE_SHADES.length],
                      }}
                    />
                  </div>
                </div>
              );
            })}
            {top_words.length === 0 && (
              <div className="py-8 text-center text-xs text-[var(--text-muted)]">
                {t.overview.noTextEnough}
              </div>
            )}
          </div>
        </BentoCard>

        {/* Card 3: Day Periods Donut */}
        <BentoCard
          title={t.overview.dayPeriodsTitle}
          subtitle={t.overview.dayPeriodsSub}
          icon={<Clock3 className="h-4 w-4" />}
          action={
            <button
              onClick={() => setActiveSection("activity")}
              className="text-xs font-medium text-[var(--accent-soft)] hover:underline"
            >
              7×24
            </button>
          }
        >
          <EChartBox option={donutOption} height={220} />
        </BentoCard>
      </div>

      {/* Row 4: Top Bright Moments preview */}
      <BentoCard
        title={t.overview.bmTitle}
        subtitle={t.overview.bmSub}
        icon={<Sparkles className="h-4 w-4" />}
        action={
          <button
            onClick={() => setActiveSection("bright-moments")}
            className="rounded-lg bg-[var(--accent-tint)] px-3 py-1.5 text-xs font-semibold text-[var(--accent-soft)] hover:opacity-90"
          >
            {t.overview.allMoments}
          </button>
        }
      >
        {data.top_bright_moments.length > 0 ? (
          <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
            {data.top_bright_moments.map((m) => (
              <div
                key={m.id}
                onClick={() => setActiveSection("bright-moments")}
                className="cursor-pointer rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-elevated)] p-3.5 transition-colors hover:border-[var(--border-accent)]"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="truncate text-xs font-semibold text-[var(--text-primary)]">
                    {m.title}
                  </span>
                  <span className="shrink-0 rounded-md bg-[var(--accent-tint)] px-2 py-0.5 font-mono text-[11px] font-bold text-[var(--accent-soft)]">
                    {t.overview.scoreLabel} {m.score}
                  </span>
                </div>
                <p className="mt-1 line-clamp-2 text-[11px] text-[var(--text-secondary)]">
                  {m.reason}
                </p>
                {m.preview_messages[0] && (
                  <div className="mt-2 flex items-center justify-between gap-2 text-[11px] text-[var(--text-muted)]">
                    <span className="truncate">
                      «{m.preview_messages[0].text || `[${m.preview_messages[0].media_type}]`}»
                    </span>
                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        jumpToMessage({ aroundSeq: m.anchor_seq ?? m.preview_messages[0].seq });
                      }}
                      className="shrink-0 text-[var(--accent-soft)] hover:underline"
                    >
                      {t.overview.toMessage}
                    </button>
                  </div>
                )}
              </div>
            ))}
          </div>
        ) : (
          <div className="flex items-center justify-between rounded-xl border border-dashed border-[var(--border-subtle)] bg-[var(--bg-elevated)] p-4 text-xs text-[var(--text-secondary)]">
            <span>{t.overview.bmEmpty}</span>
            <button
              onClick={() => setActiveSection("bright-moments")}
              className="font-semibold text-[var(--accent-soft)] hover:underline"
            >
              {t.overview.openSection}
            </button>
          </div>
        )}
      </BentoCard>
    </div>
  );
};
