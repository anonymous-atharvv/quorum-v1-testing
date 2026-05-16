import axios, { AxiosRequestConfig } from "axios";

export const api = axios.create({
  baseURL: process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1",
  headers: { "Content-Type": "application/json" },
  timeout: 30000,
});

export function getWebSocketBaseUrl(): string {
  if (process.env.NEXT_PUBLIC_WS_URL) {
    return process.env.NEXT_PUBLIC_WS_URL.replace(/\/$/, "");
  }
  const apiUrl = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";
  return apiUrl
    .replace(/^http:\/\//, "ws://")
    .replace(/^https:\/\//, "wss://")
    .replace(/\/api\/v1\/?$/, "");
}

function getAuthToken(): string | null {
  if (typeof window === "undefined") return null;

  const fromDev = localStorage.getItem("auth_token");
  if (fromDev) return fromDev;

  return null;
}

api.interceptors.request.use(async (config) => {
  const token = getAuthToken();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401 && typeof window !== "undefined") {
      localStorage.removeItem("auth_token");
      window.location.href = "/login";
    }
    return Promise.reject(error);
  },
);

async function get<T>(url: string, config?: AxiosRequestConfig): Promise<T> {
  const response = await api.get<T>(url, config);
  return response.data;
}

async function post<T>(
  url: string,
  body?: unknown,
  config?: AxiosRequestConfig,
): Promise<T> {
  const response = await api.post<T>(url, body, config);
  return response.data;
}

async function patch<T>(
  url: string,
  body?: unknown,
  config?: AxiosRequestConfig,
): Promise<T> {
  const response = await api.patch<T>(url, body, config);
  return response.data;
}

export interface PaginatedResponse<T> {
  data: T[];
  pagination: {
    cursor: string | null;
    has_more: boolean;
    total: number;
  };
}

export interface Meeting {
  id: string;
  title: string;
  description?: string | null;
  scheduled_at: string;
  duration_minutes: number;
  platform: string;
  status: string;
  domain?: string | null;
  tags: string[];
  agenda_items: Array<{
    title: string;
    description?: string;
    duration_mins?: number;
    type?: string;
  }>;
  survey_participant_count: number;
  survey_response_count: number;
  survey_response_rate: number;
  generated_questions?: SurveyQuestion[];
  tension_map?: {
    consensus_areas?: Array<{
      topic: string;
      agreement_score: number;
      summary: string;
    }>;
    tension_areas?: Array<{
      topic: string;
      tension_score: number;
      summary: string;
      perspective_a: string;
      perspective_b: string;
      recommended_question: string;
    }>;
    watch_list?: string[];
    missing_from_conversation?: string[];
  } | null;
  facilitator_brief?: string | null;
  tension_map_generated_at?: string | null;
  live_session?: {
    started_at?: string | null;
    ended_at?: string | null;
    speaking_distribution?: Record<string, number>;
    hippo_events?: unknown[];
    groupthink_events?: unknown[];
  } | null;
  created_at: string;
  updated_at: string;
  platform_join_url?: string;
}

export interface Org {
  id: string;
  name: string;
  domain?: string | null;
  plan: string;
  seat_count: number;
  seats_used: number;
  settings: Record<string, unknown>;
  created_at: string;
}

export interface OrgUser {
  id: string;
  email: string;
  name?: string | null;
  role: string;
  status: string;
  last_active: string;
}

export interface LoginResponse {
  access_token: string;
  token_type: string;
  user: {
    id: string;
    email: string;
    name?: string | null;
    role: string;
  };
}

export interface DecisionResponse {
  id: string;
  meeting_id?: string | null;
  title: string;
  description: string;
  domain: string;
  decision_type: string;
  team_confidence?: number | null;
  options_considered: Array<Record<string, unknown>>;
  key_assumptions: Array<Record<string, unknown>>;
  dissenting_views: Array<Record<string, unknown>>;
  post_mortem_status: string;
  post_mortem_notes?: string | null;
  check_in_30d_at?: string | null;
  check_in_90d_at?: string | null;
  check_in_180d_at?: string | null;
  outcomes: Array<{
    id: string;
    recorded_at: string;
    check_in_period: string;
    outcome_verdict: string;
    outcome_description: string;
    prediction_accuracy_score?: number | null;
  }>;
  created_at: string;
}

export interface SessionSummary {
  session_id: string;
  duration_minutes: number;
  speaking_distribution: Array<{ speaker: string; pct: number }>;
  alerts_delivered: unknown[];
  decisions_marked: number;
}

export interface IntelligenceProfile {
  overall_accuracy_score?: number | null;
  confidence_calibration_score?: number | null;
  total_decisions_tracked: number;
  decisions_with_outcomes: number;
  domain_accuracy: Record<string, number>;
  identified_patterns: Array<Record<string, unknown>>;
  meeting_health: {
    avg_survey_response_rate: number;
    avg_speaking_time_gini: number;
    hippo_frequency_score: number;
    groupthink_frequency_score: number;
  };
  last_updated?: string | null;
}

export interface SurveyQuestion {
  id: string;
  text: string;
  type: "scale_1_10" | "multiple_choice" | "open_text" | "ranked_choice";
  options?: string[];
  include_confidence_rating?: boolean;
}

export interface PostMortemSubmitPayload {
  notes?: string;
  status: "completed" | "skipped";
}

export interface SurveySubmitPayload {
  token: string;
  responses: Array<{
    question_id: string;
    answer: string | number | string[];
    confidence?: number;
  }>;
}

export interface Notification {
  id: string;
  title: string;
  message: string;
  type: string;
  resource_id?: string;
  is_read: boolean;
  created_at: string;
}

export const queries = {
  getOrg: () => get<Org>("/org"),
  getOrgUsers: () => get<{ data: OrgUser[] }>("/org/users"),

  getNotifications: (params?: { unread_only?: boolean }) => 
    get<{ data: Notification[], unread_count: number }>("/notifications", { params }),

  getMeetings: (params?: {
    status?: "upcoming" | "past" | "all";
    limit?: number;
  }) => get<PaginatedResponse<Meeting>>("/meetings", { params }),

  getMeeting: (id: string) => get<Meeting>(`/meetings/${id}`),
  getPreMeetingAlerts: (meetingId: string) =>
    get<Array<{ type: string; title: string; message: string; intervention: string }>>(
      `/intelligence/meetings/${meetingId}/alerts`,
    ),
  generateTensionMap: (meetingId: string) =>
    post<Meeting>(`/meetings/${meetingId}/survey/tension-map`),
  getIntelligenceProfile: () => get<IntelligenceProfile>("/intelligence/profile"),

  getDecisions: (params?: { limit?: number }) =>
    get<PaginatedResponse<DecisionResponse>>("/decisions", { params }),

  getDecision: (id: string) => get<DecisionResponse>(`/decisions/${id}`),
  findSimilarDecisions: (id: string) => get<any>(`/decisions/similar/${id}`),
  exportDecisionAudit: (id: string) =>
    get<Array<Record<string, unknown>>>(`/decisions/${id}/audit-log`),
};

export const mutations = {
  login: (data: { email: string; password: string }) =>
    post<LoginResponse>("/auth/login", data),
  createMeeting: (data: unknown) => post<Meeting>("/meetings", data),
  updateMeeting: (id: string, data: unknown) =>
    patch<Meeting>(`/meetings/${id}`, data),

  generateSurvey: (meetingId: string) =>
    post<{ job_id: string; status: string; estimated_seconds: number }>(
      `/meetings/${meetingId}/survey/generate`,
    ),
  analyzeSurveys: (meetingId: string) =>
    post<Meeting>(`/meetings/${meetingId}/survey/tension-map`),
  submitSurvey: (meetingId: string, data: SurveySubmitPayload) =>
    post<{ submitted: boolean; can_update_until?: string | null }>(
      `/meetings/${meetingId}/survey/respond`,
      data,
    ),
  startMeeting: (meetingId: string) =>
    post<{ session_id: string; started_at: string; websocket_url: string }>(
      `/meetings/${meetingId}/session/start`,
    ),
  endMeeting: (meetingId: string) =>
    post<SessionSummary>(`/meetings/${meetingId}/session/end`),
  refreshIntelligence: () => post<IntelligenceProfile>("/intelligence/refresh"),

  markNotificationRead: (id: string) => post<{ status: string }>(`/notifications/${id}/read`),

  createDecision: (data: unknown) => post<DecisionResponse>("/decisions", data),
  submitPostMortem: (decisionId: string, data: PostMortemSubmitPayload) =>
    post<{ updated: boolean; ai_generated: boolean }>(
      `/decisions/${decisionId}/post-mortem`,
      data,
    ),
  recordOutcome: (decisionId: string, data: unknown) =>
    post<{ id: string; recorded_at: string; verdict: string }>(
      `/decisions/${decisionId}/outcomes`,
      data,
    ),
};
