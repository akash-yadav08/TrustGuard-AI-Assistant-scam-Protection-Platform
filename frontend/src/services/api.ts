import axios, { AxiosError, InternalAxiosRequestConfig } from "axios";
import type {
  Analysis, DashboardStats, Page, AnalysisSummary, Report, ReportStatus, ReportTarget, User,
} from "../types";

const baseURL = import.meta.env.VITE_API_URL ?? "";
const api = axios.create({ baseURL, timeout: 60_000 });

/* Token handling: the short-lived access token lives only in memory; the refresh token is kept in
 * sessionStorage (cleared when the tab closes). For stricter XSS protection, move the refresh token
 * to an HttpOnly, SameSite cookie set by the backend. */
const RT_KEY = "tg_refresh";
let accessToken: string | null = null;

const store = {
  get: () => { try { return sessionStorage.getItem(RT_KEY); } catch { return null; } },
  set: (v: string) => { try { sessionStorage.setItem(RT_KEY, v); } catch { /* storage blocked */ } },
  clear: () => { try { sessionStorage.removeItem(RT_KEY); } catch { /* storage blocked */ } },
};

export const tokens = {
  hasRefresh: () => !!store.get(),
  clear: () => { accessToken = null; store.clear(); },
};

interface TokenPair { access_token: string; refresh_token: string }
let refreshing: Promise<void> | null = null;

export function refreshTokens(): Promise<void> {
  const rt = store.get();
  if (!rt) return Promise.reject(new Error("No refresh token"));
  // single-flight: concurrent 401s share one refresh call (tokens rotate, so a second call would fail)
  refreshing ??= axios
    .post<TokenPair>(`${baseURL}/api/auth/refresh`, { refresh_token: rt })
    .then((r) => { accessToken = r.data.access_token; store.set(r.data.refresh_token); })
    .finally(() => { refreshing = null; });
  return refreshing;
}

api.interceptors.request.use((cfg) => {
  if (accessToken) cfg.headers.Authorization = `Bearer ${accessToken}`;
  return cfg;
});

api.interceptors.response.use(
  (r) => r,
  async (error: AxiosError) => {
    const original = error.config as (InternalAxiosRequestConfig & { _retried?: boolean }) | undefined;
    const isAuthCall = original?.url?.startsWith("/api/auth/");
    if (error.response?.status === 401 && original && !original._retried && !isAuthCall) {
      original._retried = true;
      try {
        await refreshTokens();
        return api(original);
      } catch {
        tokens.clear();
        window.dispatchEvent(new Event("tg:logout"));
      }
    }
    return Promise.reject(error);
  },
);

export const authApi = {
  async register(email: string, password: string, full_name: string) {
    await api.post("/api/auth/register", { email, password, full_name });
  },
  async login(email: string, password: string) {
    const { data } = await api.post<TokenPair>("/api/auth/login", { email, password });
    accessToken = data.access_token;
    store.set(data.refresh_token);
  },
  async logout() {
    const rt = store.get();
    if (rt) await api.post("/api/auth/logout", { refresh_token: rt }).catch(() => undefined);
    tokens.clear();
  },
  me: () => api.get<User>("/api/auth/me").then((r) => r.data),
  forgot: (email: string) => api.post("/api/auth/forgot-password", { email }).then(() => undefined),
  reset: (token: string, new_password: string) =>
    api.post("/api/auth/reset-password", { token, new_password }).then(() => undefined),
};

export const analyzeApi = {
  message: (text: string) => api.post<Analysis>("/api/analyze/message", { text }).then((r) => r.data),
  url: (url: string) => api.post<Analysis>("/api/analyze/url", { url }).then((r) => r.data),
  screenshot: (file: File) => {
    const form = new FormData();
    form.append("file", file);
    return api.post<Analysis>("/api/analyze/screenshot", form).then((r) => r.data);
  },
  get: (id: number) => api.get<Analysis>(`/api/analyze/${id}`).then((r) => r.data),
  messageHistory: (page: number) =>
    api.get<Page<AnalysisSummary>>("/api/analyze/history", { params: { page, page_size: 10 } }).then((r) => r.data),
  urlHistory: (page: number) =>
    api.get<Page<AnalysisSummary>>("/api/analyze/url/history", { params: { page, page_size: 10 } }).then((r) => r.data),
};

export const dashboardApi = {
  stats: () => api.get<DashboardStats>("/api/dashboard/stats").then((r) => r.data),
};

export const reportsApi = {
  create: (target_type: ReportTarget, target_value: string, description: string) =>
    api.post<Report>("/api/reports", { target_type, target_value, description }).then((r) => r.data),
  list: (page: number, target_type?: ReportTarget | "", status?: ReportStatus | "") =>
    api.get<Page<Report>>("/api/reports", {
      params: { page, page_size: 10, target_type: target_type || undefined, status: status || undefined },
    }).then((r) => r.data),
  setStatus: (id: number, status: ReportStatus) =>
    api.patch<Report>(`/api/reports/${id}/status`, { status }).then((r) => r.data),
};

export default api;
