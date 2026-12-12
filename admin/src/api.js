const API_BASE = import.meta.env.VITE_API_BASE || 'http://127.0.0.1:8000/api/v1'
const TOKEN_KEY = 'nailtale_admin_token'

export function reviewImage(value) {
  if (typeof value !== 'string' || !value.trim()) return ''
  try {
    const api = new URL(API_BASE, window.location.origin)
    const url = new URL(value, api.origin)
    return ['http:', 'https:'].includes(url.protocol) ? url.href : ''
  } catch {
    return ''
  }
}

export function getToken() {
  return localStorage.getItem(TOKEN_KEY) || ''
}

export function setToken(token) {
  if (token) localStorage.setItem(TOKEN_KEY, token)
  else localStorage.removeItem(TOKEN_KEY)
}

export async function request(path, options = {}) {
  const headers = { 'Content-Type': 'application/json', ...(options.headers || {}) }
  const token = getToken()
  if (token) headers.Authorization = `Bearer ${token}`
  const response = await fetch(`${API_BASE}${path}`, {
    method: options.method || 'GET',
    headers,
    body: options.body === undefined ? undefined : JSON.stringify(options.body),
  })
  const text = await response.text()
  let data = null
  try {
    data = text ? JSON.parse(text) : null
  } catch {
    data = { detail: text }
  }
  if (!response.ok) {
    const error = new Error(data?.detail || `请求失败（${response.status}）`)
    error.status = response.status
    const trace = response.headers.get('X-Request-ID')
    if (trace && response.status >= 500) error.message += ' · 追踪编号 '+trace
    throw error
  }
  return data
}

export async function login(username, password) {
  return request('/admin/auth/login', {
    method: 'POST',
    body: { username, password },
  })
}
