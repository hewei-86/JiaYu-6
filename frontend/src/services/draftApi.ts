import type { PublishDraft, DraftSource } from '../types'
import { apiRequest } from '../infrastructure/request'
import type { RemoteLook, RemotePost } from './contracts'

export interface RemotePostDraft {
  publish_key?: string | null
  id: number
  title: string
  caption: string
  tags: string[]
  images: string[]
  image_count: number
  cover_url?: string | null
  look_id?: number | null
  ai_job_id?: number | null
  source: DraftSource
  look?: RemoteLook | null
  created_at: string
  updated_at: string
}

export interface DraftPayload {
  client_key?: string
  title: string
  caption: string
  tags: string[]
  images: string[]
  look_id?: number
  ai_job_id?: number
  source: DraftSource
}

export function mapRemoteDraft(raw: RemotePostDraft): PublishDraft {
  return {
    id: `draft-${raw.id}`,
    remoteId: raw.id,
    publishKey: raw.publish_key ?? undefined,
    title: raw.title || '',
    caption: raw.caption || '',
    tags: raw.tags || [],
    images: raw.images || [],
    lookRemoteId: raw.look_id ?? undefined,
    aiJobId: raw.ai_job_id ?? undefined,
    source: raw.source || 'manual',
    updatedAt: raw.updated_at || raw.created_at || new Date().toISOString(),
  }
}

export async function fetchPostDrafts(): Promise<{ drafts: PublishDraft[]; limit: number }> {
  const raw = await apiRequest<{ drafts: RemotePostDraft[]; limit: number }>('/post-drafts')
  return {
    drafts: (raw.drafts || []).map(mapRemoteDraft),
    limit: raw.limit || 30,
  }
}

export async function createRemoteDraft(
  payload: DraftPayload,
): Promise<{ draft: PublishDraft; created: boolean }> {
  const raw = await apiRequest<{ draft: RemotePostDraft; created: boolean }>('/post-drafts', {
    method: 'POST',
    data: payload,
  })
  return { draft: mapRemoteDraft(raw.draft), created: Boolean(raw.created) }
}

export async function updateRemoteDraft(
  draftId: number,
  payload: DraftPayload,
): Promise<PublishDraft> {
  const raw = await apiRequest<{ draft: RemotePostDraft }>(`/post-drafts/${draftId}`, {
    method: 'PUT',
    data: payload,
  })
  return mapRemoteDraft(raw.draft)
}

export async function deleteRemoteDraft(draftId: number): Promise<void> {
  await apiRequest(`/post-drafts/${draftId}`, { method: 'DELETE' })
}

export async function publishRemoteDraft(
  draftId: number, aiJobId?: number, publishKey?: string,
  changes?: { title: string; caption: string; tags: string[]; images: string[]; look_id?: number },
): Promise<RemotePost> {
  const raw = await apiRequest<{ post: RemotePost }>(`/post-drafts/${draftId}/publish`, {
    method: 'POST',
    data: aiJobId && publishKey ? { ai_job_id: aiJobId, request_key: publishKey, changes } : {},
  })
  return raw.post
}
