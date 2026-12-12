import { apiRequest } from '../infrastructure/request'
import type { MembershipOrder, MembershipSummary } from './contracts'

export function getMembership(): Promise<MembershipSummary> {
  return apiRequest('/membership/me')
}

export function createMembershipOrder(): Promise<MembershipOrder> {
  return apiRequest('/membership/orders', { method: 'POST' })
}

export function simulateMembershipPayment(orderId: string): Promise<MembershipOrder> {
  return apiRequest(`/membership/orders/${encodeURIComponent(orderId)}/simulate-payment`, { method: 'POST' })
}

export function startAlipaySandboxPayment(orderId: string): Promise<{ checkout_url: string }> {
  return apiRequest(`/membership/orders/${encodeURIComponent(orderId)}/alipay-checkout`, { method: 'POST' })
}

export function checkAlipaySandboxPayment(orderId: string): Promise<MembershipOrder> {
  return apiRequest(`/membership/orders/${encodeURIComponent(orderId)}/alipay-query`, { method: 'POST' })
}
