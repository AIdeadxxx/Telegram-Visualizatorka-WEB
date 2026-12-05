import React, { useEffect, useRef, useState } from "react";
import {
  BarChart3,
  CalendarClock,
  ChevronLeft,
  ChevronRight,
  Clock3,
  LayoutDashboard,
  MessageSquareText,
  Moon,
  Search,
  Settings,
  Sparkles,
  Sun,
  Trash2,
  Upload,
  WholeWord,
} from "lucide-react";
import { api } from "@/services/api";
import { useAppStore } from "@/store/useAppStore";
import type { NavSection } from "@/types/analytics";
import { cn, formatNumber } from "@/utils/format";

interface NavItem {
  id: NavSection;
  label: string;
  icon: React.ReactNode;
  group: "ANALYTICS" | "DISCOVERY" | "SYSTEM";
}

const NAV_ITEMS: NavItem[] = [
  { id: "overview", label: "Overview", icon: <LayoutDashboard className="h-4 w-4" />, group: "ANALYTICS" },
  { id: "statistics", label: "Statistics", icon: <BarChart3 className="h-4 w-4" />, group: "ANALYTICS" },
  { id: "activity", label: "Activity & Timeline", icon: <CalendarClock className="h-4 w-4" />, group: "ANALYTICS" },
  { id: "sessions", label: "Conversation Sessions", icon: <Clock3 className="h-4 w-4" />, group: "ANALYTICS" },
  { id: "words", label: "Words & Phrases", icon: <WholeWord className="h-4 w-4" />, group: "ANALYTICS" },
  { id: "bright-moments", label: "Bright Moments", icon: <Sparkles className="h-4 w-4" />, group: "DISCOVERY" },
  { id: "explorer", label: "Message Explorer", icon: <MessageSquareText className="h-4 w-4" />, group: "DISCOVERY" },
  { id: "settings", label: "Settings", icon: <Settings className="h-4 w-4" />, group: "SYSTEM" },
];

interface DashboardShellProps {
  children: React.ReactNode;
  brightMomentsCount?: number;
}

export const DashboardShell: React.FC<DashboardShellProps> = ({
  children,
  brightMomentsCount,
}) => {
  const {
    chats,
    activeChatId,
    activeChat,
    activeSection,
    theme,
    language,
    t,
    setActiveChatId,
    setActiveSection,
    toggleTheme,
    setImportOpen,
    refreshChats,
    jumpToMessage,
  } = useAppStore();

  const [collapsed, setCollapsed] = useState(false);
  const [globalQuery, setGlobalQuery] = useState("");
  const searchInputRef = useRef<HTMLInputElement | null>(null);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        searchInputRef.current?.focus();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  const handleGlobalSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeChatId || !globalQuery.trim()) return;
    jumpToMessage({ searchQuery: globalQuery.trim() });
  };

  const handleDeleteCurrentChat = async () => {
    if (!activeChat) return;
    if (!window.confirm(t.shell.deleteChatConfirm(activeChat.name))) return;
    await api.deleteChat(activeChat.id);
    await refreshChats();
  };

  const activeNav = NAV_ITEMS.find((i) => i.id === activeSection);

  return (
    <div className="flex min-h-screen bg-[var(--bg-canvas)] text-[var(--text-primary)]">
      {/* Left Sidebar */}
      <aside
        className={cn(
          "sticky top-0 flex h-screen shrink-0 flex-col border-r border-[var(--border-subtle)] bg-[var(--bg-surface)] transition-all duration-200",
          collapsed ? "w-[74px]" : "w-[252px]"
        )}
      >
        {/* Brand */}
        <div className="flex h-16 items-center justify-between px-4">
          <div className="flex items-center gap-2.5 overflow-hidden">
            <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-[var(--accent-primary)] text-white shadow-sm">
              <Sparkles className="h-4 w-4" />
            </div>
            {!collapsed && (
              <div className="min-w-0 leading-tight">
                <div className="truncate text-[14px] font-bold tracking-tight">
                  Telegram
                </div>
                <div className="truncate text-[11px] font-medium text-[var(--accent-soft)]">
                  Analyzer
                </div>
              </div>
            )}
          </div>
          <button
            onClick={() => setCollapsed((c) => !c)}
            className="rounded-lg p-1.5 text-[var(--text-muted)] hover:bg-[var(--bg-hover)] hover:text-[var(--text-primary)]"
            aria-label={t.shell.collapseSidebar}
          >
            {collapsed ? (
              <ChevronRight className="h-4 w-4" />
            ) : (
              <ChevronLeft className="h-4 w-4" />
            )}
          </button>
        </div>

        {/* Navigation Groups */}
        <nav className="flex-1 overflow-y-auto px-3 py-2 space-y-5">
          {(["ANALYTICS", "DISCOVERY", "SYSTEM"] as const).map((grp) => (
            <div key={grp}>
              {!collapsed && (
                <div className="mb-1.5 px-2.5 text-[10px] font-semibold uppercase tracking-wider text-[var(--text-muted)]">
                  {t.shell.groups[grp]}
                </div>
              )}
              <div className="space-y-1">
                {NAV_ITEMS.filter((item) => item.group === grp).map((item) => {
                  const isActive = activeSection === item.id;
                  return (
                    <button
                      key={item.id}
                      onClick={() => setActiveSection(item.id)}
                      title={collapsed ? item.label : undefined}
                      className={cn(
                        "flex w-full items-center justify-between rounded-[10px] px-3 py-2 text-[13px] font-medium transition-colors",
                        isActive
                          ? "bg-[var(--accent-pill)] text-[var(--accent-pill-text)] font-semibold shadow-sm"
                          : "text-[var(--text-secondary)] hover:bg-[var(--bg-hover)] hover:text-[var(--text-primary)]"
                      )}
                    >
                      <span className="flex items-center gap-2.5 truncate">
                        {item.icon}
                        {!collapsed && <span className="truncate">{item.label}</span>}
                      </span>
                      {!collapsed &&
                        item.id === "bright-moments" &&
                        typeof brightMomentsCount === "number" &&
                        brightMomentsCount > 0 && (
                          <span
                            className={cn(
                              "ml-2 rounded-full px-1.5 py-0.5 text-[10px] font-bold tabular-nums",
                              isActive
                                ? "bg-black/20 text-[var(--accent-pill-text)]"
                                : "bg-[var(--accent-tint)] text-[var(--accent-soft)]"
                            )}
                          >
                            {brightMomentsCount}
                          </span>
                        )}
                    </button>
                  );
                })}
              </div>
            </div>
          ))}
        </nav>

        {/* Bottom Chat Switcher & Theme Toggle */}
        <div className="border-t border-[var(--border-subtle)] p-3 space-y-2.5">
          {!collapsed && (
            <div className="rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-elevated)] p-2.5">
              <div className="text-[10px] font-semibold uppercase tracking-wider text-[var(--text-muted)]">
                {t.shell.activeChat}
              </div>
              {chats.length > 0 ? (
                <select
                  value={activeChatId ?? ""}
                  onChange={(e) => setActiveChatId(e.target.value)}
                  className="mt-1.5 w-full rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-surface)] px-2 py-1.5 text-xs font-medium text-[var(--text-primary)] focus:border-[var(--accent-primary)] focus:outline-none"
                >
                  {chats.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.name} ({formatNumber(c.total_messages, language)})
                    </option>
                  ))}
                </select>
              ) : (
                <div className="mt-1 text-xs text-[var(--text-muted)]">
                  {t.shell.noChats}
                </div>
              )}
            </div>
          )}

          <button
            onClick={toggleTheme}
            className="flex w-full items-center justify-between rounded-xl px-2.5 py-2 text-xs font-medium text-[var(--text-secondary)] hover:bg-[var(--bg-hover)] hover:text-[var(--text-primary)]"
          >
            <span className="flex items-center gap-2">
              {theme === "dark" ? (
                <Moon className="h-4 w-4 text-[var(--accent-soft)]" />
              ) : (
                <Sun className="h-4 w-4 text-[var(--accent-primary)]" />
              )}
              {!collapsed && <span>{t.shell.darkMode}</span>}
            </span>
            {!collapsed && (
              <span
                className={cn(
                  "flex h-5 w-9 items-center rounded-full p-0.5 transition-colors",
                  theme === "dark" ? "bg-[var(--accent-primary)]" : "bg-[var(--border-subtle)]"
                )}
              >
                <span
                  className={cn(
                    "h-4 w-4 rounded-full bg-white transition-transform",
                    theme === "dark" ? "translate-x-4" : "translate-x-0"
                  )}
                />
              </span>
            )}
          </button>
        </div>
      </aside>

      {/* Main Column */}
      <div className="flex min-w-0 flex-1 flex-col">
        {/* Top Bar */}
        <header className="sticky top-0 z-20 flex h-16 items-center justify-between gap-4 border-b border-[var(--border-subtle)] bg-[var(--bg-canvas)]/90 px-6 backdrop-blur-sm">
          <div className="min-w-0">
            <div className="flex items-center gap-1.5 text-[12px] text-[var(--text-muted)]">
              <span>Chats</span>
              <span>›</span>
              <span className="truncate max-w-[200px] text-[var(--text-secondary)]">
                {activeChat ? activeChat.name : t.shell.notSelected}
              </span>
              <span>›</span>
              <span className="font-medium text-[var(--text-primary)]">
                {activeNav?.label}
              </span>
            </div>
          </div>

          <div className="flex items-center gap-2.5">
            <form onSubmit={handleGlobalSearchSubmit} className="relative hidden md:block">
              <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-[var(--text-muted)]" />
              <input
                ref={searchInputRef}
                value={globalQuery}
                onChange={(e) => setGlobalQuery(e.target.value)}
                placeholder={t.shell.searchPlaceholder}
                className="h-9 w-64 rounded-[10px] border border-[var(--border-subtle)] bg-[var(--bg-surface)] pl-8 pr-12 text-xs text-[var(--text-primary)] placeholder:text-[var(--text-muted)] focus:border-[var(--accent-primary)] focus:outline-none"
              />
              <kbd className="pointer-events-none absolute right-2 top-1/2 -translate-y-1/2 rounded border border-[var(--border-subtle)] bg-[var(--bg-elevated)] px-1.5 py-0.5 font-mono text-[10px] text-[var(--text-muted)]">
                ⌘K
              </kbd>
            </form>

            {activeChat && (
              <button
                onClick={handleDeleteCurrentChat}
                title={t.shell.deleteChatTitle}
                className="flex h-9 w-9 items-center justify-center rounded-[10px] border border-[var(--border-subtle)] bg-[var(--bg-surface)] text-[var(--text-secondary)] hover:border-[var(--status-negative)]/40 hover:text-[var(--status-negative)]"
              >
                <Trash2 className="h-4 w-4" />
              </button>
            )}

            <button
              onClick={() => setImportOpen(true)}
              className="inline-flex h-9 items-center gap-2 rounded-[10px] bg-[var(--text-primary)] px-3.5 text-xs font-semibold text-[var(--bg-canvas)] transition-opacity hover:opacity-90"
            >
              <Upload className="h-3.5 w-3.5" />
              <span>{t.shell.importJson}</span>
            </button>
          </div>
        </header>

        {/* Page Body */}
        <main className="flex-1 p-6">{children}</main>
      </div>
    </div>
  );
};
