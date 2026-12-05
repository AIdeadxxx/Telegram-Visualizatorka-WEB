import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { TRANSLATIONS, type Language } from "@/i18n/translations";
import { api } from "@/services/api";
import type { ChatMetadata, NavSection } from "@/types/analytics";

export interface ExplorerJumpTarget {
  aroundSourceId?: string;
  aroundSeq?: number;
  searchQuery?: string;
  nonce: number;
}

interface AppContextValue {
  chats: ChatMetadata[];
  activeChatId: string | null;
  activeChat: ChatMetadata | null;
  activeSection: NavSection;
  theme: "dark" | "light";
  language: Language;
  t: (typeof TRANSLATIONS)[Language];
  importOpen: boolean;
  loadingChats: boolean;
  explorerTarget: ExplorerJumpTarget | null;
  setActiveChatId: (id: string | null) => void;
  setActiveSection: (section: NavSection) => void;
  toggleTheme: () => void;
  setLanguage: (lang: Language) => void;
  setImportOpen: (open: boolean) => void;
  refreshChats: (selectId?: string) => Promise<void>;
  jumpToMessage: (target: Omit<ExplorerJumpTarget, "nonce">) => void;
}

const LANG_STORAGE_KEY = "tg_analyzer_lang";

const AppContext = createContext<AppContextValue | null>(null);

export const AppProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [chats, setChats] = useState<ChatMetadata[]>([]);
  const [activeChatId, setActiveChatId] = useState<string | null>(null);
  const [activeSection, setActiveSection] = useState<NavSection>("overview");
  const [theme, setTheme] = useState<"dark" | "light">("dark");
  const [language, setLanguageState] = useState<Language>(() => {
    try {
      const saved = window.localStorage.getItem(LANG_STORAGE_KEY);
      return saved === "en" ? "en" : "ru";
    } catch {
      return "ru";
    }
  });
  const [importOpen, setImportOpen] = useState(false);
  const [loadingChats, setLoadingChats] = useState(true);
  const [explorerTarget, setExplorerTarget] = useState<ExplorerJumpTarget | null>(null);

  useEffect(() => {
    const root = document.documentElement;
    root.classList.remove("dark", "light");
    root.classList.add(theme);
  }, [theme]);

  useEffect(() => {
    document.documentElement.lang = language;
    try {
      window.localStorage.setItem(LANG_STORAGE_KEY, language);
    } catch {
      // ignore storage failure
    }
  }, [language]);

  const setLanguage = useCallback((lang: Language) => {
    setLanguageState(lang);
  }, []);

  const refreshChats = useCallback(async (selectId?: string) => {
    setLoadingChats(true);
    try {
      const list = await api.listChats();
      setChats(list);
      if (selectId) {
        setActiveChatId(selectId);
      } else {
        setActiveChatId((prev) => {
          if (prev && list.some((c) => c.id === prev)) return prev;
          return list[0]?.id ?? null;
        });
      }
    } catch {
      // Backend might still be starting
    } finally {
      setLoadingChats(false);
    }
  }, []);

  useEffect(() => {
    void refreshChats();
  }, [refreshChats]);

  const toggleTheme = useCallback(() => {
    setTheme((t) => (t === "dark" ? "light" : "dark"));
  }, []);

  const jumpToMessage = useCallback((target: Omit<ExplorerJumpTarget, "nonce">) => {
    setExplorerTarget({ ...target, nonce: Date.now() });
    setActiveSection("explorer");
  }, []);

  const activeChat = chats.find((c) => c.id === activeChatId) ?? null;

  return (
    <AppContext.Provider
      value={{
        chats,
        activeChatId,
        activeChat,
        activeSection,
        theme,
        language,
        t: TRANSLATIONS[language],
        importOpen,
        loadingChats,
        explorerTarget,
        setActiveChatId,
        setActiveSection,
        toggleTheme,
        setLanguage,
        setImportOpen,
        refreshChats,
        jumpToMessage,
      }}
    >
      {children}
    </AppContext.Provider>
  );
};

export function useAppStore(): AppContextValue {
  const ctx = useContext(AppContext);
  if (!ctx) throw new Error("useAppStore must be used within AppProvider");
  return ctx;
}
