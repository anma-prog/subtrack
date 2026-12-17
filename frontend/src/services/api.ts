import axios from 'axios'

const API_BASE = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'

export const api = axios.create({
  baseURL: API_BASE,
})

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('subtrack_token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

export const authAPI = {
  register: (email: string, password: string) =>
    api.post('/api/auth/register', { email, password }),
  login: (email: string, password: string) =>
    api.post(
      '/api/auth/login',
      new URLSearchParams({ username: email, password }),
      { headers: { 'Content-Type': 'application/x-www-form-urlencoded' } }
    ),
  me: () => api.get('/api/auth/me'),
}

export const subAPI = {
  list: (status?: string) => api.get('/api/subscriptions', { params: { status } }),
  create: (data: any) => api.post('/api/subscriptions', data),
  get: (id: number) => api.get(`/api/subscriptions/${id}`),
  update: (id: number, data: any) => api.patch(`/api/subscriptions/${id}`, data),
  remove: (id: number) => api.delete(`/api/subscriptions/${id}`),
  restore: (id: number) => api.patch(`/api/subscriptions/${id}/restore`),
  renew: (id: number) => api.post(`/api/subscriptions/${id}/renew`),
  removePermanent: (id: number) => api.delete(`/api/subscriptions/${id}/permanent`),
}

export function errorText(err: unknown): string {
  const detail = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) {
    return detail
      .map((item) => (typeof item === 'object' && item && 'msg' in item ? String(item.msg) : String(item)))
      .join(', ')
  }
  if (err instanceof Error) return err.message
  return 'Не удалось выполнить запрос'
}

export const analyticsAPI = {
  summary: () => api.get('/api/analytics'),
  history: () => api.get('/api/analytics/history'),
}

export const aiAPI = {
  history: () => api.get('/api/alice/history'),
  message: (message: string, history: Array<{ role: string; text: string }> = []) =>
    api.post('/api/alice/message', { message, history }),
}
