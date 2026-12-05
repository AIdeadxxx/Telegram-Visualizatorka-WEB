import React, { useEffect, useRef, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  FileJson,
  Loader2,
  ShieldCheck,
  Upload,
  X,
} from "lucide-react";
import { api } from "@/services/api";
import { useAppStore } from "@/store/useAppStore";
import type { ChatMetadata, JobStatus } from "@/types/analytics";
import { formatDateShort, formatNumber } from "@/utils/format";

export const ImportModal: React.FC = () => {
  const { importOpen, setImportOpen, refreshChats, language, t } = useAppStore();
  const [files, setFiles] = useState<File[]>([]);
  const [dragging, setDragging] = useState(false);
  const [job, setJob] = useState<JobStatus | null>(null);
  const [importedMeta, setImportedMeta] = useState<ChatMetadata | null>(null);
  const [error, setError] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement | null>(null);

  useEffect(() => {
    if (!job || (job.status !== "pending" && job.status !== "running")) return;
    const timer = window.setInterval(async () => {
      try {
        const next = await api.getJobStatus(job.job_id);
        setJob(next);
        if (next.status === "completed" && next.chat_id) {
          window.clearInterval(timer);
          await refreshChats(next.chat_id);
          const list = await api.listChats();
          const found = list.find((c) => c.id === next.chat_id) ?? null;
          setImportedMeta(found);
        } else if (next.status === "failed" || next.status === "cancelled") {
          window.clearInterval(timer);
          if (next.error) setError(next.error);
        }
      } catch (e) {
        window.clearInterval(timer);
        setError(e instanceof Error ? e.message : t.importModal.trackError);
      }
    }, 350);
    return () => window.clearInterval(timer);
  }, [job, refreshChats, t.importModal.trackError]);

  if (!importOpen) return null;

  const handleClose = () => {
    if (job && (job.status === "pending" || job.status === "running")) return;
    setFiles([]);
    setJob(null);
    setImportedMeta(null);
    setError(null);
    setImportOpen(false);
  };

  const handleSelectFiles = (selected: FileList | null) => {
    if (!selected) return;
    const arr = Array.from(selected).filter((f) => f.name.toLowerCase().endsWith(".json"));
    setFiles((prev) => {
      const map = new Map(prev.map((f) => [f.name, f]));
      arr.forEach((f) => map.set(f.name, f));
      return Array.from(map.values());
    });
    setError(null);
  };

  const handleStartImport = async () => {
    if (files.length === 0) return;
    setError(null);
    setImportedMeta(null);
    try {
      const tzOffsetMinutes = -new Date().getTimezoneOffset();
      const started = await api.importChats(files, tzOffsetMinutes);
      setJob(started);
    } catch (e) {
      setError(e instanceof Error ? e.message : t.importModal.importError);
    }
  };

  const handleCancelJob = async () => {
    if (!job) return;
    await api.cancelJob(job.job_id);
  };

  const isRunning = job && (job.status === "pending" || job.status === "running");

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4">
      <div className="w-full max-w-xl rounded-2xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-6 shadow-2xl">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-lg font-semibold text-[var(--text-primary)]">
              {t.importModal.title}
            </h2>
            <p className="mt-0.5 text-xs text-[var(--text-secondary)]">
              {t.importModal.subtitle}
            </p>
          </div>
          <button
            onClick={handleClose}
            disabled={Boolean(isRunning)}
            className="rounded-lg p-1.5 text-[var(--text-secondary)] hover:bg-[var(--bg-hover)] disabled:opacity-40"
            aria-label={t.importModal.close}
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Privacy badge */}
        <div className="mt-4 flex items-center gap-2 rounded-xl border border-[var(--border-accent)] bg-[var(--accent-tint)] px-3.5 py-2.5 text-xs text-[var(--accent-soft)]">
          <ShieldCheck className="h-4 w-4 shrink-0" />
          <span>{t.importModal.privacy}</span>
        </div>

        {/* Dropzone */}
        {!importedMeta && (
          <div
            onDragOver={(e) => {
              e.preventDefault();
              setDragging(true);
            }}
            onDragLeave={() => setDragging(false)}
            onDrop={(e) => {
              e.preventDefault();
              setDragging(false);
              handleSelectFiles(e.dataTransfer.files);
            }}
            onClick={() => !isRunning && inputRef.current?.click()}
            className={`mt-4 flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed p-7 text-center transition-colors ${
              dragging
                ? "border-[var(--accent-primary)] bg-[var(--accent-tint)]"
                : "border-[var(--border-subtle)] bg-[var(--bg-elevated)] hover:border-[var(--accent-soft)]"
            }`}
          >
            <input
              ref={inputRef}
              type="file"
              accept=".json,application/json"
              multiple
              className="hidden"
              onChange={(e) => handleSelectFiles(e.target.files)}
            />
            <Upload className="h-8 w-8 text-[var(--accent-soft)]" />
            <p className="mt-2 text-sm font-medium text-[var(--text-primary)]">
              {t.importModal.dropPrefix}{" "}
              <code className="text-[var(--accent-soft)]">result.json</code>{" "}
              {t.importModal.dropSuffix}
            </p>
            <p className="mt-1 text-xs text-[var(--text-muted)]">{t.importModal.dropHint}</p>
          </div>
        )}

        {/* Selected files */}
        {files.length > 0 && !importedMeta && (
          <div className="mt-4 space-y-1.5">
            {files.map((f) => (
              <div
                key={f.name}
                className="flex items-center justify-between rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-elevated)] px-3 py-2 text-xs"
              >
                <div className="flex items-center gap-2 truncate">
                  <FileJson className="h-4 w-4 text-[var(--accent-soft)]" />
                  <span className="truncate font-medium text-[var(--text-primary)]">
                    {f.name}
                  </span>
                  <span className="text-[var(--text-muted)]">
                    ({(f.size / 1024).toFixed(1)} KB)
                  </span>
                </div>
                {!isRunning && (
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      setFiles((prev) => prev.filter((x) => x.name !== f.name));
                    }}
                    className="text-[var(--text-muted)] hover:text-[var(--status-negative)]"
                  >
                    <X className="h-4 w-4" />
                  </button>
                )}
              </div>
            ))}
          </div>
        )}

        {/* Progress */}
        {job && (isRunning || job.status === "cancelled") && (
          <div className="mt-4 rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-elevated)] p-4">
            <div className="flex items-center justify-between text-xs">
              <span className="flex items-center gap-2 font-medium text-[var(--text-primary)]">
                <Loader2 className="h-4 w-4 animate-spin text-[var(--accent-primary)]" />
                {t.importModal.stagePrefix} {job.stage}/{job.total_stages}:{" "}
                {t.importModal.stages[job.stage] ?? job.stage_label}
              </span>
              <span className="font-mono text-[var(--accent-soft)]">
                {job.progress_percent}%
              </span>
            </div>
            <div className="mt-2.5 h-2 w-full overflow-hidden rounded-full bg-[var(--bg-surface)]">
              <div
                className="h-full rounded-full bg-[var(--accent-primary)] transition-all duration-300"
                style={{ width: `${job.progress_percent}%` }}
              />
            </div>
            {isRunning && (
              <div className="mt-3 flex justify-end">
                <button
                  onClick={handleCancelJob}
                  className="rounded-lg border border-[var(--border-subtle)] px-3 py-1 text-xs text-[var(--text-secondary)] hover:bg-[var(--bg-hover)]"
                >
                  {t.importModal.cancel}
                </button>
              </div>
            )}
          </div>
        )}

        {/* Error */}
        {error && (
          <div className="mt-4 flex items-start gap-2 rounded-xl border border-[var(--status-negative)]/40 bg-[var(--status-negative-bg)] p-3 text-xs text-[var(--status-negative)]">
            <AlertTriangle className="h-4 w-4 shrink-0 mt-0.5" />
            <span>{error}</span>
          </div>
        )}

        {/* Result summary */}
        {importedMeta && (
          <div className="mt-4 rounded-xl border border-[var(--status-positive)]/35 bg-[var(--bg-elevated)] p-4">
            <div className="flex items-center gap-2 text-sm font-semibold text-[var(--status-positive)]">
              <CheckCircle2 className="h-5 w-5" />
              {t.importModal.successTitle}
            </div>
            <div className="mt-3 grid grid-cols-2 gap-3 text-xs">
              <div>
                <div className="text-[var(--text-muted)]">{t.importModal.chatName}</div>
                <div className="font-medium text-[var(--text-primary)]">{importedMeta.name}</div>
              </div>
              <div>
                <div className="text-[var(--text-muted)]">{t.importModal.messagesCount}</div>
                <div className="font-mono font-semibold text-[var(--text-primary)]">
                  {formatNumber(importedMeta.total_messages, language)}
                </div>
              </div>
              <div>
                <div className="text-[var(--text-muted)]">{t.importModal.firstMsg}</div>
                <div className="text-[var(--text-primary)]">
                  {formatDateShort(importedMeta.first_message_iso, language)}
                </div>
              </div>
              <div>
                <div className="text-[var(--text-muted)]">{t.importModal.lastMsg}</div>
                <div className="text-[var(--text-primary)]">
                  {formatDateShort(importedMeta.last_message_iso, language)}
                </div>
              </div>
              <div className="col-span-2">
                <div className="text-[var(--text-muted)]">{t.importModal.participants}</div>
                <div className="mt-1 flex flex-wrap gap-1.5">
                  {importedMeta.participants.map((p) => (
                    <span
                      key={p.sender_id}
                      className="rounded-md bg-[var(--accent-tint)] px-2 py-0.5 text-[11px] text-[var(--accent-soft)]"
                    >
                      {p.sender_name} ({p.percentage}%)
                    </span>
                  ))}
                </div>
              </div>
            </div>
            {importedMeta.warnings_count > 0 && (
              <div className="mt-3 rounded-lg bg-[var(--status-warning-bg)] p-2.5 text-[11px] text-[var(--status-warning)]">
                {t.importModal.warningsNote(importedMeta.warnings_count)}
              </div>
            )}
          </div>
        )}

        {/* Footer actions */}
        <div className="mt-5 flex justify-end gap-2">
          {importedMeta ? (
            <button
              onClick={handleClose}
              className="rounded-xl bg-[var(--accent-primary)] px-4 py-2 text-xs font-semibold text-white hover:opacity-90"
            >
              {t.importModal.goToAnalytics}
            </button>
          ) : (
            <>
              <button
                onClick={handleClose}
                disabled={Boolean(isRunning)}
                className="rounded-xl border border-[var(--border-subtle)] px-4 py-2 text-xs font-medium text-[var(--text-secondary)] hover:bg-[var(--bg-hover)] disabled:opacity-40"
              >
                {t.importModal.cancel}
              </button>
              <button
                onClick={handleStartImport}
                disabled={files.length === 0 || Boolean(isRunning)}
                className="rounded-xl bg-[var(--accent-primary)] px-4 py-2 text-xs font-semibold text-white hover:opacity-90 disabled:opacity-40"
              >
                {t.importModal.start}
              </button>
            </>
          )}
        </div>
      </div>
    </div>
  );
};
