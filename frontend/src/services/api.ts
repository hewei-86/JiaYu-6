import { COLORS } from '../data/catalog'
import { findFixedNailStyle } from '../data/fixedNailStyles'
import { readNailMaterial } from '../data/nailMaterials'
import { readOrnaments } from '../data/ornaments'
import type {
  AssistantCard,
  Author,
  AuthorProfile,
  ChatMessage,
  CommunityPost,
  ConversationSummary,
  DecorId,
  Finish,
  Hand,
  Look,
  NailDesign,
  PostComment,
  PublishDraft,
  DraftSource,
} from '../types'
import { DEFAULT_LOOK } from '../data/looks'
import { readStudioLayout } from '../utils/studioLayout'
import { resolvePostMediaUrl } from '../utils/postMediaUrl'

export const API_BASE = (import.meta.env.VITE_API_BASE as string | undefined) || 'http://127.0.0.1:8000/api/v1'
const TOKEN_KEY = 'nailed-atelier:phone-session'
let sessionToken: string | undefined
let sessionExpired: (() => void) | undefined

export function onSessionExpired(handler: () => void) {
  sessionExpired = handler
}

interface RequestOptions {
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
      timeout: 20000,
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
        reject(new ApiError(error.errMsg || '网络连接失败，请检查后端服务', 0))
      },
    })
  })
}

export function sendPhoneCode(phone: string): Promise<{ expires_in: number; retry_after: number }> {
  return apiRequest('/auth/sms/send', {
    method: 'POST',
    data: { phone },
    auth: false,
  })
}

interface PhoneLoginReply {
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

export interface RemoteAuthor {
  id: number
  nickname: string
  handle: string
  initial: string
  tone: string
  bio?: string
  avatar_url?: string | null
}

export interface RemoteNail {
  fixedStyle?: unknown
  material?: unknown
  ornaments?: unknown
  line?: NailDesign['line']
  color?: {
    id?: string
    code?: string
    name?: string
    hex?: string
    family?: string
    finish?: Finish
  }
  finish?: Finish
  decor?: string
}

export interface RemoteLook {
  id: number
  name: string
  subtitle: string
  shape: Look['shape']
  nails: {
    theme?: string
    studio_layout?: unknown
    left?: RemoteNail[]
    right?: RemoteNail[]
  }
  status?: string
  source?: string
  cover_url?: string | null
  created_at?: string
  updated_at?: string
  client_key?: string | null
  published_post_id?: number | null
}

export interface RemotePost {
  id: number
  title: string
  caption: string
  tags: string[]
  status: string
  featured: boolean
  cover_url?: string | null
  images?: string[]
  like_count: number
  comment_count: number
  favorite_count: number
  liked: boolean
  favorited: boolean
  author: RemoteAuthor
  look: RemoteLook
  created_at: string
  comments?: RemoteComment[]
}

export interface RemoteComment {
  id: number | string
  content: string
  created_at: string
  author: RemoteAuthor
}

export interface RemotePostPage {
  posts: RemotePost[]
}

export interface RemoteColor {
  is_new?: boolean
  id: number
  brand: string
  code: string
  name: string
  hex: string
  family: string
  finish: Finish
  sort_order: number
}

export interface RemoteColorPage {
  colors: RemoteColor[]
}

export interface RemoteLikeResult {
  liked: boolean
  like_count: number
}

export interface RemoteFavoriteResult {
  favorited: boolean
  favorite_count: number
}

export interface RemoteAssistantCard {
  post_id: number
  reason: string
}

export interface RemoteAssistantMessage {
  id: number
  role: string
  content: string
  cards: RemoteAssistantCard[]
  sources: number[]
  created_at: string
}

export interface RemoteAssistantReply {
  thread_id: number
  title: string
  user_message: RemoteAssistantMessage
  assistant_message: RemoteAssistantMessage
}

export interface RemoteAssistantThreadSummary {
  id: number
  title: string
  message_count: number
  created_at: string
  updated_at: string
}

export interface RemoteAssistantThread {
  id: number
  title: string
  created_at: string
  messages: RemoteAssistantMessage[]
}

export interface RemoteLookResponse {
  id: number
  name: string
  subtitle: string
  shape: Look['shape']
  nails: Look['hands'] | {
    left?: RemoteNail[]
    right?: RemoteNail[]
  }
}

export interface RemoteTryonJob {
  id: number
  status: string
  provider: string
  result_asset_url: string | null
  remaining_quota: number
  created_at: string
  note?: string
}

export interface MembershipOrder {
  id: string
  status: 'pending' | 'paid' | 'closed'
  price_cents: number
  created_at: string
  paid_at: string | null
  expires_at: string | null
  payment_method: 'simulation' | 'alipay_sandbox'
}

export interface MembershipSummary {
  plan: { price_cents: number; duration_days: number; tryons: number }
  active: boolean
  expires_at: string | null
  free_remaining: number
  member_remaining: number
  remaining_quota: number
  simulation_enabled: boolean
  alipay_sandbox_enabled?: boolean
  orders: MembershipOrder[]
}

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

export async function fetchRemotePosts(): Promise<RemotePost[]> {
  const result = await apiRequest<RemotePostPage>('/posts?limit=30')
  return result.posts
}

export async function fetchFavoritePage(before: number | null) {
  const cursor = before === null ? '' : `&before=${before}`
  return apiRequest<RemotePostPage & { next_cursor: number | null }>(`/users/me/favorites?limit=50${cursor}`)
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

interface RemoteLookWrite {
  name: string
  subtitle: string
  shape: Look['shape']
  nails: Look['hands'] & { theme?: string; studio_layout?: Look['studioLayout'] }
  client_key?: string
}

export function remoteLookNails(look: Look): RemoteLookWrite['nails'] {
  return { ...look.hands, theme: look.theme, studio_layout: look.studioLayout }
}

export async function fetchSavedLooks(): Promise<RemoteLook[]> {
  const result = await apiRequest<{ looks: RemoteLook[] }>('/looks')
  return result.looks
}

export async function createRemoteLook(payload: RemoteLookWrite): Promise<{ id: number; reused?: boolean }> {
  return apiRequest('/looks', { method: 'POST', data: payload })
}

export async function updateRemoteLook(
  lookId: number,
  payload: RemoteLookWrite,
): Promise<{ id: number }> {
  return apiRequest<{ id: number }>(`/looks/${lookId}`, { method: 'PUT', data: payload })
}

export async function deleteRemoteLook(lookId: number): Promise<{ ok: boolean }> {
  return apiRequest<{ ok: boolean }>(`/looks/${lookId}`, { method: 'DELETE' })
}

export function fetchRemoteAssistantThreads() {
  return apiRequest<{ threads: RemoteAssistantThreadSummary[]; deleted_thread_ids?: number[] }>('/assistant/threads')
}

export async function fetchRemoteAssistantThread(threadId: number): Promise<RemoteAssistantThread> {
  type Page = RemoteAssistantThread & { next_before_id?: number | null }
  const path = `/assistant/threads/${threadId}`
  const latest = await apiRequest<Page>(path)
  const pages = [latest.messages]
  let before = latest.next_before_id
  while (before) {
    const page = await apiRequest<Page>(`${path}?before_id=${before}`)
    pages.push(page.messages)
    before = page.next_before_id
  }
  return { ...latest, messages: pages.reverse().flat() }
}

export function deleteRemoteAssistantThread(threadId: number) {
  return apiRequest<void>(`/assistant/threads/${threadId}`, { method: 'DELETE' })
}

export async function createRemoteThread(): Promise<{ id: number; title: string }> {
  return apiRequest<{ id: number; title: string }>('/assistant/threads', { method: 'POST', data: {} })
}

export async function sendRemoteAssistantMessage(threadId: number, content: string): Promise<RemoteAssistantReply> {
  return apiRequest<RemoteAssistantReply>(`/assistant/threads/${threadId}/messages`, {
    method: 'POST',
    data: { content },
  })
}

export async function createRemoteTryonJob(payload: {
  look_snapshot: Record<string, unknown>
  fidelity_settings: Record<string, unknown>
}): Promise<RemoteTryonJob> {
  return apiRequest<RemoteTryonJob>('/tryon/jobs', { method: 'POST', data: payload })
}

const REMOTE_THEMES: Array<{ words: string[]; theme: string }> = [
  { words: ['镜面', '冷调', 'Y2K', '海盐', '冰'], theme: 'ice' },
  { words: ['酒红', '婚礼', '勃艮第', '显白'], theme: 'wine' },
  { words: ['森系', '磨砂', '苔原'], theme: 'sage' },
  { words: ['暗黑', '黑巧', '金箔'], theme: 'cocoa' },
  { words: ['法式', '珍珠', '奶油'], theme: 'blush' },
  { words: ['玫瑰', '珠光', '约会', '春日'], theme: 'lavender' },
  { words: ['琥珀', '贝母'], theme: 'porcelain' },
  { words: ['焦糖', '通勤', '奶咖'], theme: 'sand' },
]

function pickTheme(post: RemotePost): string {
  const haystack = `${post.title} ${post.caption} ${(post.tags || []).join(' ')}`
  for (const option of REMOTE_THEMES) {
    if (option.words.some((word) => haystack.includes(word))) return option.theme
  }
  return 'blush'
}

function normalizeFinish(raw?: string): Finish {
  const allowed: Finish[] = ['gloss', 'cat', 'matte', 'french', 'chrome', 'pearl', 'glitter']
  return allowed.includes(raw as Finish) ? (raw as Finish) : 'gloss'
}

function normalizeDecor(raw?: string): DecorId {
  const allowed: DecorId[] = ['none', 'pearl', 'gold', 'star', 'line']
  return allowed.includes(raw as DecorId) ? (raw as DecorId) : 'none'
}

function remoteColorToPolish(nail: RemoteNail): NailDesign['color'] {
  const code = nail.color?.code || ''
  const existing = COLORS.find((color) => color.code === code)
  const finish = normalizeFinish(nail.finish)
  return {
    id: nail.color?.id || existing?.id || code || 'remote-color',
    code: code || 'AY-API',
    name: nail.color?.name || existing?.name || '社区色',
    family: nail.color?.family || existing?.family || 'special',
    hex: nail.color?.hex || existing?.hex || '#C9A180',
    finish: nail.color?.finish || existing?.finish || finish,
  }
}

function mapNail(nail: RemoteNail | undefined): NailDesign {
  const fallback = DEFAULT_LOOK.hands.right[0]
  if (!nail) return { ...fallback, color: { ...fallback.color } }
  return {
    color: remoteColorToPolish(nail),
    finish: normalizeFinish(nail.finish),
    decor: normalizeDecor(nail.decor),
    fixedStyle: findFixedNailStyle(nail.fixedStyle)?.id,
    material: readNailMaterial(nail.material),
    line: nail.line,
    ornaments: readOrnaments(nail.ornaments),
  }
}

function mapHands(rawLook: RemoteLook): Look['hands'] {
  const left = (rawLook.nails?.left || []).slice(0, 5).map(mapNail)
  const right = (rawLook.nails?.right || []).slice(0, 5).map(mapNail)
  while (left.length < 5) left.push(mapNail(undefined))
  while (right.length < 5) right.push(mapNail(undefined))
  return { left, right }
}

export function mapRemoteLook(raw: RemoteLook, theme: string): Look {
  const source: Look['source'] =
    raw.source === 'ai-tryon' ? 'ai-tryon' : raw.source === 'user' ? 'user' : 'curated'
  return {
    id: `remote-look-${raw.id}`,
    name: raw.name,
    subtitle: raw.subtitle,
    shape: raw.shape,
    hands: mapHands(raw),
    studioLayout: readStudioLayout(raw.nails?.studio_layout),
    theme: raw.nails?.theme || theme,
    source,
    status: raw.status === 'published' ? 'published' : raw.status === 'draft' ? 'draft' : undefined,
    coverUrl: raw.cover_url || undefined,
    updatedAt: raw.updated_at,
    publishedPostId: raw.published_post_id ? String(raw.published_post_id) : undefined,
  }
}

function relativeTime(isoValue?: string): string {
  if (!isoValue) return '刚刚'
  const date = new Date(isoValue)
  const diff = Date.now() - date.getTime()
  if (Number.isNaN(diff)) return '刚刚'
  if (diff < 60_000) return '刚刚'
  if (diff < 3_600_000) return `${Math.floor(diff / 60_000)} 分钟前`
  if (diff < 86_400_000) return `${Math.floor(diff / 3_600_000)} 小时前`
  if (diff < 7 * 86_400_000) return `${Math.floor(diff / 86_400_000)} 天前`
  return `${date.getMonth() + 1}/${date.getDate()}`
}

export function mapRemoteComment(comment: RemoteComment): PostComment {
  return {
    id: `remote-comment-${comment.id}`,
    author: {
      id: `remote-user-${comment.author.id}`,
      userId: comment.author.id,
      name: comment.author.nickname,
      handle: comment.author.handle,
      initial: comment.author.initial,
      tone: comment.author.tone,
    },
    text: comment.content,
    time: relativeTime(comment.created_at),
  }
}

export function mapRemotePost(raw: RemotePost): CommunityPost & { liked: boolean; favorited: boolean } {
  const look = mapRemoteLook(raw.look, pickTheme(raw))
  const comments = (raw.comments || []).map(mapRemoteComment)
  const coverUrl = resolvePostMediaUrl(raw.cover_url, API_BASE)
  const images = (raw.images || []).map((image) => resolvePostMediaUrl(image, API_BASE) || '').filter(Boolean)
  return {
    id: String(raw.id),
    look,
    author: mapRemoteAuthor(raw.author),
    title: raw.title,
    caption: raw.caption,
    tags: raw.tags || [],
    likes: Math.max(0, (raw.like_count || 0) - (raw.liked ? 1 : 0)),
    comments,
    time: relativeTime(raw.created_at),
    featured: raw.featured,
    liked: raw.liked,
    favorited: raw.favorited,
    coverUrl,
    images: images.length ? images : coverUrl ? [coverUrl] : [],
    referenceOnly: !raw.look.nails?.left?.length && !raw.look.nails?.right?.length,
  }
}

export function mapRemoteComments(rawPostsComments: RemoteComment[]): PostComment[] {
  return rawPostsComments.map(mapRemoteComment)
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

export interface RemoteUserProfile {
  user: RemoteAuthor
  posts: RemotePost[]
  stats: { post_count: number; follower_count: number; following_count: number }
  is_following: boolean
  is_self: boolean
}

export function mapRemoteAuthor(raw: RemoteAuthor): Author {
  return {
    id: `remote-user-${raw.id}`,
    userId: raw.id,
    name: raw.nickname,
    handle: raw.handle,
    initial: raw.initial,
    tone: raw.tone,
    bio: raw.bio,
    avatarUrl: raw.avatar_url || undefined,
  }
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

interface RemoteConversation {
  id: number
  peer: RemoteAuthor | null
  last_message: string
  last_message_at: string
  unread_count: number
}

interface RemoteChatMessage {
  id: number
  conversation_id: number
  sender_id: number
  kind: 'text' | 'post'
  content: string
  post: { id: number; title: string; cover_url?: string | null; images?: string[]; look_id?: number } | null
  mine: boolean
  created_at: string
}

function mapRemoteConversation(raw: RemoteConversation): ConversationSummary {
  return {
    id: raw.id,
    peer: raw.peer
      ? {
          id: raw.peer.id,
          name: raw.peer.nickname,
          handle: raw.peer.handle,
          initial: raw.peer.initial,
          tone: raw.peer.tone,
          bio: raw.peer.bio,
        }
      : null,
    lastMessage: raw.last_message || '',
    lastMessageAt: raw.last_message_at,
    unreadCount: raw.unread_count || 0,
  }
}

function mapRemoteChatMessage(raw: RemoteChatMessage): ChatMessage {
  return {
    id: raw.id,
    conversationId: raw.conversation_id,
    mine: Boolean(raw.mine),
    kind: raw.kind,
    content: raw.content,
    post: raw.post
      ? {
          id: raw.post.id,
          title: raw.post.title,
          coverUrl: raw.post.cover_url || undefined,
          images: raw.post.images?.length ? raw.post.images : raw.post.cover_url ? [raw.post.cover_url] : [],
          lookId: raw.post.look_id,
        }
      : null,
    createdAt: raw.created_at,
  }
}

export async function fetchConversations(): Promise<{ conversations: ConversationSummary[]; unreadTotal: number }> {
  const raw = await apiRequest<{ conversations: RemoteConversation[]; unread_total: number }>('/conversations')
  return {
    conversations: (raw.conversations || []).map(mapRemoteConversation),
    unreadTotal: raw.unread_total || 0,
  }
}

export async function createConversation(peerId: number): Promise<ConversationSummary> {
  const raw = await apiRequest<RemoteConversation>('/conversations', {
    method: 'POST',
    data: { peer_id: peerId },
  })
  return mapRemoteConversation(raw)
}

export async function fetchConversationMessages(
  conversationId: number,
  afterId = 0,
): Promise<{ messages: ChatMessage[]; conversation: ConversationSummary }> {
  const raw = await apiRequest<{ messages: RemoteChatMessage[]; conversation: RemoteConversation }>(
    `/conversations/${conversationId}/messages${afterId ? `?after_id=${afterId}` : ''}`,
  )
  return {
    messages: (raw.messages || []).map(mapRemoteChatMessage),
    conversation: mapRemoteConversation(raw.conversation),
  }
}

export async function sendChatMessage(
  conversationId: number,
  payload: { content?: string; kind?: 'text' | 'post'; postId?: number },
): Promise<ChatMessage> {
  const raw = await apiRequest<RemoteChatMessage>(`/conversations/${conversationId}/messages`, {
    method: 'POST',
    data: { content: payload.content || '', kind: payload.kind || 'text', post_id: payload.postId ?? null },
  })
  return mapRemoteChatMessage(raw)
}

export async function markConversationRead(conversationId: number, throughId: number): Promise<number> {
  const result = await apiRequest<{ remaining?: number }>(
    `/conversations/${conversationId}/read?through_id=${throughId}`, { method: 'POST', data: {} },
  )
  return result.remaining ?? 0
}

interface RemoteMe extends RemoteAuthor {
  follower_count?: number
  following_count?: number
  phone_masked?: string | null
  has_password?: boolean
}

function mapMe(raw: RemoteMe) {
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
