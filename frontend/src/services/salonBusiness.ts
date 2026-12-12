import { apiRequest } from './api'

export interface SalonMerchant {
  id: number
  name: string
  kind: 'independent' | 'store'
  area: string
  specialties: string
  price_note: string
  portfolio_url: string
  poi_id: string | null
}

export interface SalonApplication extends SalonMerchant {
  status: 'pending' | 'approved' | 'rejected' | 'disabled'
  review_note: string
}

export interface SalonConsultation {
  id: number
  merchant: SalonMerchant
  status: 'pending' | 'quoted' | 'confirmed' | 'closed' | 'waiting' | 'servicing' | 'completed' | 'customer_cancelled' | 'merchant_cancelled' | 'no_show'
  as_merchant: boolean
  merchant_active: boolean
  reference_title: string
  reference_image: string | null
  preferred_date: string | null
  budget: number | null
  removal: boolean
  notes: string
  close_reason: string
  created_at: string
  quote: {
    id: number
    price_min: number
    price_max: number
    start_at: string
    duration: number
    note: string
    expired: boolean
  } | null
}

const base = '/salon-business'
export const salonApi = {
  merchants: () => apiRequest<SalonMerchant[]>(`${base}/merchants`),
  application: () => apiRequest<SalonApplication | null>(`${base}/application`),
  apply: (data: Omit<SalonMerchant, 'id'>) =>
    apiRequest<SalonApplication>(`${base}/application`, { method: 'PUT', data }),
  consultations: (side: 'merchant' | 'customer',offset=0) =>
    apiRequest<SalonConsultation[]>(`${base}/consultations?side=${side}&offset=${offset}`),
  create: (data: Record<string, unknown>) =>
    apiRequest<SalonConsultation>(`${base}/consultations`, { method: 'POST', data }),
  action: (id: number, action: 'quote' | 'confirm' | 'close' | 'transition', data: Record<string, unknown>) =>
    apiRequest<SalonConsultation>(`${base}/consultations/${id}/${action}`, { method: 'POST', data }),
}
