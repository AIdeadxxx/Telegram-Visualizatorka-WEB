import React, { useEffect, useState } from "react";
import { Check, Globe, Save, Settings, ShieldAlert, Trash2 } from "lucide-react";
import { BentoCard } from "@/components/BentoCard";
import { api } from "@/services/api";
import { useAppStore } from "@/store/useAppStore";
import type { AnalyzerConfig } from "@/types/analytics";

export const SettingsPage: React.FC = () => {
  const { refreshChats, language, setLanguage, t } = useAppStore();
  const [cfg, setCfg] = useState<AnalyzerConfig | null>(null);
  const [saving, setSaving] = useState(false);
  const [savedOk, setSavedOk] = useState(false);

  useEffect(() => {
    api.getConfig().then(setCfg);
  }, []);

  const handleSave = async () => {
    if (!cfg) return;
    setSaving(true);
    setSavedOk(false);
    try {
      const updated = await api.updateConfig(cfg);
      setCfg(updated);
      setSavedOk(true);
      window.setTimeout(() => setSavedOk(false), 2500);
    } finally {
      setSaving(false);
    }
  };

  const handleClearDb = async () => {
    if (!window.confirm(t.settings.clearConfirm)) {
      return;
    }
    await api.clearDatabase();
    await refreshChats();
  };

  return (
    <div className="space-y-4 max-w-4xl">
      {/* Language Selector */}
      <BentoCard
        title={t.settings.languageTitle}
        subtitle={t.settings.languageSub}
        icon={<Globe className="h-4 w-4" />}
        action={
          <div className="inline-flex rounded-[10px] border border-[var(--border-subtle)] bg-[var(--bg-elevated)] p-0.5 text-xs">
            <button
              onClick={() => setLanguage("ru")}
              className={`rounded-lg px-3.5 py-1.5 font-medium transition-colors ${
                language === "ru"
                  ? "bg-[var(--accent-pill)] text-[var(--accent-pill-text)] font-semibold"
                  : "text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
              }`}
            >
              {t.settings.langRu}
            </button>
            <button
              onClick={() => setLanguage("en")}
              className={`rounded-lg px-3.5 py-1.5 font-medium transition-colors ${
                language === "en"
                  ? "bg-[var(--accent-pill)] text-[var(--accent-pill-text)] font-semibold"
                  : "text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
              }`}
            >
              {t.settings.langEn}
            </button>
          </div>
        }
      >
        <div className="flex flex-wrap items-center gap-3 text-xs text-[var(--text-secondary)]">
          <span className="rounded-lg bg-[var(--accent-tint)] px-2.5 py-1 font-medium text-[var(--accent-soft)]">
            {language === "ru" ? "RU · Русский" : "EN · English"}
          </span>
          <span>
            {language === "ru"
              ? "Переключает язык навигации, карточек, графиков, дат и фильтров без перезагрузки."
              : "Switches navigation, cards, charts, date formatting, and filters immediately without reload."}
          </span>
        </div>
      </BentoCard>

      {!cfg ? (
        <div className="h-48 animate-pulse rounded-[14px] border border-[var(--border-subtle)] bg-[var(--bg-surface)]" />
      ) : (
        <BentoCard
          title={t.settings.paramsTitle}
          subtitle={t.settings.paramsSub}
          icon={<Settings className="h-4 w-4" />}
          action={
            <button
              onClick={handleSave}
              disabled={saving}
              className="inline-flex items-center gap-2 rounded-xl bg-[var(--accent-primary)] px-4 py-2 text-xs font-semibold text-white hover:opacity-90 disabled:opacity-50"
            >
              {savedOk ? <Check className="h-4 w-4" /> : <Save className="h-4 w-4" />}
              <span>{savedOk ? t.settings.saved : t.settings.saveBtn}</span>
            </button>
          }
        >
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <label className="space-y-1 text-xs">
              <span className="text-[var(--text-secondary)]">{t.settings.sessionGap}</span>
              <input
                type="number"
                step="0.5"
                value={cfg.sessions.default_gap_hours}
                onChange={(e) =>
                  setCfg({
                    ...cfg,
                    sessions: { ...cfg.sessions, default_gap_hours: Number(e.target.value) || 4 },
                  })
                }
                className="w-full rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-elevated)] px-3 py-2 text-[var(--text-primary)]"
              />
            </label>

            <label className="space-y-1 text-xs">
              <span className="text-[var(--text-secondary)]">{t.settings.burstWindow}</span>
              <input
                type="number"
                value={cfg.bright_moments.window_minutes}
                onChange={(e) =>
                  setCfg({
                    ...cfg,
                    bright_moments: {
                      ...cfg.bright_moments,
                      window_minutes: Number(e.target.value) || 30,
                    },
                  })
                }
                className="w-full rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-elevated)] px-3 py-2 text-[var(--text-primary)]"
              />
            </label>

            <label className="space-y-1 text-xs">
              <span className="text-[var(--text-secondary)]">{t.settings.zThreshold}</span>
              <input
                type="number"
                step="0.1"
                value={cfg.bright_moments.z_score_threshold}
                onChange={(e) =>
                  setCfg({
                    ...cfg,
                    bright_moments: {
                      ...cfg.bright_moments,
                      z_score_threshold: Number(e.target.value) || 2.2,
                    },
                  })
                }
                className="w-full rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-elevated)] px-3 py-2 text-[var(--text-primary)]"
              />
            </label>

            <label className="space-y-1 text-xs">
              <span className="text-[var(--text-secondary)]">{t.settings.fastReplySec}</span>
              <input
                type="number"
                value={cfg.bright_moments.fast_reply_threshold_sec}
                onChange={(e) =>
                  setCfg({
                    ...cfg,
                    bright_moments: {
                      ...cfg.bright_moments,
                      fast_reply_threshold_sec: Number(e.target.value) || 20,
                    },
                  })
                }
                className="w-full rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-elevated)] px-3 py-2 text-[var(--text-primary)]"
              />
            </label>

            <label className="space-y-1 text-xs">
              <span className="text-[var(--text-secondary)]">{t.settings.tfidfGrouping}</span>
              <select
                value={cfg.bright_moments.tfidf_grouping}
                onChange={(e) =>
                  setCfg({
                    ...cfg,
                    bright_moments: {
                      ...cfg.bright_moments,
                      tfidf_grouping: e.target.value as "day" | "week" | "month" | "session",
                    },
                  })
                }
                className="w-full rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-elevated)] px-3 py-2 text-[var(--text-primary)]"
              >
                <option value="day">{t.settings.tfidfDay}</option>
                <option value="week">{t.settings.tfidfWeek}</option>
                <option value="month">{t.settings.tfidfMonth}</option>
                <option value="session">{t.settings.tfidfSession}</option>
              </select>
            </label>

            <label className="space-y-1 text-xs">
              <span className="text-[var(--text-secondary)]">{t.settings.topN}</span>
              <input
                type="number"
                value={cfg.bright_moments.top_n}
                onChange={(e) =>
                  setCfg({
                    ...cfg,
                    bright_moments: {
                      ...cfg.bright_moments,
                      top_n: Number(e.target.value) || 40,
                    },
                  })
                }
                className="w-full rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-elevated)] px-3 py-2 text-[var(--text-primary)]"
              />
            </label>
          </div>
        </BentoCard>
      )}

      <BentoCard
        title={t.settings.privacyTitle}
        subtitle={t.settings.privacySub}
        icon={<ShieldAlert className="h-4 w-4" />}
      >
        <div className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-[var(--status-negative)]/30 bg-[var(--status-negative-bg)] p-4">
          <div className="text-xs text-[var(--text-primary)]">
            <div className="font-semibold">{t.settings.clearTitle}</div>
            <div className="mt-0.5 text-[var(--text-secondary)]">{t.settings.clearSub}</div>
          </div>
          <button
            onClick={handleClearDb}
            className="inline-flex items-center gap-2 rounded-xl bg-[var(--status-negative)] px-4 py-2 text-xs font-semibold text-white hover:opacity-90"
          >
            <Trash2 className="h-4 w-4" />
            <span>{t.settings.clearBtn}</span>
          </button>
        </div>
      </BentoCard>
    </div>
  );
};
