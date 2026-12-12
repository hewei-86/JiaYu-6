import type { Hand, PublishDraft } from '../types'
import { feedback } from '../utils/storageDomains'
import { API_BASE, apiRequest } from '../infrastructure/request'
import type { RemoteLook, RemoteTryonJob } from './contracts'
import { type RemotePostDraft, mapRemoteDraft } from './draftApi'

export async function createRemoteTryonJob(payload: {
  look_snapshot: Record<string, unknown>
  fidelity_settings: Record<string, unknown>
}): Promise<RemoteTryonJob> {
  return apiRequest<RemoteTryonJob>('/tryon/jobs', { method: 'POST', data: payload })
}


export type AiTryonFeedbackReason = 'hand_changed' | 'design_mismatch' | 'other'

export interface AiTryonJob {
  id: number
  status: 'submitted' | 'processing' | 'succeeded' | 'failed'
  provider: string
  title?: string
  saved_look_id?: number | null
  error_message?: string | null
  result_url?: string | null
  created_at: string
  finished_at?: string | null
  remaining_quota?: number
  feedback_reason?: AiTryonFeedbackReason | null
}

export function createAiTryonJob(payload: {
  request_key?: string
  hand_image: string
  prompt?: string
  look_snapshot?: Record<string, unknown>
  shape?: string
} & ({ reference_image: string; design_hand?: never } | { design_hand: Hand; reference_image?: never })): Promise<AiTryonJob> {
  return apiRequest<AiTryonJob>('/ai-tryon/jobs', { method: 'POST', data: payload })
}

export function getAiTryonJob(jobId: number): Promise<AiTryonJob> {
  return apiRequest<AiTryonJob>(`/ai-tryon/jobs/${jobId}`)
}

export function retryAiTryonJob(jobId: number): Promise<AiTryonJob> {
  return apiRequest<AiTryonJob>(`/ai-tryon/jobs/${jobId}/retry`, { method: 'POST' })
}

export function submitAiTryonFeedback(jobId: number, reason: AiTryonFeedbackReason) {
  return apiRequest<{ reason: AiTryonFeedbackReason }>(`/ai-tryon/jobs/${jobId}/feedback`, {
    method: 'POST', data: { reason },
  })
}

export async function fetchAiTryonJobs(): Promise<AiTryonJob[]> {
  const raw = await apiRequest<{ jobs: AiTryonJob[] }>('/ai-tryon/jobs')
  return raw.jobs || []
}

export function saveAiTryonResult(jobId: number): Promise<{ ok: boolean; look_id: number; cover_url: string; look: RemoteLook }> {
  return apiRequest(`/ai-tryon/jobs/${jobId}/save`, { method: 'POST', data: {} })
}

export function publishAiTryonResult(
  jobId: number,
  payload: { title: string; caption: string; tags: string[]; request_key?: string },
): Promise<{ ok: boolean; post: unknown; look_id: number }> {
  return apiRequest(`/ai-tryon/jobs/${jobId}/publish`, { method: 'POST', data: payload })
}


export async function saveAiTryonDraft(
  jobId: number,
  payload: { title?: string; caption?: string; tags?: string[] } = {},
): Promise<{ draft: PublishDraft; created: boolean }> {
  const raw = await apiRequest<{ draft: RemotePostDraft; created: boolean }>(
    `/ai-tryon/jobs/${jobId}/draft`,
    { method: 'POST', data: payload },
  )
  return { draft: mapRemoteDraft(raw.draft), created: Boolean(raw.created) }
}

export function tryonDownloadUrl(jobId: number): string {
  return `${API_BASE}/ai-tryon/jobs/${jobId}/download`
}
