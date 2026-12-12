import { apiRequest } from '../infrastructure/request'
import type { RemoteAuthor } from './contracts'

export function sendPhoneCode(phone: string): Promise<{ expires_in: number; retry_after: number }> {
  return apiRequest('/auth/sms/send', {
    method: 'POST',
    data: { phone },
    auth: false,
  })
}

export interface PhoneLoginReply {
  access_token: string
  registered: boolean
  user: RemoteAuthor
}

export function verifyPhoneCode(phone: string, code: string): Promise<PhoneLoginReply> {
  return apiRequest('/auth/sms/verify', {
    method: 'POST',
    data: { phone, code },
    auth: false,
  })
}

export function verifyPhonePassword(phone: string, password: string): Promise<PhoneLoginReply> {
  return apiRequest('/auth/password/login', { method: 'POST', data: { phone, password }, auth: false })
}

export function resetPhonePassword(phone: string, code: string, password: string): Promise<PhoneLoginReply> {
  return apiRequest('/auth/password/reset', { method: 'POST', data: { phone, code, password }, auth: false })
}

export function registerPhoneAccount(
  nickname: string, phone: string, code: string, password: string,
): Promise<PhoneLoginReply> {
  return apiRequest('/auth/register', {
    method: 'POST',
    data: { nickname, phone, code, password },
    auth: false,
  })
}
