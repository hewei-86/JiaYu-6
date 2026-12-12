import { MAGNET_COLORS } from '../data/catalog'
import { getAuthToken, registerPhoneAccount, resetPhonePassword, setAuthToken, verifyPhoneCode, verifyPhonePassword, fetchMe, fetchRemoteColors, fetchRemotePosts, mapRemoteColor, mapRemotePost, ApiError } from '../services/api'
import { runtime, STORAGE_KEY, CURRENT_USER, session, initialState, state, mergePostFlags, showToast, logout } from './core'
import { readPersisted } from '../infrastructure/storage'
import { loadPublishDrafts } from './communityStore'
import { loadConversations } from './chatStore'
import { loadSavedLooks, resolveConflict, syncLookToRemote } from './lookStore'
import { loadAssistantHistory, openAssistantThread } from './assistantStore'

export async function bootstrapRemote() {
  if (runtime.remoteBootPromise) return runtime.remoteBootPromise
  const token = getAuthToken()
  if (!token) {
    session.status = 'guest'
    return
  }

  session.status = 'checking'
  state.backendStatus = 'connecting'
  runtime.remoteBootPromise = (async () => {
    try {
      const me = await fetchMe()
      if (token !== getAuthToken()) return
      if (!me.user.userId) throw new ApiError('无法读取账号信息')
      const key = `${STORAGE_KEY}:user:${me.user.userId}`
      let restoreLatestAssistant = false
      if (key !== runtime.accountStorageKey) {
        runtime.sessionEpoch += 1
        runtime.accountStorageKey = key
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

      const revision = runtime.reactionRevision
      const [colors, posts] = await Promise.allSettled([fetchRemoteColors(), fetchRemotePosts()])
      if (token !== getAuthToken()) return
      if (colors.status === 'fulfilled') {
        state.catalogColors = [...MAGNET_COLORS, ...colors.value.map(mapRemoteColor).filter(c => !c.id.startsWith("mag-"))]
      }
      if (posts.status === 'fulfilled') {
        const mapped = posts.value.map(mapRemotePost)
        for (const post of mapped) mergePostFlags(post, revision)
        state.remotePosts = mapped
        state.pages.posts = mapped.length === 20 ? 20 : 0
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
  const pending = runtime.remoteBootPromise
  try {
    await pending
  } finally {
    if (runtime.remoteBootPromise === pending) runtime.remoteBootPromise = null
  }
}

export async function openPhoneSession(token: string, message: string) {
  setAuthToken(token)
  await bootstrapRemote()
  if (session.status === 'ready') showToast(message)
}

export async function loginWithPhone(phone: string, code: string, newPassword?: string) {
  const result = newPassword === undefined
    ? await verifyPhoneCode(phone, code)
    : await resetPhonePassword(phone, code, newPassword)
  const message = newPassword !== undefined ? '密码已设置' : result.registered ? '注册成功' : '已登录'
  await openPhoneSession(result.access_token, message)
}

export async function loginWithPassword(phone: string, password: string) {
  const result = await verifyPhonePassword(phone, password)
  await openPhoneSession(result.access_token, '已登录')
}

export async function registerWithPhone(nickname: string, phone: string, code: string, password: string) {
  const result = await registerPhoneAccount(nickname, phone, code, password)
  await openPhoneSession(result.access_token, '注册成功')
}

export function retryLook(id:string) {
  if (state.saveStates[id] === 'conflict') return resolveConflict(id)
  if (state.saveStates[id] === 'offline_pending' && state.backendStatus !== 'online') {
    void bootstrapRemote()
    return
  }
  const item = state.savedLooks.find(row=>row.id===id)
  if (item && state.pendingLookIds.includes(id)) syncLookToRemote(item)
}
