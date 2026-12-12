import { newSavedLookId } from './core'
import { CURRENT_USER } from './core'
import { feedback } from '../utils/storageDomains'
import type { CommunityPost, Look, PostComment, PublishDraft, DraftSource } from '../types'
import { cloneLook } from '../data/looks'
import { createRemoteComment, createRemotePost, createRemoteDraft, deleteRemoteDraft, fetchPostDrafts, publishRemoteDraft, updateRemoteDraft, fetchFavoritePage, fetchRemotePost, fetchRemotePosts, mapRemoteComments, mapRemotePost, remoteLookNails, toggleRemoteFavorite, toggleRemoteLike, reportIssue, ApiError, uploadImageData, type RemotePost } from '../services/api'
import { durableDraftImage, isRemoteDraftImage } from '../utils/image'
import { draftSyncs, loadingPages } from '../infrastructure/syncQueue'
import { runtime, state, remotePostNumber, type ReactionKey, reactionChanges, pendingReactions, canReadReaction, setReaction, mergePostFlags, allPosts, showToast, flushDomain } from './core'
import { completeLook, ensureRemoteLookId } from './lookStore'

export function storePostDetails(post: ReturnType<typeof mapRemotePost>, revision: number) {
  mergePostFlags(post, revision)
  const index = state.remotePosts.findIndex((item) => item.id === post.id)
  if (index >= 0) state.remotePosts.splice(index, 1, post)
  else state.remotePosts.unshift(post)

  if (isFavorite(post.id)) cacheFavorite(post)
}

export async function hydrateRemotePost(postId: string, knownRecommendation = false) {
  const apiId = knownRecommendation && /^[1-9]\d*$/.test(postId) ? Number(postId) : remotePostNumber(postId)
  if (!apiId || state.backendStatus !== 'online') return
  const epoch = runtime.sessionEpoch
  const revision = runtime.reactionRevision
  try {
    const raw = await fetchRemotePost(apiId)
    if (epoch === runtime.sessionEpoch) storePostDetails(mapRemotePost(raw), revision)
  } catch (error) {
    reportIssue('offline')
  }
}

export function loadAssistantCardPosts(postIds: string[]) {
  for (const id of new Set(postIds)) {
    if (!getPost(id)) void hydrateRemotePost(id, true)
  }
}


export function getPost(postId: string): CommunityPost | undefined {
  return allPosts.value.find((post) => post.id === postId)
    ?? state.remotePosts.find((post) => post.id === postId)
    ?? state.favoritePostCache.find((post) => post.id === postId)
}

export function isLiked(postId: string): boolean {
  return state.likedPostIds.includes(postId)
}

export function isFavorite(postId: string): boolean {
  return state.favoritePostIds.includes(postId)
}

export function getComments(postId: string): PostComment[] {
  const post = getPost(postId)
  return [...(post?.comments ?? []), ...(state.userComments[postId] ?? [])]
}

export function cacheFavorite(post: CommunityPost) {
  state.favoritePostCache = [post, ...state.favoritePostCache.filter((item) => item.id !== post.id)]
}

export async function loadFavoritePosts(append = false) {
  if (state.backendStatus !== 'online') return
  if (append && (state.favoriteCursor === null || state.favoriteStatus === 'loading')) return
  const epoch = runtime.sessionEpoch
  const request = ++runtime.favoriteRequest
  const revision = runtime.reactionRevision
  if (!append) {
    state.favoriteCursor = null
    runtime.favoriteScanRevision = revision
  }
  state.favoriteStatus = 'loading'
  try {
    const page = await fetchFavoritePage(state.favoriteCursor)
    if (epoch !== runtime.sessionEpoch || request !== runtime.favoriteRequest) return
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
        !/^[1-9]\d*$/.test(id) || posts.has(id) || !canReadReaction('favoritePostIds', id, runtime.favoriteScanRevision),
      )
    }
    state.favoriteStatus = 'ready'
  } catch {
    if (epoch === runtime.sessionEpoch && request === runtime.favoriteRequest) state.favoriteStatus = 'error'
  }
}

export async function changeReaction(postId: string, key: ReactionKey) {
  const epoch = runtime.sessionEpoch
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
    reactionChanges.set(request, ++runtime.reactionRevision)
    try {
      if (key === 'likedPostIds') {
        const result = await toggleRemoteLike(apiId, enabled)
        if (epoch !== runtime.sessionEpoch) return
        setReaction(key, postId, result.liked)
        const base = Math.max(0, result.like_count - Number(result.liked))
        for (const item of [...state.remotePosts, ...state.favoritePostCache]) {
          if (item.id === postId) item.likes = base
        }
      } else {
        const result = await toggleRemoteFavorite(apiId, enabled)
        if (epoch !== runtime.sessionEpoch) return
        setReaction(key, postId, result.favorited)
      }
    } catch {
      if (epoch !== runtime.sessionEpoch) return
      setReaction(key, postId, !enabled)
      if (key === 'favoritePostIds') {
        if (!enabled && post) cacheFavorite(post)
        if (enabled) state.favoritePostCache = state.favoritePostCache.filter((item) => item.id !== postId)
      }
      showToast('同步失败，请稍后重试')
      return
    } finally {
      pendingReactions.delete(request)
      if (epoch === runtime.sessionEpoch) reactionChanges.set(request, ++runtime.reactionRevision)
    }
  }
  if (key === 'favoritePostIds') {
    if (!enabled) state.favoritePostCache = state.favoritePostCache.filter((item) => item.id !== postId)
    showToast(enabled ? '已收藏这套灵感' : '已取消收藏')
  }
}

export function likePost(postId: string) {
  return changeReaction(postId, 'likedPostIds')
}

export function favoritePost(postId: string) {
  return changeReaction(postId, 'favoritePostIds')
}

export async function commentPost(postId: string, text: string) {
  const epoch = runtime.sessionEpoch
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
      if (epoch !== runtime.sessionEpoch) return
      reportIssue('offline'); showToast(feedback.offline)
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


export async function morePosts() {
  const offset=state.pages.posts, revision=runtime.reactionRevision, epoch=runtime.sessionEpoch
  if (!offset || loadingPages.has('posts')) return
  loadingPages.add('posts')
  try {
    const rows=await fetchRemotePosts(offset)
    if (epoch!==runtime.sessionEpoch || offset!==state.pages.posts) return
    for (const post of rows.map(mapRemotePost)) {
      if (state.remotePosts.some(row=>row.id===post.id)) continue
      mergePostFlags(post,revision)
      state.remotePosts.push(post)
    }
    state.pages.posts=rows.length===20 ? offset+20 : 0
  } catch { showToast('社区加载失败，请重试') }
  finally { loadingPages.delete('posts') }
}


export async function openLinkedPost(id: string) {
  const epoch = runtime.sessionEpoch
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
  const revision = runtime.reactionRevision
  try {
    const raw = await fetchRemotePost(apiId)
    if (epoch !== runtime.sessionEpoch || tab !== state.activeTab) return
    const post = mapRemotePost(raw)
    storePostDetails(post, revision)
    state.postDetailId = post.id
  } catch (error) {
    if (epoch !== runtime.sessionEpoch || tab !== state.activeTab) return
    showToast(error instanceof ApiError && [403, 404, 410].includes(error.status) ? '这条帖子已不可查看' : '加载帖子失败，请重试')
  }
}


export function openPost(postId: string) {
  state.postDetailId = postId
  void hydrateRemotePost(postId)
}

export function closePost() {
  state.postDetailId = null
}


export function openPublish(lookId?: string) {
  state.publishOpen = true
  state.publishTargetId = lookId ?? null
  state.editingDraftId = null
  state.designResultOpen = false
}

export function closePublish() {
  state.publishOpen = false
  state.publishTargetId = null
  state.editingDraftId = null
}


export function addRemotePost(post: CommunityPost & { liked: boolean; favorited: boolean }) {
  if (state.remotePosts.some((item) => item.id === post.id)) return
  state.remotePosts = [post, ...state.remotePosts]
}

export function markLookPublished(look: Look, postId: string, images: string[], remoteId?: number) {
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

export async function publishLook(
  targetId: string | null,
  payload: { title: string; caption: string; tags: string[]; images: string[] },
) {
  const epoch = runtime.sessionEpoch
  const source = targetId ? await completeLook(targetId) : state.currentLook
  if (!source || runtime.sessionEpoch!==epoch) throw new ApiError('请重新选择作品')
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
      if (epoch !== runtime.sessionEpoch) return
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
        if (epoch !== runtime.sessionEpoch) return
        // 本机缓存的远端 look 可能已被清理，重建后再试一次
        if (remoteLookId && error instanceof ApiError && error.status === 404) {
          const next = { ...state.remoteLookIds }
          delete next[look.id]
          state.remoteLookIds = next
          remoteLookId = await ensureRemoteLookId(look.id)
          if (epoch !== runtime.sessionEpoch) return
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
      if (epoch !== runtime.sessionEpoch) return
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


export function publishCurrentLook(payload: { title: string; caption: string; tags: string[]; images?: string[] }) {
  return publishLook(null, { ...payload, images: payload.images ?? [] })
}


export function putDraft(draft: PublishDraft, replaceId?: string) {
  const rest = state.publishDrafts.filter(
    (item) => item.id !== replaceId && item.id !== draft.id && !(draft.remoteId && item.remoteId === draft.remoteId),
  )
  state.publishDrafts = [draft, ...rest]
}

export async function loadPublishDrafts() {
  const epoch = runtime.sessionEpoch
  if (state.backendStatus === 'online') {
    try {
      const { drafts } = await fetchPostDrafts()
      const pending = state.publishDrafts.filter((item) => item.pendingSync)
      if (epoch !== runtime.sessionEpoch) return
      const pendingIds = new Set(pending.map(item => item.remoteId))
      state.publishDrafts = [...pending, ...drafts.filter(item => !pendingIds.has(item.remoteId))]
      state.publishDraftsLoaded = true
      void flushPendingDrafts()
      return
    } catch (error) {
      if (epoch !== runtime.sessionEpoch) return
      reportIssue('offline'); showToast(feedback.offline)
    }
  }
  state.publishDraftsLoaded = true
}

export async function flushPendingDrafts() {
  const epoch = runtime.sessionEpoch
  const pending = state.publishDrafts.filter((item) => item.pendingSync)
  for (const draft of pending) {
    try {
      if (epoch !== runtime.sessionEpoch || !state.publishDrafts.includes(draft)) continue
      const saved = await writeDraft(draft)
      if (epoch === runtime.sessionEpoch && state.publishDrafts.includes(draft)) putDraft(saved, draft.id)
    } catch (error) {
      if (epoch !== runtime.sessionEpoch) return
      reportIssue('cloud')
    }
  }
}

export function writeDraft(draft: PublishDraft): Promise<PublishDraft> {
  const epoch = runtime.sessionEpoch
  const key = epoch + ':' + draft.id
  const checkSession = () => {
    if (runtime.sessionEpoch !== epoch) throw new ApiError('登录状态已变更', 401)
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

export async function savePublishDraft(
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
  const epoch = runtime.sessionEpoch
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
      if (epoch !== runtime.sessionEpoch) throw new ApiError('登录状态已变更', 401)
      putDraft(saved, existing?.id)
      return saved
    } catch (error) {
      if (epoch !== runtime.sessionEpoch) throw new ApiError('登录状态已变更', 401)
      reportIssue('cloud')
    }
  }

  const local: PublishDraft = { ...draft, pendingSync: true }
  putDraft(local, existing?.id)
  if (!flushDomain('drafts')) throw new Error('本机空间不足，草稿未能持久保存')
  return local
}

export async function removePublishDraft(draftId: string, silent = false) {
  const epoch = runtime.sessionEpoch
  const draft = state.publishDrafts.find((item) => item.id === draftId)
  if (draft?.remoteId && state.backendStatus === 'online') {
    try {
      await deleteRemoteDraft(draft.remoteId)
    } catch (error) {
      if (epoch !== runtime.sessionEpoch) return
      console.warn('Unable to delete remote draft.', error)
    }
  }
  state.publishDrafts = state.publishDrafts.filter((item) => item.id !== draftId)
  if (!silent) showToast('草稿已删除')
}

export async function publishDraft(
  draftId: string,
  changes?: { title: string; caption: string; tags: string[]; images: string[]; lookId?: string | null },
) {
  const epoch = runtime.sessionEpoch
  const draft = state.publishDrafts.find((item) => item.id === draftId)
  if (!draft) return
  if (draft.pendingSync) {
    showToast('草稿尚未同步，联网保存成功后即可发布')
    return
  }
  if (state.backendStatus === 'online' && draft.remoteId) {
    try {
      const editedLook = changes ? await ensureRemoteLookId(changes.lookId ?? undefined) : undefined
      if (epoch !== runtime.sessionEpoch) return
      const payload = changes ? { title: changes.title, caption: changes.caption, tags: changes.tags,
        images: changes.images, look_id: editedLook ?? draft.lookRemoteId } : undefined
      const raw = await publishRemoteDraft(draft.remoteId, draft.aiJobId, draft.publishKey, payload)
      if (epoch !== runtime.sessionEpoch) return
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
      if (epoch !== runtime.sessionEpoch) return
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
  if (epoch !== runtime.sessionEpoch) return
  state.publishDrafts = state.publishDrafts.filter((item) => item.id !== draftId)
}

export function openPublishDraft(draftId: string) {
  const draft = state.publishDrafts.find((item) => item.id === draftId)
  if (!draft) return
  state.editingDraftId = draft.id
  state.publishTargetId = draft.lookId ?? null
  state.publishOpen = true
  state.designResultOpen = false
  state.postDetailId = null
}
