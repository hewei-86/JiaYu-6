import type { CommunityPost } from '../types'
import { cloneLook } from '../data/looks'
import { saveAiTryonDraft } from '../services/api'
import { runtime, type TryonScope, state, showToast } from './core'
import { putDraft } from './communityStore'
import { completeLook } from './lookStore'

export function setTryonScope(scope: TryonScope) {
  state.tryonScope = scope
}


export function openAiTryOn() {
  state.aiTryOnJobId = null
  state.aiTryOnLook = null
  state.aiTryOnPost = null
  state.aiTryOnOpen = true
  state.postDetailId = null
  state.publishOpen = false
  state.designResultOpen = false
  state.workbenchOpen = false
}

export function resumeAiTryOn(jobId: number) {
  openAiTryOn()
  state.aiTryOnJobId = jobId
}

export async function openSavedDesignTryOn(id: string) {
  const look = await completeLook(id)
  if (!look || look.source === 'ai-tryon') return
  openAiTryOn()
  state.aiTryOnLook = cloneLook(look)
}



export function openPostTryOn(post: CommunityPost, imageIndex = 0) {
  const photo = post.images?.[imageIndex] || post.coverUrl
  const returnToPost = state.postDetailId === post.id
  openAiTryOn()
  if (returnToPost) state.postDetailId = post.id
  if (photo) state.aiTryOnPost = { look: cloneLook(post.look), photo, title: post.title }
  else state.aiTryOnLook = cloneLook(post.look)
}


export async function saveAiTryonResultDraft(
  jobId: number,
  payload: { title?: string; caption?: string; tags?: string[] } = {},
) {
  const epoch = runtime.sessionEpoch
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
    if (epoch !== runtime.sessionEpoch) return null
    showToast(error instanceof Error ? error.message : '存草稿失败')
    return null
  }
}
