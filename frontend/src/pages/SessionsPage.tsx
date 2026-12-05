import React, { useEffect, useMemo, useState } from "react";
import { Clock3, Timer, Zap } from "lucide-react";
import { EChartBox } from "@/charts/EChartBox";
import { BentoCard } from "@/components/BentoCard";
import { StatCard } from "@/components/StatCard";
import { api } from "@/services/api";
import { useAppStore } from "@/store/useAppStore";
import type { SessionsReport } from "@/types/analytics";
import { formatDateTime, formatDuration, formatNumber } from "@/utils/format";

const GAP_PRESETS = [2, 4, 6, 12];

export const SessionsPage: React.FC = () => {
  const { activeChatId, theme, language, t } = useAppStore();
  const [gapHours, setGapHours] = useState<number>(4);
  const [customGap, setCustomGap] = useState<string>("4");
  const [data, setData] = useState<SessionsReport | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!activeChatId) return;
    setLoading(true);
    api
      .getSessions(activeChatId, gapHours)
      .then(setData)
      .finally(() => setLoading(false));
  }, [activeChatId, gapHours]);

  const topSessionsChart = useMemo(() => {
    if (!data) return {};
    const isDark = theme === "dark";
    const top = [...data.sessions]
      .sort((a, b) => b.duration_seconds - a.duration_seconds)
      .slice(0, 15)
      .reverse();
    return {
      tooltip: {
        trigger: "axis",
        backgroundColor: isDark ? "#181622" : "#FFFFFF",
        borderColor: isDark ? "#232030" : "#E4DFF0",
        textStyle: { color: isDark ? "#F4F3F8" : "#15121F", fontSize: 12 },
        formatter: (params: { name: string; value: number }[]) => {
          const item = params[0];
          return `${item.name}: <b>${formatDuration(item.value * 60, language)}</b>`;
        },
      },
      grid: { left: 110, right: 20, top: 12, bottom: 24 },
      xAxis: {
        type: "value",
        name: t.sessions.minutesUnit,
        splitLine: { lineStyle: { color: isDark ? "#1C1928" : "#EFEAFD" } },
      },
      yAxis: {
        type: "category",
        data: top.map((s) => `#${s.session_index} (${s.start_iso.slice(0, 10)})`),
        axisLabel: { color: isDark ? "#9E98B3" : "#5E5673", fontSize: 10 },
      },
      series: [
        {
          type: "bar",
          data: top.map((s) => Math.round(s.duration_seconds / 60)),
          itemStyle: { color: "#8B5CF6", borderRadius: [0, 6, 6, 0] },
        },
      ],
    };
  }, [data, theme, language, t.sessions.minutesUnit]);

  if (loading || !data) {
    return (
      <div className="h-64 animate-pulse rounded-[14px] border border-[var(--border-subtle)] bg-[var(--bg-surface)]" />
    );
  }

  return (
    <div className="space-y-4">
      <BentoCard
        title={t.sessions.gapTitle}
        subtitle={t.sessions.gapSub}
        icon={<Clock3 className="h-4 w-4" />}
        action={
          <div className="flex flex-wrap items-center gap-2">
            {GAP_PRESETS.map((h) => (
              <button
                key={h}
                onClick={() => {
                  setGapHours(h);
                  setCustomGap(String(h));
                }}
                className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition-colors ${
                  gapHours === h
                    ? "bg-[var(--accent-primary)] text-white"
                    : "border border-[var(--border-subtle)] bg-[var(--bg-elevated)] text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
                }`}
              >
                {h} {t.sessions.hoursUnit}
              </button>
            ))}
            <div className="flex items-center gap-1">
              <input
                type="number"
                min={0.5}
                max={72}
                step={0.5}
                value={customGap}
                onChange={(e) => setCustomGap(e.target.value)}
                className="w-16 rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-elevated)] px-2 py-1.5 text-xs text-[var(--text-primary)]"
              />
              <button
                onClick={() => {
                  const val = parseFloat(customGap);
                  if (!Number.isNaN(val) && val >= 0.25 && val <= 72) {
                    setGapHours(val);
                  }
                }}
                className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-elevated)] px-2.5 py-1.5 text-xs font-medium text-[var(--accent-soft)] hover:bg-[var(--bg-hover)]"
              >
                OK
              </button>
            </div>
          </div>
        }
      >
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 xl:grid-cols-5">
          <StatCard
            title={t.sessions.totalSessions}
            value={formatNumber(data.total_sessions, language)}
            icon={<Clock3 className="h-4 w-4" />}
          />
          <StatCard
            title={t.sessions.longest}
            value={
              data.longest_session
                ? formatDuration(data.longest_session.duration_seconds, language)
                : "—"
            }
            icon={<Zap className="h-4 w-4" />}
            subtext={
              data.longest_session
                ? `${formatNumber(data.longest_session.message_count, language)} ${t.sessions.msgsSuffix}`
                : undefined
            }
          />
          <StatCard
            title={t.sessions.avgDuration}
            value={formatDuration(data.avg_duration_seconds, language)}
            icon={<Timer className="h-4 w-4" />}
          />
          <StatCard
            title={t.sessions.medianDuration}
            value={formatDuration(data.median_duration_seconds, language)}
            icon={<Timer className="h-4 w-4" />}
          />
          <StatCard
            title={t.sessions.maxPause}
            value={formatDuration(data.longest_pause_seconds, language)}
            icon={<Clock3 className="h-4 w-4" />}
          />
        </div>
      </BentoCard>

      <BentoCard title={t.sessions.top15Title} icon={<Zap className="h-4 w-4" />}>
        <EChartBox option={topSessionsChart} height={280} />
      </BentoCard>

      <BentoCard
        title={t.sessions.historyTitle}
        subtitle={t.sessions.historySub(formatNumber(data.total_sessions, language))}
        icon={<Clock3 className="h-4 w-4" />}
      >
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-[var(--border-subtle)] text-[var(--text-muted)]">
                <th className="py-2 pr-3 font-medium">#</th>
                <th className="py-2 pr-3 font-medium">{t.sessions.cols.start}</th>
                <th className="py-2 pr-3 font-medium">{t.sessions.cols.end}</th>
                <th className="py-2 pr-3 font-medium">{t.sessions.cols.duration}</th>
                <th className="py-2 pr-3 font-medium">{t.sessions.cols.messages}</th>
                <th className="py-2 pr-3 font-medium">{t.sessions.cols.words}</th>
                <th className="py-2 pr-3 font-medium">{t.sessions.cols.avgInterval}</th>
                <th className="py-2 pr-3 font-medium">{t.sessions.cols.initiator}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--border-subtle)]">
              {[...data.sessions]
                .reverse()
                .slice(0, 100)
                .map((s) => (
                  <tr key={s.session_index} className="hover:bg-[var(--bg-elevated)]">
                    <td className="py-2.5 pr-3 font-mono text-[var(--text-muted)]">
                      {s.session_index}
                    </td>
                    <td className="py-2.5 pr-3 font-mono">
                      {formatDateTime(s.start_iso, language)}
                    </td>
                    <td className="py-2.5 pr-3 font-mono">
                      {formatDateTime(s.end_iso, language)}
                    </td>
                    <td className="py-2.5 pr-3 font-mono font-semibold text-[var(--accent-soft)]">
                      {formatDuration(s.duration_seconds, language)}
                    </td>
                    <td className="py-2.5 pr-3 font-mono">
                      {formatNumber(s.message_count, language)}
                    </td>
                    <td className="py-2.5 pr-3 font-mono">
                      {formatNumber(s.word_count, language)}
                    </td>
                    <td className="py-2.5 pr-3 font-mono text-[var(--text-secondary)]">
                      {formatDuration(s.avg_interval_seconds, language)}
                    </td>
                    <td className="py-2.5 pr-3 font-medium">{s.initiator_name}</td>
                  </tr>
                ))}
            </tbody>
          </table>
        </div>
      </BentoCard>
    </div>
  );
};
