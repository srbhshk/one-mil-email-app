/**
 * Typed API client — all backend calls go through here.
 * Never use raw fetch() in components.
 */
import type {
  AssistantResponse,
  ComposeEmailRequest,
  Email,
  EmailFilters,
  EmailListResponse,
  UIContext,
  User,
} from "./types";

const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
      ...options.headers,
    },
  });

  if (!res.ok) {
    let message = `HTTP ${res.status}`;
    try {
      const body = await res.json();
      message = body.error ?? body.detail ?? message;
    } catch {
      // ignore parse error
    }
    throw new ApiError(res.status, message);
  }

  const envelope = await res.json();
  return envelope.data as T;
}

// ── Auth ──────────────────────────────────────────────────────────────────────

export const authApi = {
  getLoginUrl: () =>
    request<{ auth_url: string; state: string }>("/api/v1/auth/login"),

  getMe: () => request<User>("/api/v1/auth/me"),

  logout: () => request<null>("/api/v1/auth/logout", { method: "POST" }),

  refresh: () =>
    request<{ access_token: string }>("/api/v1/auth/refresh", {
      method: "POST",
    }),
};

// ── Emails ────────────────────────────────────────────────────────────────────

export const emailsApi = {
  list: (filters: EmailFilters) => {
    const params = new URLSearchParams();
    params.set("folder", filters.folder);
    if (filters.sender) params.set("sender", filters.sender);
    if (filters.keyword) params.set("keyword", filters.keyword);
    if (filters.is_read !== undefined)
      params.set("is_read", String(filters.is_read));
    if (filters.date_from) params.set("date_from", filters.date_from);
    if (filters.date_to) params.set("date_to", filters.date_to);
    if (filters.page) params.set("page", String(filters.page));
    if (filters.page_size) params.set("page_size", String(filters.page_size));
    return request<EmailListResponse>(`/api/v1/emails?${params.toString()}`);
  },

  get: (id: string) => request<Email>(`/api/v1/emails/${id}`),

  send: (data: ComposeEmailRequest) =>
    request<Email>("/api/v1/emails/send", {
      method: "POST",
      body: JSON.stringify(data),
    }),

  search: (q: string, limit = 20) =>
    request<{ emails: EmailListResponse["emails"]; total: number }>(
      `/api/v1/emails/search?q=${encodeURIComponent(q)}&limit=${limit}`,
    ),

  sync: (full = false) =>
    request<{ synced: number }>(`/api/v1/emails/sync?full=${full}`, {
      method: "POST",
    }),

  setupWatch: () =>
    request<{ message: string }>("/api/v1/emails/watch", { method: "POST" }),
};

// ── Assistant ─────────────────────────────────────────────────────────────────

export const assistantApi = {
  chat: (message: string, context: UIContext) =>
    request<AssistantResponse>("/api/v1/assistant/chat", {
      method: "POST",
      body: JSON.stringify({ message, context }),
    }),
};

export { ApiError };
