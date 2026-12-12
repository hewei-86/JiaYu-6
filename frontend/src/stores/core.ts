import { domains, names, serializeDomain, feedback, type Domain } from '../utils/storageDomains'
import { computed, reactive, watch, ref } from 'vue'
import type { AssistantThread, Author, AuthorProfile, ChatMessage, CommunityPost, ConversationPeer, ConversationSummary, Hand, Look, PostComment, PublishDraft, SkinToneId, StudioScope, TabKey, TryOnHistoryItem, Polish } from '../types'
import { COMMUNITY_POSTS, DEFAULT_LOOK, XHS_POSTS, cloneLook } from '../data/looks'
import { COLORS } from '../data/catalog'
import { readStudioHandScale } from '../utils/studioLayout'
import { clearAuthToken, onSessionExpired, mapRemotePost, reportIssue } from '../services/api'
import type { SaveState } from '../utils/lookConflict'

export const runtime = {
  accountStorageKey: null as string | null,
  sessionEpoch: 0,
  chatSelection: 0,
  assistantDetailRequest: 0,
  assistantHistoryRequest: 0,
  looksRevision: 0,
  toastTimer: null as ReturnType<typeof setTimeout> | null,
  remoteBootPromise: null as Promise<void> | null,
  reactionRevision: 0,
  favoriteRequest: 0,
  favoriteScanRevision: 0,
}
export type BackendStatus = 'idle' | 'connecting' | 'online' | 'offline'
export type AssistantLoadStatus = 'idle' | 'loading' | 'ready' | 'error'

export const STORAGE_KEY = 'nailed-atelier:state:v1'
export const CURRENT_USER = reactive<Author>({ id: '', name: '', handle: '', initial: '', tone: '' })
export const session = reactive<{ status: 'checking' | 'guest' | 'ready' | 'unavailable' }>({ status: 'checking' })



export type TryonScope = 'single' | 'all'

export interface PersistedState {
  currentLook?: Look
  savedLooks?: Look[]
  userPosts?: CommunityPost[]
  likedPostIds?: string[]
  favoritePostIds?: string[]
  favoritePostCache?: CommunityPost[]
  userComments?: Record<string, PostComment[]>
  skinTone?: SkinToneId
  studioHandScale?: Record<Hand, number>
  threads?: AssistantThread[]
  activeThreadId?: string | null
  workbenchHistory?: TryOnHistoryItem[]
  remoteLookIds?: Record<string, number>
  pendingLookIds?: string[]
  remoteThreadIds?: Record<string, number>
  publishDrafts?: PublishDraft[]
}

export interface AppState {
  pages: { posts:number; looks:number; chats:number; threads:string; deleted:string }
  saveStates:Record<string,SaveState>
  activeTab: TabKey
  currentLook: Look
  studioReference: { url: string; title: string } | null
  savedLooks: Look[]
  userPosts: CommunityPost[]
  likedPostIds: string[]
  favoritePostIds: string[]
  favoritePostCache: CommunityPost[]
  favoriteStatus: AssistantLoadStatus
  favoriteCursor: number | null
  userComments: Record<string, PostComment[]>
  selectedHand: Hand
  selectedNail: number
  skinTone: SkinToneId
  tryonScope: TryonScope
  studioScope: StudioScope
  studioHandScale: Record<Hand, number>
  threads: AssistantThread[]
  activeThreadId: string | null
  assistantHistoryStatus: AssistantLoadStatus
  assistantDetailStatus: AssistantLoadStatus
  assistantSendingThreadId: string | null
  deletingAssistantThreadId: string | null
  assistantPreview: string
  aiTyping: boolean
  workbenchOpen: boolean
  postDetailId: string | null
  publishOpen: boolean
  publishTargetId: string | null
  editingDraftId: string | null
  publishDrafts: PublishDraft[]
  publishDraftsLoaded: boolean
  designResultOpen: boolean
  aiTryOnOpen: boolean
  aiTryOnJobId: number | null
  profileSection: 'works' | 'tryons' | 'drafts' | 'favorites'
  aiTryOnLook: Look | null
  aiTryOnPost: { look: Look; photo: string; title: string } | null
  messagesOpen: boolean
  membershipOpen: boolean
  authorProfile: AuthorProfile | null
  authorLoading: boolean
  myUserId: number | null
  myFollowingCount: number
  myFollowerCount: number
  followingIds: number[]
  conversations: ConversationSummary[]
  conversationsLoaded: boolean
  conversationsUnread: number
  activeConversationId: number | null
  chatPeer: ConversationPeer | null
  chatMessages: ChatMessage[]
  chatLoading: boolean
  chatOpen: boolean
  workbenchHistory: TryOnHistoryItem[]
  toast: { text: string; visible: boolean }
  lastStudioAction: string
  remotePosts: CommunityPost[]
  backendStatus: BackendStatus
  remoteLookIds: Record<string, number>
  pendingLookIds: string[]
  lookListStatus: 'idle' | 'loading' | 'ready' | 'error'
  deletingLookId: string | null
  failedLookDeletes: string[]
  phoneMasked: string
  hasPassword: boolean
  remoteThreadIds: Record<string, number>
  catalogColors: Polish[]
}

export function initialState(): AppState {
  return {
    activeTab: 'community',
    currentLook: cloneLook(DEFAULT_LOOK),
    studioReference: null,
    savedLooks: [],
    userPosts: [],
    likedPostIds: [],
    favoritePostIds: [],
    favoritePostCache: [],
    favoriteStatus: 'idle',
    favoriteCursor: null,
    userComments: {},
    selectedHand: 'right',
    selectedNail: 2,
    skinTone: 'porcelain',
    tryonScope: 'all',
    studioScope: 'ten',
    studioHandScale: readStudioHandScale(null),
    threads: [],
    activeThreadId: null,
    assistantHistoryStatus: 'idle',
    assistantDetailStatus: 'idle',
    assistantSendingThreadId: null,
    deletingAssistantThreadId: null,
    assistantPreview: '',
    aiTyping: false,
    workbenchOpen: false,
    postDetailId: null,
    publishOpen: false,
    publishTargetId: null,
    editingDraftId: null,
    publishDrafts: [],
    publishDraftsLoaded: false,
    designResultOpen: false,
    aiTryOnOpen: false,
    aiTryOnJobId: null,
    profileSection: 'works',
    aiTryOnLook: null,
    aiTryOnPost: null,
    messagesOpen: false,
    membershipOpen: false,
    authorProfile: null,
    authorLoading: false,
    myUserId: null,
    myFollowingCount: 0,
    myFollowerCount: 0,
    followingIds: [],
    conversations: [],
    conversationsLoaded: false,
    conversationsUnread: 0,
    activeConversationId: null,
    chatPeer: null,
    chatMessages: [],
    chatLoading: false,
    chatOpen: false,
    workbenchHistory: [],
    toast: { text: '', visible: false },
    lastStudioAction: '',
    remotePosts: [],
    backendStatus: 'idle',
    remoteLookIds: {},
    pendingLookIds: [],
    pages:{posts:0,looks:0,chats:0,threads:'',deleted:''},
    saveStates:{},
    lookListStatus: 'idle',
    deletingLookId: null,
    failedLookDeletes: [],
    phoneMasked: '',
    hasPassword: false,
    remoteThreadIds: {},
    catalogColors: COLORS.map((color) => ({ ...color })),
  }
}


export const state = reactive<AppState>(initialState())


export function remotePostNumber(postId: string): number | null {
  if (![...state.remotePosts, ...state.favoritePostCache].some((post) => post.id === postId)) return null
  const value = Number(postId)
  return Number.isSafeInteger(value) && value > 0 ? value : null
}

export type ReactionKey = 'likedPostIds' | 'favoritePostIds'
export const reactionChanges = new Map<string, number>()
export const pendingReactions = new Set<string>()

export function canReadReaction(key: ReactionKey, id: string, revision: number) {
  const request = `${runtime.sessionEpoch}/${key}/${id}`
  return !pendingReactions.has(request) && (reactionChanges.get(request) ?? 0) <= revision
}

export function setReaction(key: ReactionKey, id: string, enabled: boolean) {
  if (enabled === state[key].includes(id)) return
  state[key] = enabled ? [id, ...state[key]] : state[key].filter((value) => value !== id)
}

export function mergePostFlags(post: ReturnType<typeof mapRemotePost>, revision: number) {
  if (canReadReaction('likedPostIds', post.id, revision)) {
    setReaction('likedPostIds', post.id, post.liked)
  } else {
    const cached = state.remotePosts.find((item) => item.id === post.id)
      ?? state.favoritePostCache.find((item) => item.id === post.id)
    if (cached) post.likes = cached.likes
  }
  if (canReadReaction('favoritePostIds', post.id, revision)) {
    setReaction('favoritePostIds', post.id, post.favorited)
  }
}

export const allPosts = computed<CommunityPost[]>(() => {
  const remoteWithCover = state.remotePosts.filter(
    (post) => Boolean(post.coverUrl) || Boolean(post.images?.length),
  )
  return [
    ...state.userPosts,
    ...XHS_POSTS,
    ...remoteWithCover,
    ...(state.userPosts.length + XHS_POSTS.length + remoteWithCover.length ? [] : COMMUNITY_POSTS),
  ]
})

export const activeThread = computed<AssistantThread | null>(
  () => state.threads.find((thread) => thread.id === state.activeThreadId) ?? null,
)

/** 作品状态统一口径：显式 status 优先，老数据（无 status）按来源推断。 */
export function lookStatus(look: Look): 'draft' | 'published' {
  if (look.status) return look.status
  return look.source === 'curated' ? 'published' : 'draft'
}


export function showToast(text: string) {
  if (runtime.toastTimer) clearTimeout(runtime.toastTimer)
  state.toast = { text, visible: true }
  runtime.toastTimer = setTimeout(() => {
    state.toast = { ...state.toast, visible: false }
  }, 2200)
}


export function logout() {
  persistState()
  for (const timer of timers.values()) clearTimeout(timer)
  timers.clear()
  if (runtime.toastTimer) clearTimeout(runtime.toastTimer)
  runtime.sessionEpoch += 1
  reactionChanges.clear()
  runtime.accountStorageKey = null
  runtime.remoteBootPromise = null
  clearAuthToken()
  Object.assign(CURRENT_USER, { id: '', userId: undefined, name: '', handle: '', initial: '', tone: '', bio: '', avatarUrl: undefined })
  Object.assign(state, initialState())
  session.status = 'guest'
}

onSessionExpired(logout)

export const timers = new Map<Domain,ReturnType<typeof setTimeout>>()
export const dragging = ref(false)
export function setOrnamentDrag(active:boolean) { dragging.value = active }

export function flushDomain(domain:Domain,force=false) {
  if (!runtime.accountStorageKey) return false
  clearTimeout(timers.get(domain))
  timers.delete(domain)
  try {
    const raw = serializeDomain(state,domain,!force && dragging.value)
    if (raw === undefined) return false
    uni.setStorageSync(runtime.accountStorageKey+':'+domain,raw)
    return true
  } catch {
    reportIssue('storage')
    uni.showToast({title:feedback.storage,icon:'none'})
    return false
  }
}

export function persistState() {
  return names.map(name=>flushDomain(name,true)).every(Boolean)
}

for (const name of names) {
  watch(() => name==='studio' && dragging.value ? null : domains[name].map(key=>state[key]), value=>{
    clearTimeout(timers.get(name))
    if (value && runtime.accountStorageKey) timers.set(name,setTimeout(()=>flushDomain(name),240))
  },{deep:true})
}

export function newSavedLookId() {
  return `saved-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`
}
