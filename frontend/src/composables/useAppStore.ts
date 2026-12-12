import { computed, reactive, watch } from 'vue'
import type {
  AssistantMessage,
  AssistantThread,
  Author,
  AuthorProfile,
  ChatMessage,
  CommunityPost,
  ConversationPeer,
  ConversationSummary,
  Finish,
  Hand,
  Look,
  NailDesign,
  NailLine,
  NailMaterial,
  NailShape,
  PostComment,
  PublishDraft,
  DraftSource,
  SkinToneId,
  StudioScope,
  TabKey,
  TryOnHistoryItem,
  Polish,
} from '../types'
import { AI_OPENERS, COMMUNITY_POSTS, DEFAULT_LOOK, XHS_POSTS, cloneLook } from '../data/looks'
import { COLORS } from '../data/catalog'
import type { FixedNailStyleId } from '../data/fixedNailStyles'
import { applyNailMaterial } from '../data/nailMaterials'
import { buildLocalAssistantReply, recentRecommendationPreferences } from '../utils/assistant'
import { mapAssistantMessage, mergeAssistantMessages, mergeAssistantThreads } from '../utils/assistantHistory'
import { readStudioHandScale } from '../utils/studioLayout'
import {
  changeMyPassword,
  createConversation,
  createRemoteComment,
  createRemoteLook,
  createRemotePost,
  createRemoteThread,
  createRemoteTryonJob,
  createRemoteDraft,
  deleteRemoteAssistantThread,
  deleteRemoteDraft,
  deleteRemoteLook,
  fetchPostDrafts,
  fetchSavedLooks,
  publishRemoteDraft,
  saveAiTryonDraft,
  updateRemoteDraft,
  clearAuthToken,
  getAuthToken,
  onSessionExpired,
  registerPhoneAccount,
  resetPhonePassword,
  setAuthToken,
  verifyPhoneCode,
  verifyPhonePassword,
  fetchConversationMessages,
  fetchConversations,
  fetchMe,
  fetchRemoteAssistantThread,
  fetchRemoteAssistantThreads,
  fetchRemoteColors,
  fetchFavoritePage,
  fetchRemotePost,
  fetchRemotePosts,
  fetchUserProfile,
  lookupRemoteUser,
  mapRemoteColor,
  mapRemoteComments,
  mapRemoteLook,
  mapRemotePost,
  remoteLookNails,
  markConversationRead,
  sendChatMessage,
  sendRemoteAssistantMessage,
  toggleRemoteFavorite,
  toggleRemoteFollow,
  toggleRemoteLike,
  updateRemoteLook,
  updateMyProfile,
} from '../services/api'
import { ApiError, uploadImageData } from '../services/api'
import { durableDraftImage, isRemoteDraftImage } from '../utils/image'
import type { RemotePost } from '../services/api'

type BackendStatus = 'idle' | 'connecting' | 'online' | 'offline'
type AssistantLoadStatus = 'idle' | 'loading' | 'ready' | 'error'

const STORAGE_KEY = 'nailed-atelier:state:v1'
const CURRENT_USER = reactive<Author>({ id: '', name: '', handle: '', initial: '', tone: '' })
const session = reactive<{ status: 'checking' | 'guest' | 'ready' | 'unavailable' }>({ status: 'checking' })
let accountStorageKey: string | null = null
let sessionEpoch = 0
let chatSelection = 0
const draftSyncs = new Map<string, Promise<PublishDraft>>()
let assistantDetailRequest = 0
let assistantHistoryRequest = 0
let looksRevision = 0
const lookWrites = new Map<string, Promise<number | undefined>>()

type TryonScope = 'single' | 'all'

interface PersistedState {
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

interface AppState {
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

function initialState(): AppState {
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
    lookListStatus: 'idle',
    deletingLookId: null,
    failedLookDeletes: [],
    phoneMasked: '',
    hasPassword: false,
    remoteThreadIds: {},
    catalogColors: COLORS.map((color) => ({ ...color })),
  }
}

function readPersisted(key: string): PersistedState {
  try {
    const value = uni.getStorageSync(key)
    if (!value) return {}
    const saved = JSON.parse(value) as PersistedState
    return { ...saved, studioHandScale: readStudioHandScale(saved.studioHandScale) }
  } catch (error) {
    console.warn('Failed to restore local state', error)
    return {}
  }
}

const state = reactive<AppState>(initialState())

let toastTimer: ReturnType<typeof setTimeout> | null = null
let remoteBootPromise: Promise<void> | null = null

function remotePostNumber(postId: string): number | null {
  if (![...state.remotePosts, ...state.favoritePostCache].some((post) => post.id === postId)) return null
  const value = Number(postId)
  return Number.isSafeInteger(value) && value > 0 ? value : null
}

type ReactionKey = 'likedPostIds' | 'favoritePostIds'
let reactionRevision = 0
let favoriteRequest = 0
let favoriteScanRevision = 0
const reactionChanges = new Map<string, number>()
const pendingReactions = new Set<string>()

function canReadReaction(key: ReactionKey, id: string, revision: number) {
  const request = `${sessionEpoch}/${key}/${id}`
  return !pendingReactions.has(request) && (reactionChanges.get(request) ?? 0) <= revision
}

function setReaction(key: ReactionKey, id: string, enabled: boolean) {
  if (enabled === state[key].includes(id)) return
  state[key] = enabled ? [id, ...state[key]] : state[key].filter((value) => value !== id)
}

function mergePostFlags(post: ReturnType<typeof mapRemotePost>, revision: number) {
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

export function useAppStore() {
  function showToast(text: string) {
    if (toastTimer) clearTimeout(toastTimer)
    state.toast = { text, visible: true }
    toastTimer = setTimeout(() => {
      state.toast = { ...state.toast, visible: false }
    }, 2200)
  }

  async function bootstrapRemote() {
    if (remoteBootPromise) return remoteBootPromise
    const token = getAuthToken()
    if (!token) {
      session.status = 'guest'
      return
    }

    session.status = 'checking'
    state.backendStatus = 'connecting'
    remoteBootPromise = (async () => {
      try {
        const me = await fetchMe()
        if (token !== getAuthToken()) return
        if (!me.user.userId) throw new ApiError('无法读取账号信息')
        const key = `${STORAGE_KEY}:user:${me.user.userId}`
        let restoreLatestAssistant = false
        if (key !== accountStorageKey) {
          sessionEpoch += 1
          accountStorageKey = key
          const saved = readPersisted(key)
          restoreLatestAssistant = saved.activeThreadId === undefined
          Object.assign(state, initialState(), saved)
          if (restoreLatestAssistant) state.activeThreadId = state.threads[0]?.id ?? null
        }
        Object.assign(CURRENT_USER, me.user)
        state.myUserId = me.user.userId
        state.myFollowingCount = me.followingCount
        state.myFollowerCount = me.followerCount
        state.phoneMasked = me.phoneMasked
        state.hasPassword = me.hasPassword
        state.backendStatus = 'online'
        session.status = 'ready'
        if (state.activeThreadId) void openAssistantThread(state.activeThreadId)
        void loadAssistantHistory(restoreLatestAssistant)

        const revision = reactionRevision
        const [colors, posts] = await Promise.allSettled([fetchRemoteColors(), fetchRemotePosts()])
        if (token !== getAuthToken()) return
        if (colors.status === 'fulfilled') {
          state.catalogColors = colors.value.map(mapRemoteColor)
        }
        if (posts.status === 'fulfilled') {
          const mapped = posts.value.map(mapRemotePost)
          for (const post of mapped) mergePostFlags(post, revision)
          state.remotePosts = mapped
        }
        void loadConversations()
        void loadSavedLooks()
        void loadPublishDrafts()
      } catch (error) {
        if (token !== getAuthToken()) return
        if (error instanceof ApiError && [401, 403].includes(error.status)) {
          logout()
        } else {
          state.backendStatus = 'offline'
          session.status = 'unavailable'
        }
      }
    })()
    const pending = remoteBootPromise
    try {
      await pending
    } finally {
      if (remoteBootPromise === pending) remoteBootPromise = null
    }
  }

  async function openPhoneSession(token: string, message: string) {
    setAuthToken(token)
    await bootstrapRemote()
    if (session.status === 'ready') showToast(message)
  }

  async function loginWithPhone(phone: string, code: string, newPassword?: string) {
    const result = newPassword === undefined
      ? await verifyPhoneCode(phone, code)
      : await resetPhonePassword(phone, code, newPassword)
    const message = newPassword !== undefined ? '密码已设置' : result.registered ? '注册成功' : '已登录'
    await openPhoneSession(result.access_token, message)
  }

  async function loginWithPassword(phone: string, password: string) {
    const result = await verifyPhonePassword(phone, password)
    await openPhoneSession(result.access_token, '已登录')
  }

  async function registerWithPhone(nickname: string, phone: string, code: string, password: string) {
    const result = await registerPhoneAccount(nickname, phone, code, password)
    await openPhoneSession(result.access_token, '注册成功')
  }

  function storePostDetails(post: ReturnType<typeof mapRemotePost>, revision: number) {
    mergePostFlags(post, revision)
    const index = state.remotePosts.findIndex((item) => item.id === post.id)
    if (index >= 0) state.remotePosts.splice(index, 1, post)
    else state.remotePosts.unshift(post)

    if (isFavorite(post.id)) cacheFavorite(post)
  }

  async function hydrateRemotePost(postId: string, knownRecommendation = false) {
    const apiId = knownRecommendation && /^[1-9]\d*$/.test(postId) ? Number(postId) : remotePostNumber(postId)
    if (!apiId || state.backendStatus !== 'online') return
    const epoch = sessionEpoch
    const revision = reactionRevision
    try {
      const raw = await fetchRemotePost(apiId)
      if (epoch === sessionEpoch) storePostDetails(mapRemotePost(raw), revision)
    } catch (error) {
      console.warn('Unable to refresh remote post details.', error)
    }
  }

  function loadAssistantCardPosts(postIds: string[]) {
    for (const id of new Set(postIds)) {
      if (!getPost(id)) void hydrateRemotePost(id, true)
    }
  }

  function setTab(tab: TabKey) {
    state.activeTab = tab
    state.postDetailId = null
    state.publishOpen = false
    state.publishTargetId = null
    state.editingDraftId = null
    state.designResultOpen = false
    state.workbenchOpen = false
    closeAiTryOn()
    state.messagesOpen = false
    state.membershipOpen = false
    state.authorProfile = null
    if (tab === 'profile') {
      state.profileSection = 'works'
      void loadConversations()
    }
  }

  function openMessages() {
    state.messagesOpen = true
  }

  function closeMessages() {
    state.messagesOpen = false
  }

  function getPost(postId: string): CommunityPost | undefined {
    return allPosts.value.find((post) => post.id === postId)
      ?? state.remotePosts.find((post) => post.id === postId)
      ?? state.favoritePostCache.find((post) => post.id === postId)
  }

  function isLiked(postId: string): boolean {
    return state.likedPostIds.includes(postId)
  }

  function isFavorite(postId: string): boolean {
    return state.favoritePostIds.includes(postId)
  }

  function getComments(postId: string): PostComment[] {
    const post = getPost(postId)
    return [...(post?.comments ?? []), ...(state.userComments[postId] ?? [])]
  }

  function cacheFavorite(post: CommunityPost) {
    state.favoritePostCache = [post, ...state.favoritePostCache.filter((item) => item.id !== post.id)]
  }

  async function loadFavoritePosts(append = false) {
    if (state.backendStatus !== 'online') return
    if (append && (state.favoriteCursor === null || state.favoriteStatus === 'loading')) return
    const epoch = sessionEpoch
    const request = ++favoriteRequest
    const revision = reactionRevision
    if (!append) {
      state.favoriteCursor = null
      favoriteScanRevision = revision
    }
    state.favoriteStatus = 'loading'
    try {
      const page = await fetchFavoritePage(state.favoriteCursor)
      if (epoch !== sessionEpoch || request !== favoriteRequest) return
      const previous = append ? state.favoritePostCache : state.favoritePostCache.filter(
        (post) => !canReadReaction('favoritePostIds', post.id, revision) && isFavorite(post.id),
      )
      const posts = new Map(previous.map((post) => [post.id, post]))
      for (const raw of page.posts) {
        const post = mapRemotePost(raw)
        mergePostFlags(post, revision)
        if (isFavorite(post.id)) posts.set(post.id, post)
      }
      state.favoritePostCache = [...posts.values()]
      state.favoriteCursor = page.next_cursor
      if (page.next_cursor === null) {
        state.favoritePostIds = state.favoritePostIds.filter((id) =>
          !/^[1-9]\d*$/.test(id) || posts.has(id) || !canReadReaction('favoritePostIds', id, favoriteScanRevision),
        )
      }
      state.favoriteStatus = 'ready'
    } catch {
      if (epoch === sessionEpoch && request === favoriteRequest) state.favoriteStatus = 'error'
    }
  }

  async function changeReaction(postId: string, key: ReactionKey) {
    const epoch = sessionEpoch
    const request = `${epoch}/${key}/${postId}`
    if (pendingReactions.has(request)) return
    const enabled = !state[key].includes(postId)
    const apiId = remotePostNumber(postId)
    const post = getPost(postId)
    if (apiId && state.backendStatus !== 'online') {
      showToast('同步失败，请稍后重试')
      return
    }
    setReaction(key, postId, enabled)
    if (key === 'favoritePostIds' && enabled && apiId && post) cacheFavorite(post)
    if (apiId) {
      pendingReactions.add(request)
      reactionChanges.set(request, ++reactionRevision)
      try {
        if (key === 'likedPostIds') {
          const result = await toggleRemoteLike(apiId, enabled)
          if (epoch !== sessionEpoch) return
          setReaction(key, postId, result.liked)
          const base = Math.max(0, result.like_count - Number(result.liked))
          for (const item of [...state.remotePosts, ...state.favoritePostCache]) {
            if (item.id === postId) item.likes = base
          }
        } else {
          const result = await toggleRemoteFavorite(apiId, enabled)
          if (epoch !== sessionEpoch) return
          setReaction(key, postId, result.favorited)
        }
      } catch {
        if (epoch !== sessionEpoch) return
        setReaction(key, postId, !enabled)
        if (key === 'favoritePostIds') {
          if (!enabled && post) cacheFavorite(post)
          if (enabled) state.favoritePostCache = state.favoritePostCache.filter((item) => item.id !== postId)
        }
        showToast('同步失败，请稍后重试')
        return
      } finally {
        pendingReactions.delete(request)
        if (epoch === sessionEpoch) reactionChanges.set(request, ++reactionRevision)
      }
    }
    if (key === 'favoritePostIds') {
      if (!enabled) state.favoritePostCache = state.favoritePostCache.filter((item) => item.id !== postId)
      showToast(enabled ? '已收藏这套灵感' : '已取消收藏')
    }
  }

  function likePost(postId: string) {
    return changeReaction(postId, 'likedPostIds')
  }

  function favoritePost(postId: string) {
    return changeReaction(postId, 'favoritePostIds')
  }

  async function commentPost(postId: string, text: string) {
    const epoch = sessionEpoch
    const content = text.trim()
    if (!content) return
    const apiId = remotePostNumber(postId)
    if (apiId && state.backendStatus === 'online') {
      try {
        const raw = await createRemoteComment(apiId, content)
        const comment = mapRemoteComments([raw])[0]
        const remote = state.remotePosts.find((post) => post.id === postId)
        if (remote) remote.comments = [...remote.comments, comment]
        showToast('评论已发布')
        return
      } catch (error) {
        if (epoch !== sessionEpoch) return
        console.warn('Remote comment failed, keeping a local copy.', error)
      }
    }
    const comment: PostComment = {
      id: `local-comment-${Date.now()}`,
      author: { ...CURRENT_USER },
      text: content,
      time: '刚刚',
    }
    state.userComments = {
      ...state.userComments,
      [postId]: [...(state.userComments[postId] ?? []), comment],
    }
    showToast('评论已发布')
  }

  function selectNail(hand: Hand, index: number) {
    state.selectedHand = hand
    state.selectedNail = index
  }

  function targetsFor(scope: 'single' | 'five' | 'ten'): Array<{ hand: Hand; index: number }> {
    const hands: Hand[] = scope === 'ten' ? ['left', 'right'] : [state.selectedHand]
    if (scope === 'single') return [{ hand: state.selectedHand, index: state.selectedNail }]
    return hands.flatMap((hand) => [0, 1, 2, 3, 4].map((index) => ({ hand, index })))
  }

  function updateNail(
    mutate: (nail: NailDesign) => void,
    scope: 'single' | 'five' | 'ten' = 'single',
  ) {
    targetsFor(scope).forEach(({ hand, index }) => {
      const nail = state.currentLook.hands[hand][index]
      if (nail) mutate(nail)
    })
    state.lastStudioAction = `updated-${Date.now()}`
  }

  function applyPolish(polishId: string, scope: 'single' | 'five' | 'ten' = 'single') {
    const polish =
      state.catalogColors.find((color) => color.id === polishId) ??
      COLORS.find((color) => color.id === polishId)
    if (!polish) return
    updateNail((nail) => {
      delete nail.fixedStyle
      nail.color = { ...polish }
      if (!nail.material) nail.finish = polish.finish
    }, scope)
  }

  function applyFinish(finish: Finish, scope: 'single' | 'five' | 'ten' = 'single') {
    updateNail((nail) => {
      nail.finish = finish
    }, scope)
  }

  function applyMaterial(id: NailMaterial | undefined, scope: StudioScope = 'single') {
    updateNail(nail => {
      if (id) delete nail.fixedStyle
      else if (nail.fixedStyle) return
      applyNailMaterial(nail, id)
    }, scope)
  }

  function applyFixedNailStyle(id: FixedNailStyleId | undefined, scope: StudioScope = 'single') {
    updateNail(nail => {
      if (id) nail.fixedStyle = id
      else delete nail.fixedStyle
    }, scope)
  }

  function applyLine(line: NailLine, scope: 'single' | 'five' | 'ten' = 'single') {
    updateNail((nail) => {
      nail.line = line
    }, scope)
  }

  function setShape(shape: NailShape) {
    state.currentLook.shape = shape
  }

  function setTryonScope(scope: TryonScope) {
    state.tryonScope = scope
  }

  function setStudioScope(scope: StudioScope) {
    state.studioScope = scope
  }

  function applyLook(look: Look, tab: TabKey = 'studio') {
    state.studioReference = null
    state.currentLook = cloneLook(look)
    state.selectedHand = 'right'
    state.selectedNail = 2
    state.postDetailId = null
    state.activeTab = tab
    showToast(`已换上「${look.name}」`)
  }

  function createFromPost(post: CommunityPost) {
    const url = post.coverUrl || post.images?.[0]
    if (post.referenceOnly || post.external || post.look.source === 'ai-tryon') {
      if (!url) {
        showToast('这条帖子暂无配方或参考图')
        return
      }
      setTab('studio')
      showToast('已带入参考原图')
    } else {
      const look = cloneLook(post.look)
      look.id = newSavedLookId()
      look.source = 'user'
      delete look.coverUrl
      delete look.status
      delete look.publishedPostId
      applyLook(look)
    }
    state.studioReference = url ? { url, title: post.title } : null
  }

  function serverLookId(id: string): number | undefined {
    const mapping = state.remoteLookIds[id]
    const remote = /^remote-look-(\d+)$/.exec(id)
    return mapping || (remote ? Number(remote[1]) : undefined)
  }

  function clearPendingLook(id: string) {
    state.pendingLookIds = state.pendingLookIds.filter((item) => item !== id)
  }

  function syncSavedLook(id: string): Promise<number | undefined> {
    const epoch = sessionEpoch
    const key = `${epoch}:${id}`
    const existing = lookWrites.get(key)
    if (existing) return existing
    if (state.backendStatus !== 'online') return Promise.resolve(undefined)

    const write = (async () => {
      try {
        for (;;) {
          const look = state.savedLooks.find((item) => item.id === id)
          if (!look || epoch !== sessionEpoch) return undefined
          let remoteId = serverLookId(id)
          const payload = {
            name: look.name,
            subtitle: look.subtitle,
            shape: look.shape,
            nails: remoteLookNails(look),
          }
          if (remoteId) {
            await updateRemoteLook(remoteId, payload)
          } else {
            const created = await createRemoteLook({ ...payload, client_key: id })
            if (epoch !== sessionEpoch) return undefined
            remoteId = created.id
            state.remoteLookIds[id] = remoteId
            if (created.reused) await updateRemoteLook(remoteId, payload)
          }
          if (epoch !== sessionEpoch) return undefined
          looksRevision += 1
          if (state.savedLooks.find((item) => item.id === id) === look) {
            clearPendingLook(id)
            return remoteId
          }
        }
      } catch (error) {
        if (epoch === sessionEpoch) console.warn('Unable to sync saved design.', error)
        return undefined
      }
    })().finally(() => lookWrites.delete(key))
    lookWrites.set(key, write)
    return write
  }

  function syncLookToRemote(look: Look) {
    if (!state.pendingLookIds.includes(look.id)) state.pendingLookIds.push(look.id)
    void syncSavedLook(look.id)
  }

  async function loadSavedLooks() {
    if (state.lookListStatus === 'loading' || state.backendStatus !== 'online') return
    const epoch = sessionEpoch
    const revision = looksRevision
    state.lookListStatus = 'loading'
    try {
      const rows = await fetchSavedLooks()
      if (epoch !== sessionEpoch) return
      if (revision !== looksRevision) {
        state.lookListStatus = 'ready'
        return
      }
      const existing = new Map(state.savedLooks.map((look) => [look.id, look]))
      const byRemoteId = new Map(state.savedLooks.map((look) => [serverLookId(look.id), look.id]))
      const byPostId = new Map(state.savedLooks.map((look) => [look.publishedPostId, look.id]))
      const pending = new Set(state.pendingLookIds)
      const ids: Record<string, number> = {}
      const cloud = rows.map((row) => {
        const linkedId = row.published_post_id ? byPostId.get(String(row.published_post_id)) : undefined
        const id = byRemoteId.get(row.id) || linkedId || row.client_key || `remote-look-${row.id}`
        ids[id] = row.id
        const local = existing.get(id)
        const synced = { ...mapRemoteLook(row, local?.theme || 'sand'), id }
        return local && pending.has(id)
          ? { ...local, status: synced.status, publishedPostId: synced.publishedPostId }
          : synced
      })
      const localOnly = state.savedLooks.filter((look) => !ids[look.id] && !serverLookId(look.id))
      state.savedLooks = [...localOnly, ...cloud]
      state.remoteLookIds = ids
      state.pendingLookIds = state.pendingLookIds.filter((id) => state.savedLooks.some((look) => look.id === id))
      state.lookListStatus = 'ready'
      for (const look of localOnly) {
        if (look.status !== 'published' && look.source !== 'curated') syncLookToRemote(look)
      }
      for (const id of pending) {
        if (ids[id]) void syncSavedLook(id)
      }
    } catch (error) {
      if (epoch !== sessionEpoch) return
      state.lookListStatus = 'error'
      console.warn('Unable to load saved designs.', error)
    }
  }

  async function saveMyProfile(profile: { nickname: string; bio: string; avatar_data?: string }) {
    const me = await updateMyProfile(profile)
    Object.assign(CURRENT_USER, me.user)
    for (const post of [...state.remotePosts, ...state.userPosts]) {
      if (post.author.userId === me.user.userId) post.author = { ...me.user }
    }
  }

  async function saveNewPassword(code: string, password: string) {
    const result = await changeMyPassword(code, password)
    setAuthToken(result.access_token)
    state.hasPassword = true
  }

  async function openLinkedPost(id: string) {
    const epoch = sessionEpoch
    const tab = state.activeTab
    const apiId = Number(id)
    const cached = getPost(id)
    if (!/^[1-9][0-9]*$/.test(id) || !Number.isSafeInteger(apiId)) {
      if (cached) openPost(id)
      else showToast('这条帖子已不可查看')
      return
    }
    if (cached && state.backendStatus !== 'online') {
      openPost(id)
      return
    }
    const revision = reactionRevision
    try {
      const raw = await fetchRemotePost(apiId)
      if (epoch !== sessionEpoch || tab !== state.activeTab) return
      const post = mapRemotePost(raw)
      storePostDetails(post, revision)
      state.postDetailId = post.id
    } catch (error) {
      if (epoch !== sessionEpoch || tab !== state.activeTab) return
      showToast(error instanceof ApiError && [403, 404, 410].includes(error.status) ? '这条帖子已不可查看' : '加载帖子失败，请重试')
    }
  }

  function newSavedLookId() {
    return `saved-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`
  }

  function lookFingerprint(look: Look): string {
    return JSON.stringify(look.hands)
  }

  function uniqueLookName(name: string): string {
    const now = new Date()
    const stamp = `${now.getMonth() + 1}.${String(now.getDate()).padStart(2, '0')}`
    const base = name.replace(/\s*·\s*\d{1,2}\.\d{2}(\s*\d+)?$/, '').trim() || '新的十指'
    let candidate = `${base} · ${stamp}`
    let index = 2
    while (state.savedLooks.some((item) => item.name === candidate)) {
      candidate = `${base} · ${stamp} ${index}`
      index += 1
    }
    return candidate
  }

  /**
   * 完成设计：把这套十指存进「我的作品」。
   * 同一套设计重复保存会更新原条目，不同设计则新增一条草稿，不会覆盖已有作品。
   */
  function saveDesignToWorks(): Look {
    const copy = cloneLook(state.currentLook)
    copy.source = 'user'
    copy.updatedAt = new Date().toISOString()
    const signature = lookFingerprint(copy)
    const same = state.savedLooks.find((item) => lookFingerprint(item) === signature)

    if (same) {
      copy.id = same.id
      copy.name = same.name
      copy.status = same.status === 'published' ? 'published' : 'draft'
      copy.publishedPostId = same.publishedPostId
      const index = state.savedLooks.indexOf(same)
      state.savedLooks.splice(index, 1, copy)
      showToast('这件作品已在「我的作品」里更新')
    } else {
      copy.id = newSavedLookId()
      copy.status = 'draft'
      delete copy.publishedPostId
      copy.name = uniqueLookName(copy.name)
      state.savedLooks = [copy, ...state.savedLooks]
      showToast('已存入我的作品 · 草稿')
    }
    state.currentLook = cloneLook(copy)
    state.currentLook.id = copy.id
    syncLookToRemote(copy)
    return copy
  }

  function saveCurrentLook(showMessage = true) {
    const copy = cloneLook(state.currentLook)
    const existingIndex = state.savedLooks.findIndex((look) => look.id === copy.id)
    copy.source = 'user'
    copy.updatedAt = new Date().toISOString()
    if (!copy.status) copy.status = 'draft'
    if (existingIndex >= 0) {
      const previous = state.savedLooks[existingIndex]
      copy.status = previous.status === 'published' ? 'published' : copy.status
      copy.publishedPostId = previous.publishedPostId
      state.savedLooks.splice(existingIndex, 1, copy)
    } else {
      copy.id = newSavedLookId()
      copy.status = 'draft'
      state.currentLook.id = copy.id
      state.savedLooks.unshift(copy)
    }
    syncLookToRemote(copy)
    if (showMessage) showToast('已保存到我的作品')
  }

  function removeSavedLook(id: string) {
    void deleteSavedLook(id)
  }

  async function deleteSavedLook(id: string) {
    const look = state.savedLooks.find((item) => item.id === id)
    if (!look || state.deletingLookId) return
    const epoch = sessionEpoch
    state.deletingLookId = id
    try {
      let remoteId = serverLookId(id)
      if (state.pendingLookIds.includes(id)) remoteId = (await syncSavedLook(id)) || remoteId
      if (epoch !== sessionEpoch) return
      if (state.pendingLookIds.includes(id) && !remoteId) throw new ApiError('联网后重试删除')
      if (remoteId) await deleteRemoteLook(remoteId)
      if (epoch !== sessionEpoch) return
      looksRevision += 1
      state.savedLooks = state.savedLooks.filter((item) => item.id !== id)
      delete state.remoteLookIds[id]
      clearPendingLook(id)
      state.failedLookDeletes = state.failedLookDeletes.filter((item) => item !== id)
      if (state.currentLook.id === id) state.currentLook = cloneLook(DEFAULT_LOOK)
      if (state.publishTargetId === id) state.publishTargetId = null
      showToast(lookStatus(look) === 'published' ? '已从作品移除，社区帖子仍保留' : '已删除作品')
    } catch (error) {
      if (epoch !== sessionEpoch) return
      if (!state.failedLookDeletes.includes(id)) state.failedLookDeletes.push(id)
      showToast('删除失败，作品已保留，可以重试')
    } finally {
      if (epoch === sessionEpoch) state.deletingLookId = null
    }
  }

  function openPost(postId: string) {
    state.postDetailId = postId
    void hydrateRemotePost(postId)
  }

  function closePost() {
    state.postDetailId = null
  }

  function openWorkbench() {
    state.workbenchOpen = true
    state.postDetailId = null
    state.publishOpen = false
    state.designResultOpen = false
  }

  function closeWorkbench() {
    state.workbenchOpen = false
  }

  function openPublish(lookId?: string) {
    state.publishOpen = true
    state.publishTargetId = lookId ?? null
    state.editingDraftId = null
    state.designResultOpen = false
  }

  function closePublish() {
    state.publishOpen = false
    state.publishTargetId = null
    state.editingDraftId = null
  }

  function openDesignResult() {
    state.designResultOpen = true
  }

  function closeDesignResult() {
    state.designResultOpen = false
  }

  function openAiTryOn() {
    state.aiTryOnJobId = null
    state.aiTryOnLook = null
    state.aiTryOnPost = null
    state.aiTryOnOpen = true
    state.postDetailId = null
    state.publishOpen = false
    state.designResultOpen = false
    state.workbenchOpen = false
  }

  function resumeAiTryOn(jobId: number) {
    openAiTryOn()
    state.aiTryOnJobId = jobId
  }

  function openSavedDesignTryOn(id: string) {
    const look = state.savedLooks.find((item) => item.id === id)
    if (!look || look.source === 'ai-tryon') return
    openAiTryOn()
    state.aiTryOnLook = cloneLook(look)
  }

  function closeAiTryOn() {
    state.aiTryOnOpen = false
    state.aiTryOnJobId = null
    state.aiTryOnLook = null
    state.aiTryOnPost = null
  }

  function openPostTryOn(post: CommunityPost, imageIndex = 0) {
    const photo = post.images?.[imageIndex] || post.coverUrl
    const returnToPost = state.postDetailId === post.id
    openAiTryOn()
    if (returnToPost) state.postDetailId = post.id
    if (photo) state.aiTryOnPost = { look: cloneLook(post.look), photo, title: post.title }
    else state.aiTryOnLook = cloneLook(post.look)
  }

  function openMembership() {
    state.membershipOpen = true
  }

  function closeMembership() {
    state.membershipOpen = false
  }

  function addSavedLook(look: Look) {
    if (state.savedLooks.some((item) => item.id === look.id)) return
    state.savedLooks = [cloneLook(look), ...state.savedLooks]
  }

  function addRemotePost(post: CommunityPost & { liked: boolean; favorited: boolean }) {
    if (state.remotePosts.some((item) => item.id === post.id)) return
    state.remotePosts = [post, ...state.remotePosts]
  }

  function markLookPublished(look: Look, postId: string, images: string[], remoteId?: number) {
    const record = state.savedLooks.find((item) => item.id === look.id)
    if (record) {
      if (remoteId) state.remoteLookIds[record.id] = remoteId
      record.status = 'published'
      record.publishedPostId = postId
      record.updatedAt = new Date().toISOString()
      if (!record.coverUrl && images[0]) record.coverUrl = images[0]
      return
    }
    const saved = cloneLook(look)
    saved.id = newSavedLookId()
    saved.status = 'published'
    saved.publishedPostId = postId
    saved.updatedAt = new Date().toISOString()
    saved.coverUrl = images[0] || saved.coverUrl
    state.savedLooks = [saved, ...state.savedLooks]
    if (remoteId) state.remoteLookIds[saved.id] = remoteId
    if (!state.publishTargetId) state.currentLook.id = saved.id
  }

  async function publishLook(
    targetId: string | null,
    payload: { title: string; caption: string; tags: string[]; images: string[] },
  ) {
    const epoch = sessionEpoch
    const source = (targetId ? state.savedLooks.find((item) => item.id === targetId) : state.currentLook) || state.currentLook
    const look = cloneLook(source)
    look.source = 'user'
    const title = payload.title.trim() || look.name || '今日份指尖'
    const caption = payload.caption.trim() || '今天也把喜欢的颜色留在指尖了。'
    const tags = payload.tags.length ? payload.tags : ['今日灵感']
    const images = payload.images.filter((url) => Boolean(url)).slice(0, 9)
    if (!images.length && look.coverUrl) images.push(look.coverUrl)
    const now = Date.now()

    if (state.backendStatus === 'online') {
      try {
        let remoteLookId = await ensureRemoteLookId(look.id)
        if (epoch !== sessionEpoch) return
        const postPayload = {
          name: look.name,
          subtitle: look.subtitle,
          shape: look.shape,
          nails: remoteLookNails(look),
          title,
          caption,
          tags,
          images,
        }
        let raw: RemotePost
        try {
          raw = await createRemotePost({ ...postPayload, look_id: remoteLookId })
        } catch (error) {
          if (epoch !== sessionEpoch) return
          // 本机缓存的远端 look 可能已被清理，重建后再试一次
          if (remoteLookId && error instanceof ApiError && error.status === 404) {
            const next = { ...state.remoteLookIds }
            delete next[look.id]
            state.remoteLookIds = next
            remoteLookId = await ensureRemoteLookId(look.id)
            if (epoch !== sessionEpoch) return
            raw = await createRemotePost({ ...postPayload, look_id: remoteLookId })
          } else {
            throw error
          }
        }
        const mapped = mapRemotePost(raw)
        state.remotePosts = [mapped, ...state.remotePosts]
        markLookPublished(look, mapped.id, images, raw.look.id)
        state.publishOpen = false
        state.publishTargetId = null
        state.editingDraftId = null
        state.designResultOpen = false
        if (targetId) {
          state.activeTab = 'profile'
        } else {
          state.activeTab = 'community'
          state.postDetailId = mapped.id
        }
        showToast('作品已发布到社区')
        return
      } catch (error) {
        if (epoch !== sessionEpoch) return
        console.warn('Remote publish failed, saving locally instead.', error)
        showToast('云端发布失败，已先保存在本地')
      }
    }

    const post: CommunityPost = {
      id: `user-post-${now}`,
      look,
      author: { ...CURRENT_USER },
      title,
      caption,
      tags,
      likes: 0,
      comments: [],
      time: '刚刚',
      coverUrl: images[0],
      images,
    }
    state.userPosts = [post, ...state.userPosts]
    markLookPublished(look, post.id, images)
    state.publishOpen = false
    state.publishTargetId = null
    state.editingDraftId = null
    state.designResultOpen = false
    if (targetId) {
      state.activeTab = 'profile'
    } else {
      state.activeTab = 'community'
      state.postDetailId = post.id
    }
    showToast('作品已发布到社区')
  }

  function publishCurrentLook(payload: { title: string; caption: string; tags: string[]; images?: string[] }) {
    return publishLook(null, { ...payload, images: payload.images ?? [] })
  }

  function continueEditing(lookId: string) {
    const look = state.savedLooks.find((item) => item.id === lookId)
    if (!look) return
    if (lookStatus(look) === 'published') {
      const copy = cloneLook(look)
      copy.id = newSavedLookId()
      copy.name = `${look.name} 副本`
      copy.status = 'draft'
      copy.publishedPostId = undefined
      copy.updatedAt = new Date().toISOString()
      state.savedLooks = [copy, ...state.savedLooks]
      applyLook(copy)
      showToast('已另存为新草稿')
    } else {
      applyLook(look)
    }
    state.activeTab = 'studio'
    state.postDetailId = null
  }

  function markLookDraft(lookId: string) {
    const look = state.savedLooks.find((item) => item.id === lookId)
    if (look && lookStatus(look) !== 'published') look.status = 'draft'
  }

  async function ensureRemoteLookId(lookId?: string): Promise<number | undefined> {
    if (!lookId) return undefined
    const cached = serverLookId(lookId)
    if (cached && !state.pendingLookIds.includes(lookId)) return cached
    return syncSavedLook(lookId)
  }

  function putDraft(draft: PublishDraft, replaceId?: string) {
    const rest = state.publishDrafts.filter(
      (item) => item.id !== replaceId && item.id !== draft.id && !(draft.remoteId && item.remoteId === draft.remoteId),
    )
    state.publishDrafts = [draft, ...rest]
  }

  async function loadPublishDrafts() {
    const epoch = sessionEpoch
    if (state.backendStatus === 'online') {
      try {
        const { drafts } = await fetchPostDrafts()
        const pending = state.publishDrafts.filter((item) => item.pendingSync)
        if (epoch !== sessionEpoch) return
        const pendingIds = new Set(pending.map(item => item.remoteId))
        state.publishDrafts = [...pending, ...drafts.filter(item => !pendingIds.has(item.remoteId))]
        state.publishDraftsLoaded = true
        void flushPendingDrafts()
        return
      } catch (error) {
        if (epoch !== sessionEpoch) return
        console.warn('Unable to load publish drafts.', error)
      }
    }
    state.publishDraftsLoaded = true
  }

  async function flushPendingDrafts() {
    const epoch = sessionEpoch
    const pending = state.publishDrafts.filter((item) => item.pendingSync)
    for (const draft of pending) {
      try {
        if (epoch !== sessionEpoch || !state.publishDrafts.includes(draft)) continue
        const saved = await writeDraft(draft)
        if (epoch === sessionEpoch && state.publishDrafts.includes(draft)) putDraft(saved, draft.id)
      } catch (error) {
        if (epoch !== sessionEpoch) return
        console.warn('Unable to sync local draft.', error)
      }
    }
  }

  function writeDraft(draft: PublishDraft): Promise<PublishDraft> {
    const epoch = sessionEpoch
    const key = epoch + ':' + draft.id
    const checkSession = () => {
      if (sessionEpoch !== epoch) throw new ApiError('登录状态已变更', 401)
    }
    const write = async () => {
      checkSession()
      const lookId = await ensureRemoteLookId(draft.lookId)
      const images: string[] = []
      for (const source of draft.images) {
        if (isRemoteDraftImage(source)) images.push(source)
        else {
          const data = await durableDraftImage(source)
          checkSession()
          images.push(await uploadImageData(data))
        }
      }
      checkSession()
      const payload = {
        title: draft.title, caption: draft.caption, tags: draft.tags, images,
        look_id: lookId ?? draft.lookRemoteId, ai_job_id: draft.aiJobId, source: draft.source,
      }
      if (draft.remoteId) return updateRemoteDraft(draft.remoteId, payload)
      const result = await createRemoteDraft({ ...payload, client_key: draft.id })
      checkSession()
      if (!result.created && result.draft.remoteId) return updateRemoteDraft(result.draft.remoteId, payload)
      return result.draft
    }
    const previous = draftSyncs.get(key)
    const request = (previous ? previous.then(write, write) : write()).finally(() => {
      if (draftSyncs.get(key) === request) draftSyncs.delete(key)
    })
    draftSyncs.set(key, request)
    return request
  }

  async function savePublishDraft(
    payload: {
      title: string
      caption: string
      tags: string[]
      images: string[]
      lookId?: string | null
      aiJobId?: number
      source?: DraftSource
    },
    draftId?: string | null,
    options?: { forceLocal?: boolean },
  ) {
    const epoch = sessionEpoch
    const existing = draftId ? state.publishDrafts.find((item) => item.id === draftId) : undefined
    const draft: PublishDraft = {
      id: existing?.id ?? `local-${Date.now()}-${Math.random().toString(36).slice(2)}`,
      remoteId: existing?.remoteId,
      publishKey: existing?.publishKey,
      title: payload.title.trim(),
      caption: payload.caption.trim(),
      tags: payload.tags.slice(0, 8),
      images: payload.images.filter(Boolean).slice(0, 9),
      lookId: payload.lookId || undefined,
      lookRemoteId: existing?.lookRemoteId,
      aiJobId: payload.aiJobId ?? existing?.aiJobId,
      source: payload.source ?? existing?.source ?? 'manual',
      updatedAt: new Date().toISOString(),
    }

    if (state.backendStatus === 'online' && !options?.forceLocal) {
      try {
        const saved = await writeDraft(draft)
        if (epoch !== sessionEpoch) throw new ApiError('登录状态已变更', 401)
        putDraft(saved, existing?.id)
        return saved
      } catch (error) {
        if (epoch !== sessionEpoch) throw new ApiError('登录状态已变更', 401)
        console.warn('Draft sync failed, keeping it locally.', error)
      }
    }

    const local: PublishDraft = { ...draft, pendingSync: true }
    putDraft(local, existing?.id)
    if (!persistState()) throw new Error('本机空间不足，草稿未能持久保存')
    return local
  }

  async function removePublishDraft(draftId: string, silent = false) {
    const epoch = sessionEpoch
    const draft = state.publishDrafts.find((item) => item.id === draftId)
    if (draft?.remoteId && state.backendStatus === 'online') {
      try {
        await deleteRemoteDraft(draft.remoteId)
      } catch (error) {
        if (epoch !== sessionEpoch) return
        console.warn('Unable to delete remote draft.', error)
      }
    }
    state.publishDrafts = state.publishDrafts.filter((item) => item.id !== draftId)
    if (!silent) showToast('草稿已删除')
  }

  async function publishDraft(
    draftId: string,
    changes?: { title: string; caption: string; tags: string[]; images: string[]; lookId?: string | null },
  ) {
    const epoch = sessionEpoch
    const draft = state.publishDrafts.find((item) => item.id === draftId)
    if (!draft) return
    if (draft.pendingSync) {
      showToast('草稿尚未同步，联网保存成功后即可发布')
      return
    }
    if (state.backendStatus === 'online' && draft.remoteId) {
      try {
        const editedLook = changes ? await ensureRemoteLookId(changes.lookId ?? undefined) : undefined
        if (epoch !== sessionEpoch) return
        const payload = changes ? { title: changes.title, caption: changes.caption, tags: changes.tags,
          images: changes.images, look_id: editedLook ?? draft.lookRemoteId } : undefined
        const raw = await publishRemoteDraft(draft.remoteId, draft.aiJobId, draft.publishKey, payload)
        if (epoch !== sessionEpoch) return
        const mapped = mapRemotePost(raw)
        state.remotePosts = [mapped, ...state.remotePosts.filter(item => item.id !== mapped.id)]
        const lookId = changes?.lookId ?? draft.lookId
        const linkedLook = state.savedLooks.find((item) => item.id === lookId)
        if (linkedLook) markLookPublished(linkedLook, mapped.id, changes?.images ?? draft.images, raw.look.id)
        state.publishDrafts = state.publishDrafts.filter((item) => item.id !== draftId)
        state.publishOpen = false
        state.publishTargetId = null
        state.editingDraftId = null
        state.activeTab = 'community'
        state.postDetailId = mapped.id
        showToast('草稿已发布到社区')
        return
      } catch (error) {
        if (epoch !== sessionEpoch) return
        console.warn('Publish draft failed.', error)
        showToast(error instanceof Error ? error.message : '发布失败，请稍后重试')
        return
      }
    }
    await publishLook(draft.lookId ?? null, {
      title: draft.title || '今日份指尖',
      caption: draft.caption,
      tags: draft.tags,
      images: draft.images,
    })
    if (epoch !== sessionEpoch) return
    state.publishDrafts = state.publishDrafts.filter((item) => item.id !== draftId)
  }

  function openPublishDraft(draftId: string) {
    const draft = state.publishDrafts.find((item) => item.id === draftId)
    if (!draft) return
    state.editingDraftId = draft.id
    state.publishTargetId = draft.lookId ?? null
    state.publishOpen = true
    state.designResultOpen = false
    state.postDetailId = null
  }

  async function saveAiTryonResultDraft(
    jobId: number,
    payload: { title?: string; caption?: string; tags?: string[] } = {},
  ) {
    const epoch = sessionEpoch
    if (state.backendStatus !== 'online') {
      showToast('联网后才能在草稿箱里保存 AI 作品')
      return null
    }
    try {
      const result = await saveAiTryonDraft(jobId, payload)
      putDraft(result.draft)
      showToast(result.created ? '已存入发布草稿箱' : '草稿已更新')
      return result.draft
    } catch (error) {
      if (epoch !== sessionEpoch) return null
      showToast(error instanceof Error ? error.message : '存草稿失败')
      return null
    }
  }

  async function loadConversations() {
    const epoch = sessionEpoch
    if (state.backendStatus !== 'online') return
    try {
      const result = await fetchConversations()
      state.conversations = result.conversations
      state.conversationsUnread = result.unreadTotal
      state.conversationsLoaded = true
    } catch (error) {
      if (epoch !== sessionEpoch) return
      console.warn('Unable to load conversations.', error)
    }
  }

  async function openAuthor(target: Author | number) {
    const epoch = sessionEpoch
    state.authorLoading = true
    let userId = typeof target === 'number' ? target : target.userId
    if (!userId && typeof target !== 'number') {
      try {
        const resolved = await lookupRemoteUser(target.handle)
        userId = resolved.userId
      } catch (error) {
        if (epoch !== sessionEpoch) return
        console.warn('Unable to resolve author handle.', error)
      }
    }
    if (!userId) {
      state.authorLoading = false
      showToast('暂时无法打开这个作者')
      return
    }
    if (state.backendStatus !== 'online') {
      state.authorLoading = false
      showToast('作者主页需要连接云端后查看')
      return
    }
    try {
      const profile = await fetchUserProfile(userId)
      state.authorProfile = profile
      if (profile.isFollowing && !state.followingIds.includes(userId)) {
        state.followingIds = [...state.followingIds, userId]
      }
      if (!profile.isFollowing) {
        state.followingIds = state.followingIds.filter((id) => id !== userId)
      }
    } catch (error) {
      if (epoch !== sessionEpoch) return
      console.warn('Unable to load author profile.', error)
      showToast('作者主页加载失败')
    } finally {
      state.authorLoading = false
    }
  }

  function closeAuthor() {
    state.authorProfile = null
  }

  async function toggleFollow(userId: number) {
    const epoch = sessionEpoch
    const wasFollowing = state.followingIds.includes(userId)
    if (wasFollowing) state.followingIds = state.followingIds.filter((id) => id !== userId)
    else state.followingIds = [...state.followingIds, userId]
    state.myFollowingCount = Math.max(0, state.myFollowingCount + (wasFollowing ? -1 : 1))
    if (state.authorProfile?.userId === userId) {
      state.authorProfile.isFollowing = !wasFollowing
      state.authorProfile.followerCount = Math.max(0, state.authorProfile.followerCount + (wasFollowing ? -1 : 1))
    }
    try {
      const result = await toggleRemoteFollow(userId)
      state.followingIds = result.following
        ? Array.from(new Set([...state.followingIds, userId]))
        : state.followingIds.filter((id) => id !== userId)
      if (state.authorProfile?.userId === userId) {
        state.authorProfile.isFollowing = result.following
        state.authorProfile.followerCount = result.follower_count
      }
      showToast(result.following ? '已关注' : '已取消关注')
    } catch (error) {
      if (epoch !== sessionEpoch) return
      console.warn('Unable to toggle follow.', error)
      if (wasFollowing) state.followingIds = Array.from(new Set([...state.followingIds, userId]))
      else state.followingIds = state.followingIds.filter((id) => id !== userId)
      state.myFollowingCount = Math.max(0, state.myFollowingCount + (wasFollowing ? 1 : -1))
      if (state.authorProfile?.userId === userId) {
        state.authorProfile.isFollowing = wasFollowing
        state.authorProfile.followerCount = Math.max(0, state.authorProfile.followerCount + (wasFollowing ? 1 : -1))
      }
      showToast('操作失败，请稍后再试')
    }
  }

  async function openChat(peerId: number) {
    const epoch = sessionEpoch
    const selection = ++chatSelection
    if (state.backendStatus !== 'online') {
      showToast('消息功能需要连接云端后使用')
      return
    }
    try {
      const conversation = await createConversation(peerId)
      if (epoch !== sessionEpoch || selection !== chatSelection) return
      state.activeConversationId = conversation.id
      state.chatPeer = conversation.peer
      state.chatMessages = []
      state.chatOpen = true
      const throughId = await loadMessages(conversation.id, 0)
      if (epoch !== sessionEpoch || selection !== chatSelection || state.activeConversationId !== conversation.id) return
      if (throughId) await markChatRead(conversation.id, throughId)
    } catch (error) {
      if (epoch !== sessionEpoch) return
      if (selection !== chatSelection) return
      state.chatLoading = false
      console.warn('Unable to open conversation.', error)
      showToast('会话打开失败')
    }
  }

  async function loadMessages(conversationId: number, afterId = 0) {
    const epoch = sessionEpoch
    const selection = chatSelection
    const isCurrent = () => epoch === sessionEpoch && selection === chatSelection && state.activeConversationId === conversationId
    state.chatLoading = true
    try {
      const result = await fetchConversationMessages(conversationId, afterId)
      if (!isCurrent()) return
      const messages = new Map(state.chatMessages.map(item => [item.id, item]))
      for (const item of result.messages) messages.set(item.id, item)
      state.chatMessages = [...messages.values()].sort((a, b) => a.id - b.id)
      if (result.conversation.peer) state.chatPeer = result.conversation.peer
      return result.messages[result.messages.length - 1]?.id
    } catch (error) {
      if (epoch !== sessionEpoch) return
      console.warn('Unable to load messages.', error)
    } finally {
      if (isCurrent()) state.chatLoading = false
    }
  }

  async function markChatRead(conversationId: number, throughId: number) {
    const epoch = sessionEpoch
    const selection = chatSelection
    if (state.activeConversationId !== conversationId) return
    try {
      const remaining = await markConversationRead(conversationId, throughId)
      if (epoch !== sessionEpoch || selection !== chatSelection) return
      const item = state.conversations.find((conversation) => conversation.id === conversationId)
      if (item) {
        state.conversationsUnread = Math.max(0, state.conversationsUnread - item.unreadCount + remaining)
        item.unreadCount = remaining
      }
    } catch (error) {
      if (epoch !== sessionEpoch) return
      console.warn('Unable to mark conversation read.', error)
    }
  }

  async function sendMessage(payload: { content?: string; kind?: 'text' | 'post'; postId?: number }) {
    const epoch = sessionEpoch
    const conversationId = state.activeConversationId
    if (!conversationId) return
    const content = (payload.content || '').trim()
    if ((payload.kind ?? 'text') === 'text' && !content) return
    try {
      const message = await sendChatMessage(conversationId, { ...payload, content })
      if (epoch !== sessionEpoch) return
      if (state.activeConversationId === conversationId && !state.chatMessages.some(item => item.id === message.id)) {
        state.chatMessages = [...state.chatMessages, message].sort((a, b) => a.id - b.id)
      }
      const summary = message.kind === 'post' && message.post ? `[作品] ${message.post.title}` : content
      const item = state.conversations.find((conversation) => conversation.id === conversationId)
      if (item) {
        item.lastMessage = summary
        item.lastMessageAt = message.createdAt
      }
    } catch (error) {
      if (epoch !== sessionEpoch) return
      console.warn('Unable to send message.', error)
      showToast('消息发送失败')
    }
  }

  function closeChat() {
    chatSelection++
    state.chatLoading = false
    state.chatOpen = false
    state.activeConversationId = null
    state.chatPeer = null
    state.chatMessages = []
    void loadConversations()
  }

  function pollChat() {
    if (!state.chatOpen || state.chatLoading || !state.activeConversationId) return
    const epoch = sessionEpoch
    const conversationId = state.activeConversationId
    const lastId = state.chatMessages[state.chatMessages.length - 1]?.id ?? 0
    void (async () => {
      const throughId = await loadMessages(conversationId, lastId)
      if (throughId && epoch === sessionEpoch && state.activeConversationId === conversationId) {
        await markChatRead(conversationId, throughId)
      }
    })()
  }

  function addWorkbenchHistory(look: Look, image?: string) {
    const item: TryOnHistoryItem = {
      id: `job-${Date.now()}`,
      lookName: look.name,
      createdAt: '刚刚',
      status: 'success',
      look: cloneLook(look),
      image,
    }
    state.workbenchHistory = [item, ...state.workbenchHistory]
    if (state.backendStatus === 'online') {
      createRemoteTryonJob({
        look_snapshot: {
          name: look.name,
          subtitle: look.subtitle,
          shape: look.shape,
          nails: look.hands,
        },
        fidelity_settings: { skin: true, shape: true, light: true },
      }).catch((error) => {
        console.warn('Unable to record remote try-on job.', error)
      })
    }
  }

  async function loadAssistantHistory(restoreLatest = false) {
    if (state.backendStatus !== 'online' || state.assistantHistoryStatus === 'loading') return
    const epoch = sessionEpoch
    const request = ++assistantHistoryRequest
    const selection = assistantDetailRequest
    state.assistantHistoryStatus = 'loading'
    try {
      const result = await fetchRemoteAssistantThreads()
      if (epoch !== sessionEpoch || request !== assistantHistoryRequest) return
      const { threads, remoteIds } = mergeAssistantThreads(
        state.threads, state.remoteThreadIds, result.threads, result.deleted_thread_ids,
      )
      state.threads = threads
      state.remoteThreadIds = remoteIds
      state.assistantHistoryStatus = 'ready'
      if (state.activeThreadId && !threads.some((thread) => thread.id === state.activeThreadId)) {
        newAssistantThread()
      }
      persistState()
      if (restoreLatest && selection === assistantDetailRequest && !state.activeThreadId && threads.length) {
        void openAssistantThread(threads[0].id)
      }
    } catch {
      if (epoch === sessionEpoch && request === assistantHistoryRequest) state.assistantHistoryStatus = 'error'
    }
  }

  async function openAssistantThread(threadId: string) {
    if (state.deletingAssistantThreadId === threadId) return
    const request = ++assistantDetailRequest
    const epoch = sessionEpoch
    state.activeThreadId = threadId
    const remoteId = state.remoteThreadIds[threadId]
    const shouldLoad = remoteId && state.backendStatus === 'online' && state.assistantSendingThreadId !== threadId
    state.assistantDetailStatus = shouldLoad ? 'loading' : 'idle'
    persistState()
    if (!shouldLoad) return
    try {
      const detail = await fetchRemoteAssistantThread(remoteId)
      if (epoch !== sessionEpoch || request !== assistantDetailRequest) return
      const thread = state.threads.find((item) => item.id === threadId)
      if (thread) {
        thread.title = detail.title
        thread.messages = mergeAssistantMessages(thread.messages, detail.messages.map(mapAssistantMessage))
        thread.messageCount = thread.messages.length
        persistState()
      }
      state.assistantDetailStatus = 'ready'
    } catch (error) {
      if (epoch !== sessionEpoch || request !== assistantDetailRequest) return
      if (error instanceof ApiError && error.status === 404) {
        removeAssistantThread(threadId)
        showToast('这条对话已不存在')
      } else {
        state.assistantDetailStatus = 'error'
      }
    }
  }

  function createThread(title: string): AssistantThread {
    const thread: AssistantThread = {
      id: `thread-${Date.now()}`,
      title: title.slice(0, 16) || '新的对话',
      messages: [],
      createdAt: Date.now(),
    }
    state.threads = [thread, ...state.threads]
    state.activeThreadId = thread.id
    return state.threads[0]
  }

  function newAssistantThread() {
    assistantDetailRequest += 1
    state.activeThreadId = null
    state.assistantDetailStatus = 'idle'
    persistState()
  }

  function removeAssistantThread(threadId: string) {
    state.threads = state.threads.filter((thread) => thread.id !== threadId)
    delete state.remoteThreadIds[threadId]
    // A list request started before deletion may still contain this conversation.
    if (state.assistantHistoryStatus === 'loading') {
      assistantHistoryRequest += 1
      state.assistantHistoryStatus = 'idle'
      void loadAssistantHistory()
    }
    if (state.activeThreadId === threadId) newAssistantThread()
    else persistState()
  }

  async function deleteAssistantThread(threadId: string) {
    if (state.deletingAssistantThreadId || !state.threads.some((thread) => thread.id === threadId)) return
    if (state.assistantSendingThreadId === threadId) {
      showToast('请等这一轮回复结束再删除')
      return
    }
    const remoteId = state.remoteThreadIds[threadId]
    if (remoteId && state.backendStatus !== 'online') {
      showToast('联网后才能删除已同步的对话')
      return
    }
    const epoch = sessionEpoch
    state.deletingAssistantThreadId = threadId
    try {
      if (remoteId) await deleteRemoteAssistantThread(remoteId)
      if (epoch !== sessionEpoch) return
      removeAssistantThread(threadId)
      showToast('对话已删除')
    } catch {
      if (epoch === sessionEpoch) showToast('删除失败，请重试')
    } finally {
      if (epoch === sessionEpoch) state.deletingAssistantThreadId = null
    }
  }

  async function sendAssistantMessage(raw: string) {
    const epoch = sessionEpoch
    const text = raw.trim()
    if (!text || state.aiTyping || (state.activeThreadId && state.deletingAssistantThreadId === state.activeThreadId)
      || state.assistantDetailStatus === 'loading'
      || (state.assistantDetailStatus === 'error' && !activeThread.value?.messages.length)) return
    const thread = activeThread.value ?? createThread(text)
    const userMessage: AssistantMessage = {
      id: `msg-${Date.now()}`,
      role: 'user',
      content: text,
      time: '刚刚',
    }
    thread.messages.push(userMessage)
    state.aiTyping = true
    state.assistantSendingThreadId = thread.id
    persistState()

    const capturedThreadId = thread.id
    const previousMessages = thread.messages.slice(0, -1)
    const recentAssistantReplies = previousMessages.filter((message) => message.role === 'assistant').reverse()
    const lastCardIds = recentAssistantReplies.find((message) => message.cards?.length)?.cards?.map((card) => card.postId) ?? []
    const previousIds = previousMessages.flatMap((message) => message.cards?.map((card) => card.postId) ?? [])
    const previousPreferences = recentRecommendationPreferences(previousMessages.slice(-10)
      .filter((message) => message.role === 'user')
      .map((message) => message.content))
    const followups = text.includes('黄皮') || text.includes('显白')
      ? ['再深一点', '不要太红', '换一批']
      : text.includes('通勤')
        ? ['更日常一点', '想要显手长', '换一批']
        : ['再温柔一点', '想更显白', '换一批']

    if (state.backendStatus === 'online') {
      try {
        await new Promise((resolve) => setTimeout(resolve, 450))
        if (epoch !== sessionEpoch) return
        let remoteThreadId = state.remoteThreadIds[capturedThreadId]
        if (!remoteThreadId) {
          const remoteThread = await createRemoteThread()
          if (epoch !== sessionEpoch) return
          remoteThreadId = remoteThread.id
          state.remoteThreadIds = {
            ...state.remoteThreadIds,
            [capturedThreadId]: remoteThreadId,
          }
        }
        const result = await sendRemoteAssistantMessage(remoteThreadId, text)
        if (epoch !== sessionEpoch) return
        const target = state.threads.find((item) => item.id === capturedThreadId)
        if (target) {
          const index = target.messages.findIndex((message) => message.id === userMessage.id)
          if (index >= 0) target.messages.splice(index, 1, mapAssistantMessage(result.user_message))
          const answer = mapAssistantMessage(result.assistant_message)
          target.messages.push({ ...answer, followups: answer.cards?.length ? followups : undefined })
          target.title = result.title
          target.updatedAt = Date.now()
          target.messageCount = target.messages.length
          state.threads = [target, ...state.threads.filter((item) => item.id !== capturedThreadId)]
          persistState()
        }
        state.assistantSendingThreadId = null
        state.aiTyping = false
        return
      } catch (error) {
        if (epoch !== sessionEpoch) return
        console.warn('Remote assistant failed, falling back to local RAG.', error)
      }
    }

    setTimeout(() => {
      if (epoch !== sessionEpoch) return
      const target = state.threads.find((item) => item.id === capturedThreadId)
      if (!target) {
        state.assistantSendingThreadId = null
        state.aiTyping = false
        return
      }
      const reply = buildLocalAssistantReply(
        text,
        allPosts.value,
        previousIds,
        previousPreferences,
        lastCardIds,
        Boolean(recentAssistantReplies[0]?.cards?.length),
      )
      const assistantMessage: AssistantMessage = {
        id: `msg-${Date.now()}-ai`,
        role: 'assistant',
        content: reply.content,
        cards: reply.cards,
        followups: reply.followups,
        time: '刚刚',
      }
      target.messages.push(assistantMessage)
      target.updatedAt = Date.now()
      target.messageCount = target.messages.length
      state.threads = [target, ...state.threads.filter((item) => item.id !== capturedThreadId)]
      state.assistantSendingThreadId = null
      state.aiTyping = false
      persistState()
    }, 900)
  }

  return {
    state,
    user: CURRENT_USER,
    session,
    loginWithPhone,
    loginWithPassword,
    registerWithPhone,
    logout,
    allPosts,
    activeThread,
    aiOpeners: AI_OPENERS,
    showToast,
    bootstrapRemote,
    setTab,
    getPost,
    isLiked,
    isFavorite,
    getComments,
    likePost,
    favoritePost,
    loadFavoritePosts,
    commentPost,
    selectNail,
    applyPolish,
    applyFinish,
    applyMaterial,
    applyFixedNailStyle,
    applyLine,
    setShape,
    setTryonScope,
    setStudioScope,
    applyLook,
    createFromPost,
    saveCurrentLook,
    saveDesignToWorks,
    removeSavedLook,
    deleteSavedLook,
    loadSavedLooks,
    saveMyProfile,
    saveNewPassword,
    openLinkedPost,
    openPost,
    closePost,
    openWorkbench,
    closeWorkbench,
    openPublish,
    closePublish,
    openDesignResult,
    closeDesignResult,
    openAiTryOn,
    resumeAiTryOn,
    openSavedDesignTryOn,
    openPostTryOn,
    closeAiTryOn,
    openMessages,
    closeMessages,
    openMembership,
    closeMembership,
    addSavedLook,
    addRemotePost,
    publishCurrentLook,
    publishLook,
    continueEditing,
    markLookDraft,
    loadPublishDrafts,
    savePublishDraft,
    removePublishDraft,
    publishDraft,
    openPublishDraft,
    saveAiTryonResultDraft,
    openAuthor,
    closeAuthor,
    toggleFollow,
    loadConversations,
    openChat,
    closeChat,
    pollChat,
    sendMessage,
    addWorkbenchHistory,
    openAssistantThread,
    deleteAssistantThread,
    loadAssistantHistory,
    loadAssistantCardPosts,
    newAssistantThread,
    sendAssistantMessage,
  }
}

function logout() {
  persistState()
  if (saveTimer) clearTimeout(saveTimer)
  if (toastTimer) clearTimeout(toastTimer)
  sessionEpoch += 1
  reactionChanges.clear()
  accountStorageKey = null
  remoteBootPromise = null
  clearAuthToken()
  Object.assign(CURRENT_USER, { id: '', userId: undefined, name: '', handle: '', initial: '', tone: '', bio: '', avatarUrl: undefined })
  Object.assign(state, initialState())
  session.status = 'guest'
}

onSessionExpired(logout)

function persistState() {
  if (!accountStorageKey) return false
  try {
    const payload: PersistedState = {
      currentLook: state.currentLook,
      savedLooks: state.savedLooks,
      userPosts: state.userPosts,
      likedPostIds: state.likedPostIds,
      favoritePostIds: state.favoritePostIds,
      favoritePostCache: state.favoritePostCache.slice(0, 50),
      userComments: state.userComments,
      skinTone: state.skinTone,
      studioHandScale: state.studioHandScale,
      threads: state.threads,
      activeThreadId: state.activeThreadId,
      workbenchHistory: state.workbenchHistory,
      remoteLookIds: state.remoteLookIds,
      pendingLookIds: state.pendingLookIds,
      remoteThreadIds: state.remoteThreadIds,
      publishDrafts: state.publishDrafts,
    }
    uni.setStorageSync(accountStorageKey, JSON.stringify(payload))
    return true
  } catch (error) {
    console.warn('Failed to persist local state', error)
    return false
  }
}

let saveTimer: ReturnType<typeof setTimeout> | null = null
watch(
  () => [
    state.currentLook,
    state.savedLooks,
    state.userPosts,
    state.likedPostIds,
    state.favoritePostIds,
    state.favoritePostCache,
    state.userComments,
    state.skinTone,
    state.studioHandScale,
    state.threads,
    state.workbenchHistory,
    state.remoteLookIds,
    state.pendingLookIds,
    state.remoteThreadIds,
    state.publishDrafts,
  ],
  () => {
    if (saveTimer) clearTimeout(saveTimer)
    saveTimer = setTimeout(persistState, 240)
  },
  { deep: true },
)
