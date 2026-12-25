const BASE = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000/api';

function buildQuery(params = {}) {
  const query = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== '' && value !== false) {
      query.set(key, String(value));
    }
  });
  const encoded = query.toString();
  return encoded ? `?${encoded}` : '';
}

export async function request(path, options = {}) {
  const token = sessionStorage.getItem('lifeos-token');
  const response = await fetch(`${BASE}${path}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(options.headers || {}),
    },
  });
  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try {
      const body = await response.json();
      if (typeof body.detail === 'string') {
        message = body.detail;
      } else if (Array.isArray(body.detail) && body.detail[0]?.msg) {
        message = body.detail[0].msg;
      }
    } catch {
      // Keep status-based fallback message
    }
    throw new Error(message);
  }
  return response.status === 204 ? null : response.json();
}

export const api = {
  health: () => request('/health'),
  authStatus: () => request('/auth/status'),
  login: (data) => request('/auth/login', { method: 'POST', body: JSON.stringify(data) }),
  register: (data) => request('/auth/register', { method: 'POST', body: JSON.stringify(data) }),
  me: () => request('/auth/me'),
  logout: () => request('/auth/logout', { method: 'POST' }),
  changeEmail: (data) => request('/auth/email', { method: 'PATCH', body: JSON.stringify(data) }),
  changePassword: (data) => request('/auth/password', { method: 'PATCH', body: JSON.stringify(data) }),

  dashboard: () => request('/dashboard/summary'),
  missedTasks: () => request('/missed-tasks'),

  tasks: (params = '') => {
    if (typeof params === 'string') {
      return request(`/tasks${params ? `?search=${encodeURIComponent(params)}` : ''}`);
    }
    return request(`/tasks${buildQuery(params)}`);
  },
  createTask: (data) => request('/tasks', { method: 'POST', body: JSON.stringify(data) }),
  updateTask: (id, data) => request(`/tasks/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
  updateTaskStatus: (id, status, change_reason = '') =>
    request(`/tasks/${id}/status`, { method: 'PATCH', body: JSON.stringify({ status, change_reason }) }),
  deleteTask: (id) => request(`/tasks/${id}`, { method: 'DELETE' }),

  goals: (params = {}) => request(`/goals${buildQuery(params)}`),
  createGoal: (data) => request('/goals', { method: 'POST', body: JSON.stringify(data) }),
  updateGoal: (id, data) => request(`/goals/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
  deleteGoal: (id) => request(`/goals/${id}`, { method: 'DELETE' }),

  priorities: () => request('/prioritization'),

  plan: (data) => request('/planner/generate', { method: 'POST', body: JSON.stringify(data) }),
  savePlan: (data) => request('/planner/save', { method: 'POST', body: JSON.stringify(data) }),
  plans: (limit = 20) => request(`/planner${buildQuery({ limit })}`),

  analytics: () => request('/analytics/overview'),
  activity: (params = {}) => request(`/activity${buildQuery(params)}`),

  aiStatus: () => request('/ai/status'),
  chat: (data) => request('/ai/chat', { method: 'POST', body: JSON.stringify(data) }),
  conversations: () => request('/ai/conversations'),
  conversation: (sessionId) => request(`/ai/conversations/${sessionId}`),
};
