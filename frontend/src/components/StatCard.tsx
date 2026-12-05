import React from "react";
import { ArrowUpRight } from "lucide-react";
import { cn } from "@/utils/format";

interface StatCardProps {
  title: string;
  value: string | number;
  icon: React.ReactNode;
  badgeText?: string;
  badgeTone?: "positive" | "purple" | "neutral";
  subtext?: string;
  onClick?: () => void;
}

export const StatCard: React.FC<StatCardProps> = ({
  title,
  value,
  icon,
  badgeText,
  badgeTone = "positive",
  subtext,
  onClick,
}) => {
  return (
    <div
      onClick={onClick}
      className={cn(
        "rounded-[14px] border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-5 transition-colors",
        onClick && "cursor-pointer hover:border-[var(--border-accent)] hover:bg-[var(--bg-elevated)]"
      )}
    >
      <div className="flex items-start justify-between gap-2">
        <span className="text-[13px] font-medium text-[var(--text-secondary)]">
          {title}
        </span>
        <span className="flex h-8 w-8 items-center justify-center rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-elevated)] text-[var(--accent-soft)]">
          {icon}
        </span>
      </div>

      <div className="mt-2 text-[26px] font-bold tracking-tight text-[var(--text-primary)] tabular-nums">
        {value}
      </div>

      {(badgeText || subtext) && (
        <div className="mt-3 flex items-center gap-2 text-[12px]">
          {badgeText && (
            <span
              className={cn(
                "inline-flex items-center gap-1 rounded-md px-2 py-0.5 font-medium tabular-nums",
                badgeTone === "positive" &&
                  "bg-[var(--status-positive-bg)] text-[var(--status-positive)]",
                badgeTone === "purple" &&
                  "bg-[var(--accent-tint)] text-[var(--accent-soft)]",
                badgeTone === "neutral" &&
                  "bg-[var(--bg-elevated)] text-[var(--text-secondary)]"
              )}
            >
              {badgeTone === "positive" && <ArrowUpRight className="h-3 w-3" />}
              {badgeText}
            </span>
          )}
          {subtext && (
            <span className="truncate text-[var(--text-muted)]">{subtext}</span>
          )}
        </div>
      )}
    </div>
  );
};
