import type {
  AnalyzerConfig,
  BrightMomentsReport,
  ChatMetadata,
  ExplorerResponse,
  JobStatus,
  OverviewPayload,
  SessionsReport,
  StatisticsReport,
  StreaksReport,
  TextAnalysisReport,
  TimeAnalysisReport,
} from "@/types/analytics";

const BASE = "/api";

async function request<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${url}`, init);
  if (!res.ok) {
    let msg = `HTTP ${res.status}`;
    try {
      const data = await res.json();
      msg = data.detail || data.message || msg;
    } catch {
      // ignore json parse error
    }
    throw new Error(msg);
  }
  return res.json() as Promise<T>;
}

export const api = {
  listChats: () => request<ChatMetadata[]>("/chats"),

  importChats: (files: File[], tzOffsetMinutes?: number) => {
    const form = new FormData();
    for (const f of files) {
      form.append("files", f);
    }
    if (tzOffsetMinutes !== undefined) {
      form.append("tz_offset_minutes", String(tzOffsetMinutes));
    }
    return request<JobStatus>("/chats/import", { method: "POST", body: form });
  },

  getJobStatus: (jobId: string) => request<JobStatus>(`/jobs/${jobId}`),

  cancelJob: (jobId: string) =>
    request<{ cancelled: boolean }>(`/jobs/${jobId}/cancel`, { method: "POST" }),

  deleteChat: (chatId: string) =>
    request<{ deleted: boolean }>(`/chats/${chatId}`, { method: "DELETE" }),

  clearDatabase: () =>
    request<{ cleared: boolean }>("/database", { method: "DELETE" }),

  getOverview: (chatId: string) =>
    request<OverviewPayload>(`/chats/${chatId}/overview`),

  getStatistics: (chatId: string) =>
    request<StatisticsReport>(`/chats/${chatId}/statistics`),

  getSessions: (chatId: string, gapHours?: number) =>
    request<SessionsReport>(
      `/chats/${chatId}/sessions${gapHours ? `?gap_hours=${gapHours}` : ""}`
    ),

  getTimeAnalysis: (chatId: string, tzOffsetMinutes?: number | null) =>
    request<TimeAnalysisReport>(
      `/chats/${chatId}/time-analysis${
        tzOffsetMinutes !== undefined && tzOffsetMinutes !== null
          ? `?tz_offset_minutes=${tzOffsetMinutes}`
          : ""
      }`
    ),

  getStreaks: (chatId: string) =>
    request<StreaksReport>(`/chats/${chatId}/streaks`),

  getTextAnalysis: (chatId: string, mode: "raw" | "normalized") =>
    request<TextAnalysisReport>(`/chats/${chatId}/text-analysis?mode=${mode}`),

  getBrightMoments: (chatId: string, params?: Record<string, string | number | undefined>) => {
    const qs = new URLSearchParams();
    if (params) {
      Object.entries(params).forEach(([k, v]) => {
        if (v !== undefined && v !== "") qs.set(k, String(v));
      });
    }
    const qStr = qs.toString();
    return request<BrightMomentsReport>(
      `/chats/${chatId}/bright-moments${qStr ? `?${qStr}` : ""}`
    );
  },

  getMessages: (
    chatId: string,
    params: {
      q?: string;
      sender_id?: string;
      date_from?: string;
      date_to?: string;
      content_type?: string;
      include_service?: boolean;
      around_seq?: number;
      around_source_id?: string;
      limit?: number;
      offset?: number;
    }
  ) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== "" && v !== null) {
        qs.set(k, String(v));
      }
    });
    return request<ExplorerResponse>(`/chats/${chatId}/messages?${qs.toString()}`);
  },

  getConfig: () => request<AnalyzerConfig>("/config"),

  updateConfig: (cfg: AnalyzerConfig) =>
    request<AnalyzerConfig>("/config", {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(cfg),
    }),
};
