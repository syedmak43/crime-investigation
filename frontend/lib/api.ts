import axios from "axios";

const api = axios.create({ baseURL: "/api/v1", headers: { "Content-Type": "application/json" }, timeout: 30000 });
api.interceptors.response.use((r) => r, (e) => { console.error("[API Error]", e.response?.data?.detail || e.message); return Promise.reject(e); });

export const caseService = {
  list: (skip = 0, limit = 100) => api.get("/cases", { params: { skip, limit } }),
  get: (id: string) => api.get(`/cases/${id}`),
  summary: (id: string) => api.get(`/cases/${id}/summary`),
};

export const chatService = {
  send: (message: string) => api.post("/chat", { message }),
};

export const evidenceService = {
  list: (caseId: string) => api.get(`/cases/${caseId}/evidence`),
};

export const timelineService = {
  list: (caseId: string) => api.get(`/cases/${caseId}/timeline`),
};

export const witnessService = {
  list: (caseId: string) => api.get(`/cases/${caseId}/witnesses`),
};

export const investigationService = {
  contradictions: (caseId: string) => api.get(`/cases/${caseId}/contradictions`),
  agentLogs: (caseId: string) => api.get(`/cases/${caseId}/agent-logs`),
  latestReport: (caseId: string) => api.get(`/cases/${caseId}/reports/latest`),
};

export const statsService = {
  get: () => api.get("/stats"),
};

export const settingsService = {
  get: () => api.get("/settings"),
};
