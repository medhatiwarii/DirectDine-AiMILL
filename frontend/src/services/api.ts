import axios from "axios";
import type {
  AuditLog,
  AuthUser,
  CreateUserPayload,
  DashboardSummary,
  LoginResponse,
  Permission,
  Role,
} from "../types/auth";

export const TOKEN_STORAGE_KEY = "directdine_access_token";

const apiBaseUrl = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api/v1";

export const api = axios.create({
  baseURL: apiBaseUrl,
  headers: {
    "Content-Type": "application/json",
  },
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem(TOKEN_STORAGE_KEY);
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401 && !error.config?.url?.includes("/auth/login")) {
      localStorage.removeItem(TOKEN_STORAGE_KEY);
      if (window.location.pathname !== "/login") {
        window.dispatchEvent(new Event("directdine:unauthorized"));
      }
    }
    return Promise.reject(error);
  }
);

export function getApiErrorMessage(error: unknown, fallback = "Something went wrong. Please try again."): string {
  if (axios.isAxiosError(error)) {
    const detail = error.response?.data?.detail;
    if (typeof detail === "string" && detail.trim()) {
      return detail;
    }
    if (!error.response) {
      return "Unable to reach the DirectDine server. Confirm the backend is running on port 8000.";
    }
  }
  return fallback;
}

export const authApi = {
  login: async (email: string, password: string): Promise<LoginResponse> => {
    const { data } = await api.post<LoginResponse>("/auth/login", { email, password });
    return data;
  },
  me: async (): Promise<AuthUser> => {
    const { data } = await api.get<AuthUser>("/auth/me");
    return data;
  },
  logout: async (): Promise<void> => {
    await api.post("/auth/logout");
  },
};

export const dashboardApi = {
  getSummary: async (): Promise<DashboardSummary> => {
    const { data } = await api.get<DashboardSummary>("/dashboard/summary");
    return data;
  },
};

export const staffApi = {
  list: async (): Promise<AuthUser[]> => {
    const { data } = await api.get<AuthUser[]>("/users");
    return data;
  },
  create: async (payload: CreateUserPayload): Promise<AuthUser> => {
    const { data } = await api.post<AuthUser>("/users", payload);
    return data;
  },
  updateStatus: async (userId: string, is_active: boolean): Promise<AuthUser> => {
    const { data } = await api.patch<AuthUser>(`/users/${userId}/status`, { is_active });
    return data;
  },
};

export const rbacApi = {
  listRoles: async (): Promise<Role[]> => {
    const { data } = await api.get<Role[]>("/roles");
    return data;
  },
  listPermissions: async (): Promise<Permission[]> => {
    const { data } = await api.get<Permission[]>("/permissions");
    return data;
  },
};

export const auditApi = {
  list: async (limit = 50): Promise<AuditLog[]> => {
    const { data } = await api.get<AuditLog[]>("/audit-logs", { params: { limit } });
    return data;
  },
};
