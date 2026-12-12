import type { Author, AuthorProfile } from '../types'
import { apiRequest } from '../infrastructure/request'
import type { PhoneLoginReply } from './authApi'
import type { RemoteAuthor, RemotePost } from './contracts'
import { mapRemotePost, mapRemoteAuthor } from './mappers'

export interface RemoteUserProfile {
  user: RemoteAuthor
  posts: RemotePost[]
  stats: { post_count: number; follower_count: number; following_count: number }
  is_following: boolean
  is_self: boolean
}


export async function fetchUserProfile(userId: number): Promise<AuthorProfile> {
  const raw = await apiRequest<RemoteUserProfile>(`/users/${userId}/public`)
  return {
    userId: raw.user.id,
    name: raw.user.nickname,
    handle: raw.user.handle,
    initial: raw.user.initial,
    tone: raw.user.tone,
    bio: raw.user.bio || '',
    avatarUrl: raw.user.avatar_url || undefined,
    postCount: raw.stats?.post_count ?? raw.posts.length,
    followerCount: raw.stats?.follower_count ?? 0,
    followingCount: raw.stats?.following_count ?? 0,
    isFollowing: Boolean(raw.is_following),
    isSelf: Boolean(raw.is_self),
    posts: raw.posts.map(mapRemotePost),
  }
}

export async function lookupRemoteUser(handle: string): Promise<Author> {
  const raw = await apiRequest<RemoteAuthor>(`/users/by-handle/${encodeURIComponent(handle)}`)
  return mapRemoteAuthor(raw)
}

export async function toggleRemoteFollow(userId: number): Promise<{ following: boolean; follower_count: number }> {
  return apiRequest<{ following: boolean; follower_count: number }>(`/users/${userId}/follow`, {
    method: 'POST',
    data: {},
  })
}

export async function uploadImageData(dataUrl: string): Promise<string> {
  const result = await apiRequest<{ url: string }>('/uploads/base64', {
    method: 'POST',
    data: { data: dataUrl },
  })
  return result.url
}


export interface RemoteMe extends RemoteAuthor {
  follower_count?: number
  following_count?: number
  phone_masked?: string | null
  has_password?: boolean
}

export function mapMe(raw: RemoteMe) {
  return {
    user: mapRemoteAuthor(raw),
    followerCount: raw.follower_count || 0,
    followingCount: raw.following_count || 0,
    phoneMasked: raw.phone_masked || '',
    hasPassword: Boolean(raw.has_password),
  }
}

export async function fetchMe() {
  return mapMe(await apiRequest<RemoteMe>('/users/me'))
}

export async function updateMyProfile(profile: { nickname: string; bio: string; avatar_data?: string }) {
  return mapMe(await apiRequest<RemoteMe>('/users/me', { method: 'PUT', data: profile }))
}

export function requestMyPasswordCode(): Promise<{ retry_after: number }> {
  return apiRequest('/auth/password/me/send', { method: 'POST' })
}

export function changeMyPassword(code: string, password: string): Promise<PhoneLoginReply> {
  return apiRequest('/auth/password/me', { method: 'POST', data: { code, password } })
}
