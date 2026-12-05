import React, { useEffect, useMemo, useState } from "react";
import { Calendar, Clock, Flame, Grid } from "lucide-react";
import { EChartBox } from "@/charts/EChartBox";
import { BentoCard } from "@/components/BentoCard";
import { api } from "@/services/api";
import { useAppStore } from "@/store/useAppStore";
import type { StreaksReport, TimeAnalysisReport } from "@/types/analytics";
import { formatDuration, formatNumber } from "@/utils/format";

export const ActivityPage: React.FC = () => {
  const { activeChatId, theme, language, t } = useAppStore();
  const [timeRep, setTimeRep] = useState<TimeAnalysisReport | null>(null);
  const [streaksRep, setStreaksRep] = useState<StreaksReport | null>(null);
  const [streakMode, setStreakMode] = useState<"joint_all" | "shared_any">("joint_all");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!activeChatId) return;
    setLoading(true);
    Promise.all([api.getTimeAnalysis(activeChatId), api.getStreaks(activeChatId)])
      .then(([tRes, sRes]) => {
        setTimeRep(tRes);
        setStreaksRep(sRes);
      })
      .finally(() => setLoading(false));
  }, [activeChatId]);

  const hourlyOption = useMemo(() => {
    if (!timeRep) return {};
    const isDark = theme === "dark";
    return {
      tooltip: {
        trigger: "axis",
        backgroundColor: isDark ? "#181622" : "#FFFFFF",
        borderColor: isDark ? "#232030" : "#E4DFF0",
        textStyle: { color: isDark ? "#F4F3F8" : "#15121F", fontSize: 12 },
      },
      grid: { left: 42, right: 16, top: 16, bottom: 28 },
      xAxis: {
        type: "category",
        data: timeRep.hourly_distribution.map((h) => h.label),
        axisLabel: { color: isDark ? "#6B6580" : "#8B849E", fontSize: 10 },
      },
      yAxis: {
        type: "value",
        splitLine: { lineStyle: { color: isDark ? "#1C1928" : "#EFEAFD" } },
      },
      series: [
        {
          type: "bar",
          data: timeRep.hourly_distribution.map((h) => h.count),
          itemStyle: { color: "#8B5CF6", borderRadius: [4, 4, 0, 0] },
        },
      ],
    };
  }, [timeRep, theme]);

  const weekdayOption = useMemo(() => {
    if (!timeRep) return {};
    const isDark = theme === "dark";
    return {
      tooltip: {
        trigger: "axis",
        backgroundColor: isDark ? "#181622" : "#FFFFFF",
        borderColor: isDark ? "#232030" : "#E4DFF0",
        textStyle: { color: isDark ? "#F4F3F8" : "#15121F", fontSize: 12 },
      },
      grid: { left: 42, right: 16, top: 16, bottom: 28 },
      xAxis: {
        type: "category",
        data: timeRep.weekday_distribution.map((w) => t.weekdays[w.weekday] ?? w.label),
        axisLabel: { color: isDark ? "#9E98B3" : "#5E5673", fontSize: 11 },
      },
      yAxis: {
        type: "value",
        splitLine: { lineStyle: { color: isDark ? "#1C1928" : "#EFEAFD" } },
      },
      series: [
        {
          type: "bar",
          barMaxWidth: 36,
          data: timeRep.weekday_distribution.map((w) => w.count),
          itemStyle: { color: "#A78BFA", borderRadius: [6, 6, 0, 0] },
        },
      ],
    };
  }, [timeRep, theme, t.weekdays]);

  const heatmapOption = useMemo(() => {
    if (!timeRep) return {};
    const isDark = theme === "dark";
    const days = [...t.weekdays];
    const hours = Array.from({ length: 24 }, (_, i) => `${String(i).padStart(2, "0")}`);
    const points: [number, number, number][] = [];
    let maxVal = 1;
    timeRep.heatmap_7x24.forEach((row, wd) => {
      row.forEach((val, hr) => {
        points.push([hr, 6 - wd, val]);
        if (val > maxVal) maxVal = val;
      });
    });

    return {
      tooltip: {
        position: "top",
        backgroundColor: isDark ? "#181622" : "#FFFFFF",
        borderColor: isDark ? "#232030" : "#E4DFF0",
        textStyle: { color: isDark ? "#F4F3F8" : "#15121F", fontSize: 12 },
        formatter: (p: { value: [number, number, number] }) => {
          const [hr, invWd, val] = p.value;
          return `${days[6 - invWd]}, ${hours[hr]}:00 — <b>${formatNumber(val, language)}</b> ${t.activity.msgsShort}`;
        },
      },
      grid: { left: 36, right: 18, top: 12, bottom: 28 },
      xAxis: {
        type: "category",
        data: hours,
        splitArea: { show: false },
        axisLabel: { color: isDark ? "#6B6580" : "#8B849E", fontSize: 10 },
      },
      yAxis: {
        type: "category",
        data: [...days].reverse(),
        axisLabel: { color: isDark ? "#9E98B3" : "#5E5673", fontSize: 11 },
      },
      visualMap: {
        min: 0,
        max: maxVal,
        show: false,
        inRange: {
          color: isDark
            ? ["#161421", "#3B226E", "#6D28D9", "#8B5CF6", "#C4B5FD"]
            : ["#F3EFFC", "#DDD6FE", "#A78BFA", "#8B5CF6", "#5B21B6"],
        },
      },
      series: [
        {
          name: "7x24",
          type: "heatmap",
          data: points,
          itemStyle: {
            borderRadius: 4,
            borderColor: isDark ? "#111017" : "#FFFFFF",
            borderWidth: 2,
          },
        },
      ],
    };
  }, [timeRep, theme, language, t.weekdays, t.activity.msgsShort]);

  if (loading || !timeRep || !streaksRep) {
    return (
      <div className="h-64 animate-pulse rounded-[14px] border border-[var(--border-subtle)] bg-[var(--bg-surface)]" />
    );
  }

  const activeStreak = streaksRep[streakMode];
  const maxDayCount = Math.max(1, ...streaksRep.calendar_days.map((d) => d.count));

  return (
    <div className="space-y-4">
      {/* 4 Periods of Day */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {timeRep.periods.map((p) => {
          const wdIdx = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"].indexOf(
            p.most_active_weekday ?? ""
          );
          const localizedWd =
            wdIdx >= 0 ? t.weekdays[wdIdx] : p.most_active_weekday ?? "—";
          return (
            <BentoCard
              key={p.key}
              title={t.periods[p.key] ?? p.label}
              icon={<Clock className="h-4 w-4" />}
            >
              <div className="text-2xl font-bold tabular-nums">
                {formatNumber(p.message_count, language)}
              </div>
              <div className="mt-1 flex items-center justify-between text-xs text-[var(--text-secondary)]">
                <span>{t.activity.activityShare(p.percentage)}</span>
                <span>
                  {t.activity.peakPrefix} {localizedWd}
                </span>
              </div>
              <div className="mt-3 border-t border-[var(--border-subtle)] pt-2.5 text-[11px] text-[var(--text-muted)]">
                {t.activity.sessionsStarted}{" "}
                <b className="text-[var(--text-primary)]">{p.sessions_started}</b> ·{" "}
                {t.activity.avgShort} {formatDuration(p.avg_session_duration_seconds, language)}
              </div>
            </BentoCard>
          );
        })}
      </div>

      {/* 7x24 Heatmap */}
      <BentoCard
        title={t.activity.heatmapTitle}
        subtitle={t.activity.heatmapSub}
        icon={<Grid className="h-4 w-4" />}
      >
        <EChartBox option={heatmapOption} height={240} />
      </BentoCard>

      {/* Hourly + Weekday */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <BentoCard title={t.activity.hourlyTitle} icon={<Clock className="h-4 w-4" />}>
          <EChartBox option={hourlyOption} height={240} />
        </BentoCard>
        <BentoCard title={t.activity.weekdayTitle} icon={<Calendar className="h-4 w-4" />}>
          <EChartBox option={weekdayOption} height={240} />
        </BentoCard>
      </div>

      {/* Communication Streaks */}
      <BentoCard
        title={t.activity.streaksTitle}
        subtitle={streakMode === "joint_all" ? t.activity.jointDesc : t.activity.sharedDesc}
        icon={<Flame className="h-4 w-4" />}
        action={
          <div className="inline-flex rounded-[10px] border border-[var(--border-subtle)] bg-[var(--bg-elevated)] p-0.5 text-xs">
            <button
              onClick={() => setStreakMode("joint_all")}
              className={`rounded-lg px-3 py-1 font-medium transition-colors ${
                streakMode === "joint_all"
                  ? "bg-[var(--accent-tint)] text-[var(--accent-soft)]"
                  : "text-[var(--text-muted)]"
              }`}
            >
              {t.activity.jointBtn}
            </button>
            <button
              onClick={() => setStreakMode("shared_any")}
              className={`rounded-lg px-3 py-1 font-medium transition-colors ${
                streakMode === "shared_any"
                  ? "bg-[var(--accent-tint)] text-[var(--accent-soft)]"
                  : "text-[var(--text-muted)]"
              }`}
            >
              {t.activity.sharedBtn}
            </button>
          </div>
        }
      >
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
          <div className="rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-elevated)] p-3">
            <div className="text-[11px] text-[var(--text-muted)]">{t.activity.currentStreak}</div>
            <div className="mt-1 text-xl font-bold tabular-nums text-[var(--accent-soft)]">
              {activeStreak.current_streak} {t.activity.daysUnit}
            </div>
          </div>
          <div className="rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-elevated)] p-3">
            <div className="text-[11px] text-[var(--text-muted)]">{t.activity.maxStreak}</div>
            <div className="mt-1 text-xl font-bold tabular-nums">
              {activeStreak.max_streak} {t.activity.daysUnit}
            </div>
          </div>
          <div className="rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-elevated)] p-3">
            <div className="text-[11px] text-[var(--text-muted)]">{t.activity.activeDays}</div>
            <div className="mt-1 text-xl font-bold tabular-nums">
              {formatNumber(activeStreak.active_days, language)}
            </div>
          </div>
          <div className="rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-elevated)] p-3">
            <div className="text-[11px] text-[var(--text-muted)]">{t.activity.maxBreak}</div>
            <div className="mt-1 text-xl font-bold tabular-nums">
              {activeStreak.longest_break_days} {t.activity.daysUnit}
            </div>
          </div>
        </div>

        {/* GitHub-style calendar grid */}
        <div className="mt-4">
          <div className="mb-2 text-[11px] text-[var(--text-muted)]">
            {t.activity.calendarTitle(streaksRep.calendar_days.length)}
          </div>
          <div className="flex flex-wrap gap-1">
            {streaksRep.calendar_days.slice(-365).map((d) => {
              const activeInMode = streakMode === "shared_any" ? true : d.is_joint;
              const ratio = d.count / maxDayCount;
              let bg = "bg-[var(--bg-elevated)]";
              if (activeInMode) {
                if (ratio > 0.7) bg = "bg-[#C4B5FD]";
                else if (ratio > 0.45) bg = "bg-[#8B5CF6]";
                else if (ratio > 0.2) bg = "bg-[#6D28D9]";
                else bg = "bg-[#4C1D95]";
              }
              return (
                <div
                  key={d.date}
                  title={`${d.date}: ${d.count} ${t.activity.msgsShort}${
                    d.is_joint ? t.activity.jointDayNote : ""
                  }`}
                  className={`h-3 w-3 rounded-[3px] ${bg}`}
                />
              );
            })}
          </div>
        </div>

        {activeStreak.history.length > 0 && (
          <div className="mt-4 flex flex-wrap gap-2">
            {activeStreak.history.slice(0, 6).map((h, i) => (
              <span
                key={`${h.start_date}-${i}`}
                className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-elevated)] px-2.5 py-1 text-[11px] text-[var(--text-secondary)]"
              >
                <b className="text-[var(--accent-soft)]">
                  {h.length_days} {t.activity.daysUnit}
                </b>{" "}
                ({h.start_date} → {h.end_date})
              </span>
            ))}
          </div>
        )}
      </BentoCard>
    </div>
  );
};
