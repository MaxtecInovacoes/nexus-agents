import axios from 'axios';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

const api = axios.create({
  baseURL: `${API_URL}/api`,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Agents API
export const agentsApi = {
  list: () => api.get('/agents/').then(res => res.data),
  get: (id: string) => api.get(`/agents/${id}`).then(res => res.data),
  create: (data: any) => api.post('/agents/', data).then(res => res.data),
  update: (id: string, data: any) => api.put(`/agents/${id}`, data).then(res => res.data),
  delete: (id: string) => api.delete(`/agents/${id}`),
  getMetrics: (id: string) => api.get(`/agents/${id}/metrics`).then(res => res.data),
  getPresets: () => api.get('/agents/presets/system-prompts').then(res => res.data),
  getPresetPrompt: (presetId: string) => api.get(`/agents/presets/system-prompts/${presetId}`).then(res => res.data),
};

// Chat API
export const chatApi = {
  send: (agentId: string, data: { message: string; user_id?: string; session_id?: string }) =>
    api.post(`/chat/${agentId}/chat`, data).then(res => res.data),
  getConversations: (agentId: string) =>
    api.get(`/chat/${agentId}/conversations`).then(res => res.data),
  getMessages: (conversationId: string) =>
    api.get(`/chat/conversations/${conversationId}/messages`).then(res => res.data),
};

// Knowledge API
export const knowledgeApi = {
  list: () => api.get('/knowledge/').then(res => res.data),
  get: (id: string) => api.get(`/knowledge/${id}`).then(res => res.data),
  create: (data: { name: string; description?: string }) =>
    api.post('/knowledge/', data).then(res => res.data),
  delete: (id: string) => api.delete(`/knowledge/${id}`),
  upload: (kbId: string, file: File) => {
    const formData = new FormData();
    formData.append('file', file);
    return api.post(`/knowledge/${kbId}/upload`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    }).then(res => res.data);
  },
  search: (kbId: string, query: string, topK = 5) =>
    api.get(`/knowledge/${kbId}/search`, { params: { query, top_k: topK } }).then(res => res.data),
  getDocuments: (kbId: string) =>
    api.get(`/knowledge/${kbId}/documents`).then(res => res.data),
  deleteDocument: (kbId: string, docId: string) =>
    api.delete(`/knowledge/${kbId}/documents/${docId}`),
  findDuplicates: (kbId: string, threshold = 0.8) =>
    api.post(`/knowledge/${kbId}/deduplicate/find`, null, { params: { similarity_threshold: threshold } }).then(res => res.data),
  removeDuplicates: (kbId: string, keepNewest = true) =>
    api.post(`/knowledge/${kbId}/deduplicate/remove`, null, { params: { keep_newest: keepNewest } }).then(res => res.data),
};

// Integrations API
export const integrationsApi = {
  list: () => api.get('/integrations/').then(res => res.data),
  get: (id: string) => api.get(`/integrations/${id}`).then(res => res.data),
  create: (data: { type: string; config: any }) =>
    api.post('/integrations/', data).then(res => res.data),
  delete: (id: string) => api.delete(`/integrations/${id}`),
  test: (id: string) => api.post(`/integrations/${id}/test`).then(res => res.data),
};

// Dashboard API
export const dashboardApi = {
  getMetrics: () => api.get('/agents/stats/dashboard').then(res => res.data),
};

// Memory API
export const memoryApi = {
  list: (params?: { agent_id?: string; user_id?: string; scope?: string }) =>
    api.get('/memory/', { params }).then(res => res.data),
  search: (q: string, params?: { agent_id?: string; user_id?: string }) =>
    api.get('/memory/search', { params: { q, ...params } }).then(res => res.data),
  create: (data: any) => api.post('/memory/', data).then(res => res.data),
  delete: (id: string) => api.delete(`/memory/${id}`),
};

export default api;
