import React from "react";
import { ImportModal } from "@/components/ImportModal";
import { DashboardShell } from "@/layouts/DashboardShell";
import { ActivityPage } from "@/pages/ActivityPage";
import { BrightMomentsPage } from "@/pages/BrightMomentsPage";
import { EmptyStatePage } from "@/pages/EmptyStatePage";
import { MessageExplorerPage } from "@/pages/MessageExplorerPage";
import { OverviewPage } from "@/pages/OverviewPage";
import { SessionsPage } from "@/pages/SessionsPage";
import { SettingsPage } from "@/pages/SettingsPage";
import { StatisticsPage } from "@/pages/StatisticsPage";
import { WordsPage } from "@/pages/WordsPage";
import { AppProvider, useAppStore } from "@/store/useAppStore";

const AppContent: React.FC = () => {
  const { activeChatId, activeSection, loadingChats } = useAppStore();

  const renderPage = () => {
    if (activeSection === "settings") {
      return <SettingsPage />;
    }
    if (loadingChats) {
      return (
        <div className="h-64 animate-pulse rounded-[14px] border border-[var(--border-subtle)] bg-[var(--bg-surface)]" />
      );
    }
    if (!activeChatId) {
      return <EmptyStatePage />;
    }

    switch (activeSection) {
      case "overview":
        return <OverviewPage />;
      case "statistics":
        return <StatisticsPage />;
      case "activity":
        return <ActivityPage />;
      case "sessions":
        return <SessionsPage />;
      case "words":
        return <WordsPage />;
      case "bright-moments":
        return <BrightMomentsPage />;
      case "explorer":
        return <MessageExplorerPage />;
      default:
        return <OverviewPage />;
    }
  };

  return (
    <DashboardShell>
      {renderPage()}
      <ImportModal />
    </DashboardShell>
  );
};

export const App: React.FC = () => {
  return (
    <AppProvider>
      <AppContent />
    </AppProvider>
  );
};

export default App;
