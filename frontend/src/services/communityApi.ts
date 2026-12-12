import type { Look, NailDesign } from '../types'
import { apiRequest } from '../infrastructure/request'
import type { RemotePost, RemoteComment, RemotePostPage, RemoteColor, RemoteColorPage, RemoteLikeResult, RemoteFavoriteResult } from './contracts'
import type { RemoteLookWrite } from './lookApi'
import { normalizeFinish } from './mappers'

export async function fetchRemotePosts(offset=0): Promise<RemotePost[]> {
  const result = await apiRequest<RemotePostPage>(`/posts?limit=20&offset=${offset}`)
  return result.posts
}

export async function fetchFavoritePage(before: number | null) {
  const cursor = before === null ? '' : `&before=${before}`
  return apiRequest<RemotePostPage & { next_cursor: number | null }>(`/users/me/favorites?limit=20${cursor}`)
}

export async function fetchRemoteColors(): Promise<RemoteColor[]> {
  const result = await apiRequest<RemoteColorPage>('/colors')
  return result.colors
}

export function mapRemoteColor(raw: RemoteColor): NailDesign['color'] {
  return {
    isNew: raw.is_new,
    id: raw.code,
    code: raw.code,
    name: raw.name,
    family: raw.family,
    hex: raw.hex,
    finish: normalizeFinish(raw.finish),
  }
}

export async function fetchRemotePost(postId: number): Promise<RemotePost> {
  return apiRequest<RemotePost>(`/posts/${postId}`)
}

export async function toggleRemoteLike(postId: number, active?: boolean): Promise<RemoteLikeResult> {
  const query = active === undefined ? '' : `?active=${active}`
  return apiRequest<RemoteLikeResult>(`/posts/${postId}/like${query}`, { method: 'POST' })
}

export async function toggleRemoteFavorite(postId: number, active?: boolean): Promise<RemoteFavoriteResult> {
  const query = active === undefined ? '' : `?active=${active}`
  return apiRequest<RemoteFavoriteResult>(`/posts/${postId}/favorite${query}`, { method: 'POST' })
}

export async function createRemoteComment(postId: number, content: string): Promise<RemoteComment> {
  return apiRequest<RemoteComment>(`/posts/${postId}/comments`, {
    method: 'POST',
    data: { content },
  })
}

export async function createRemotePost(payload: {
  name: string
  subtitle: string
  shape: Look['shape']
  nails: RemoteLookWrite['nails']
  title: string
  caption: string
  tags: string[]
  images?: string[]
  look_id?: number
}): Promise<RemotePost> {
  return apiRequest<RemotePost>('/posts', { method: 'POST', data: payload })
}
