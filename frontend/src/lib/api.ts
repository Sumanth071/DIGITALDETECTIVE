import type {
  AuthResponse,
  DashboardStats,
  InvestigationDetail,
  InvestigationSummary,
  UnifiedReport,
  User,
} from "@/types";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "";

export function getStoredToken(): string | null {
  return localStorage.getItem("dd_access_token");
}

export function setStoredToken(token: string | null): void {
  if (token) {
    localStorage.setItem("dd_access_token", token);
  } else {
    localStorage.removeItem("dd_access_token");
  }
}

async function apiRequest<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getStoredToken();
  const headers = new Headers(options.headers || {});
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  if (!(options.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (res.status === 204) {
    return undefined as T;
  }

  const text = await res.text();
  let data: any = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    data = null;
  }

  if (!res.ok) {
    const detail =
      typeof data?.detail === "string"
        ? data.detail
        : Array.isArray(data?.detail)
          ? data.detail.map((d: any) => d.msg).join("; ")
          : `Request failed with status ${res.status}`;
    throw new Error(detail);
  }

  return data as T;
}

export const api = {
  register(payload: { email: string; full_name: string; password: string; organization?: string }) {
    return apiRequest<AuthResponse>("/api/auth/register", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  login(payload: { email: string; password: string }) {
    return apiRequest<AuthResponse>("/api/auth/login", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  getMe() {
    return apiRequest<User>("/api/auth/me");
  },

  updateMe(payload: { full_name?: string; organization?: string; preferred_demo_mode?: boolean }) {
    return apiRequest<User>("/api/auth/me", {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  },

  getDashboardStats() {
    return apiRequest<DashboardStats>("/api/dashboard/stats");
  },

  analyzeImage(formData: FormData) {
    return apiRequest<{ investigation_id: string; status: string; current_stage: string; message: string }>(
      "/api/analyze/image",
      { method: "POST", body: formData }
    );
  },

  getImageAnalysis(id: string) {
    return apiRequest<InvestigationDetail>(`/api/analyze/image/${id}`);
  },

  analyzeVideo(formData: FormData) {
    return apiRequest<{ investigation_id: string; status: string; current_stage: string; message: string }>(
      "/api/analyze/video",
      { method: "POST", body: formData }
    );
  },

  getVideoAnalysis(id: string) {
    return apiRequest<InvestigationDetail>(`/api/analyze/video/${id}`);
  },

  analyzeAudio(formData: FormData) {
    return apiRequest<{ investigation_id: string; status: string; current_stage: string; message: string }>(
      "/api/analyze/audio",
      { method: "POST", body: formData }
    );
  },

  getAudioAnalysis(id: string) {
    return apiRequest<InvestigationDetail>(`/api/analyze/audio/${id}`);
  },

  analyzeText(payload: {
    title?: string;
    text?: string;
    article_url?: string;
    context?: string;
    use_demo_fallback?: boolean;
  }) {
    return apiRequest<{ investigation_id: string; status: string; current_stage: string; message: string }>(
      "/api/analyze/text",
      {
        method: "POST",
        body: JSON.stringify(payload),
      }
    );
  },

  getTextAnalysis(id: string) {
    return apiRequest<InvestigationDetail>(`/api/analyze/text/${id}`);
  },

  listInvestigations(params?: { search?: string; content_type?: string; verdict?: string }) {
    const query = new URLSearchParams();
    if (params?.search) query.set("search", params.search);
    if (params?.content_type) query.set("content_type", params.content_type);
    if (params?.verdict) query.set("verdict", params.verdict);
    const qs = query.toString();
    return apiRequest<InvestigationSummary[]>(`/api/investigations${qs ? `?${qs}` : ""}`);
  },

  getInvestigation(id: string) {
    return apiRequest<InvestigationDetail>(`/api/investigations/${id}`);
  },

  deleteInvestigation(id: string) {
    return apiRequest<void>(`/api/investigations/${id}`, { method: "DELETE" });
  },

  getReport(id: string) {
    return apiRequest<UnifiedReport>(`/api/reports/${id}`);
  },

  async fetchProtectedMediaUrl(mediaId: string): Promise<string> {
    const token = getStoredToken();
    const res = await fetch(`${API_BASE}/api/media/${mediaId}`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    if (!res.ok) throw new Error("Unable to load protected media preview.");
    const blob = await res.blob();
    return URL.createObjectURL(blob);
  },

  async downloadReportPdf(reportOrInvId: string): Promise<void> {
    const token = getStoredToken();
    const res = await fetch(`${API_BASE}/api/reports/${reportOrInvId}/pdf`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    if (!res.ok) throw new Error("Failed to download PDF report.");
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `geotraceai-report-${reportOrInvId.slice(0, 8)}.pdf`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  },

  getHealth() {
    return apiRequest<{
      status: string;
      app: string;
      full_title?: string;
      demo_mode_enabled: boolean;
      max_upload_size_mb?: number;
      max_media_upload_size_mb?: number;
      data_retention_days?: number;
      integrations: Record<string, any>;
    }>("/api/health");
  },
};
