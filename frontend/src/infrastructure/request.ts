import { feedback } from '../utils/storageDomains'

export const API_BASE = (import.meta.env.VITE_API_BASE as string | undefined) || 'http://127.0.0.1:8000/api/v1'
export const TOKEN_KEY = 'nailed-atelier:phone-session'
let sessionToken: string | undefined
let sessionExpired: (() => void) | undefined

export function onSessionExpired(handler: () => void) {
  sessionExpired = handler
}

export interface RequestOptions {
  method?: 'GET' | 'POST' | 'PUT' | 'DELETE'
  data?: unknown
  auth?: boolean
}

export class ApiError extends Error {
  status: number
  constructor(message: string, status = 0) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

export function getAuthToken(): string {
  if (sessionToken !== undefined) return sessionToken
  try {
    sessionToken = (uni.getStorageSync(TOKEN_KEY) as string) || ''
    return sessionToken
  } catch {
    return ''
  }
}

export function setAuthToken(token: string) {
  sessionToken = token
  try {
    if (token) uni.setStorageSync(TOKEN_KEY, token)
    else uni.removeStorageSync(TOKEN_KEY)
  } catch {
    // Local token storage is best effort; API calls simply become unauthenticated.
  }
}

export function clearAuthToken() {
  setAuthToken('')
}

export const lastReport = new Map<string,number>()
export function reportIssue(kind:keyof typeof feedback) {
  const token=getAuthToken()
  if (!token || Date.now()-(lastReport.get(kind)??0)<60000) return
  lastReport.set(kind,Date.now())
  uni.request({url:API_BASE+'/client-issues/'+kind,method:'POST',timeout:3000,
    header:{Authorization:'Bearer '+token},fail:()=>console.info('Diagnostic unavailable',kind)})
}

export function apiRequest<T>(path: string, options: RequestOptions = {}): Promise<T> {
  return new Promise((resolve, reject) => {
    const header: Record<string, string> = { 'Content-Type': 'application/json' }
    const token = options.auth !== false ? getAuthToken() : undefined
    if (token) header.Authorization = `Bearer ${token}`
    uni.request({
      url: `${API_BASE}${path}`,
      method: options.method || 'GET',
      data: options.data as Record<string, unknown> | string | ArrayBuffer | undefined,
      header,
      timeout: path.startsWith('/assistant/') ? 26000 : path.startsWith('/ai-tryon/') ? 45000 : 20000,
      success: (response) => {
        if (token !== undefined && token !== getAuthToken()) {
          reject(new ApiError('登录状态已变更', 401))
          return
        }
        const status = Number(response.statusCode || 0)
        if (status >= 200 && status < 300) {
          resolve(response.data as T)
          return
        }
        const body = response.data as { detail?: string | Array<{ msg?: string }> } | undefined
        if (status === 401 && token) sessionExpired?.()
        const rawDetail = body?.detail
        const detail = typeof rawDetail === 'string' ? rawDetail :
          Array.isArray(rawDetail) ? rawDetail[0]?.msg?.replace(/^Value error, /, '') : undefined
        reject(new ApiError(detail || `请求失败（${status}）`, status))
      },
      fail: (error) => {
        if (path.startsWith('/membership/orders')) {
          reportIssue('payment')
          reject(new ApiError(feedback.payment,0))
          return
        }
        reject(new ApiError(error.errMsg || '网络连接失败，请检查后端服务', 0))
      },
    })
  })
}
