import React from "react";
import { ShieldCheck, Sparkles, Upload } from "lucide-react";
import { useAppStore } from "@/store/useAppStore";

export const EmptyStatePage: React.FC = () => {
  const { setImportOpen, t } = useAppStore();

  return (
    <div className="mx-auto flex max-w-2xl flex-col items-center justify-center py-16 text-center">
      <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-[var(--accent-tint)] text-[var(--accent-soft)]">
        <Sparkles className="h-7 w-7" />
      </div>
      <h1 className="mt-5 text-2xl font-bold tracking-tight text-[var(--text-primary)]">
        {t.empty.title}
      </h1>
      <p className="mt-2 max-w-lg text-sm text-[var(--text-secondary)]">
        {t.empty.subtitleStart}{" "}
        <code className="text-[var(--accent-soft)]">result.json</code> {t.empty.subtitleEnd}{" "}
        <b>Bright Moments</b>.
      </p>

      <button
        onClick={() => setImportOpen(true)}
        className="mt-6 inline-flex items-center gap-2 rounded-xl bg-[var(--accent-primary)] px-6 py-3 text-sm font-semibold text-white shadow-md hover:opacity-90"
      >
        <Upload className="h-4 w-4" />
        <span>{t.empty.cta}</span>
      </button>

      <div className="mt-6 flex items-center gap-2 rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] px-4 py-2.5 text-xs text-[var(--text-secondary)]">
        <ShieldCheck className="h-4 w-4 text-[var(--status-positive)]" />
        <span>{t.empty.privacy}</span>
      </div>
    </div>
  );
};
