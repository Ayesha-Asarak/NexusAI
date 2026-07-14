import axios from 'axios';

const API_BASE = import.meta.env.VITE_API_URL || '';

const api = axios.create({
  baseURL: `${API_BASE}/api/v1`,
  headers: { 'Content-Type': 'application/json' },
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('access_token');
      localStorage.removeItem('refresh_token');
      if (!window.location.pathname.includes('/login')) {
        window.location.href = '/login';
      }
    }
    return Promise.reject(error);
  }
);

export const authApi = {
  register: (data: { email: string; password: string; full_name: string }) =>
    api.post('/auth/register', data),
  login: (data: { email: string; password: string }) =>
    api.post('/auth/login', data),
  me: () => api.get('/auth/me'),
};

export const workflowApi = {
  list: (page = 1) => api.get('/workflows', { params: { page } }),
  get: (id: string) => api.get(`/workflows/${id}`),
  create: (data: unknown) => api.post('/workflows', data),
  update: (id: string, data: unknown) => api.put(`/workflows/${id}`, data),
  execute: (data: { workflow_id: string; input_data?: Record<string, unknown> }) =>
    api.post('/workflows/executions', data),
  executions: (page = 1) => api.get('/workflows/executions/list', { params: { page } }),
};

export const knowledgeApi = {
  listBases: (page = 1) => api.get('/knowledge/bases', { params: { page } }),
  createBase: (data: unknown) => api.post('/knowledge/bases', data),
  uploadDocument: (kbId: string, file: File) => {
    const form = new FormData();
    form.append('file', file);
    return api.post(`/knowledge/bases/${kbId}/documents`, form, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },
  listDocuments: (kbId: string) => api.get(`/knowledge/bases/${kbId}/documents`),
  query: (data: { query: string; knowledge_base_id: string; top_k?: number }) =>
    api.post('/knowledge/query', data),
};

export const agentApi = {
  execute: (data: { task: string; context?: Record<string, unknown> }) =>
    api.post('/agents/execute', data),
  listConfigs: () => api.get('/agents/configs'),
  marketplace: () => api.get('/agents/marketplace'),
  createConfig: (data: unknown) => api.post('/agents/configs', data),
};

export const analyticsApi = {
  overview: () => api.get('/analytics/overview'),
  daily: (days = 30) => api.get('/analytics/daily', { params: { days } }),
};

export const adminApi = {
  users: (page = 1) => api.get('/admin/users', { params: { page } }),
  auditLogs: (page = 1) => api.get('/admin/audit-logs', { params: { page } }),
};

export default api;
