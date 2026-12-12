import { newSavedLookId } from './core'
import { mapRemoteLook } from '../services/api'
import { feedback } from '../utils/storageDomains'
import type { Look } from '../types'
import { DEFAULT_LOOK, cloneLook } from '../data/looks'
import { createRemoteLook, deleteRemoteLook, fetchSavedLooks, remoteLookNails, updateRemoteLook, fetchCloudLook, reportIssue, ApiError } from '../services/api'
import { conflictCopy, saveLocal, saveLabels } from '../utils/lookConflict'
import { lookWrites } from '../infrastructure/syncQueue'
import { runtime, state, lookStatus, showToast, flushDomain } from './core'

import { applyLook } from './studioStore'

export function serverLookId(id: string): number | undefined {
  const mapping = state.remoteLookIds[id]
  const remote = /^remote-look-(\d+)$/.exec(id)
  return mapping || (remote ? Number(remote[1]) : undefined)
}

export function clearPendingLook(id: string) {
  state.pendingLookIds = state.pendingLookIds.filter((item) => item !== id)
}

export function resolveConflict(id:string) {
  const epoch = runtime.sessionEpoch
  const original = state.savedLooks.find(item=>item.id===id)
  const remote = serverLookId(id)
  if (!original || !remote) return
  uni.showModal({
    title:'云端作品有更新', content:'另存副本会保留两份设计。重新加载将放弃本机该作品的修改。',
    confirmText:'另存副本', cancelText:'更多选项',
    success: result => {
      if (epoch !== runtime.sessionEpoch) return
      if (result.confirm) void resolve(true)
      else if (result.cancel) uni.showModal({ title:'重新加载云端版本？', content:'本地已保存的修改会被替换。',confirmText:'重新加载',cancelText:'暂不处理',
        success:r=>{ if (r.confirm) void resolve(false) } })
    }
  })
  async function resolve(keep:boolean) {
    if (!remote || !original || epoch !== runtime.sessionEpoch) return
    try {
      const cloud = await fetchCloudLook(remote)
      if (epoch !== runtime.sessionEpoch) return
      const index = state.savedLooks.indexOf(original)
      if (index < 0 || !state.pendingLookIds.includes(id)) return
      const copy = keep ? conflictCopy(original,newSavedLookId()) : null
      const restored = {...mapRemoteLook(cloud, original.theme),id}
      state.savedLooks.splice(index,1,restored)
      clearPendingLook(id)
      runtime.looksRevision++
      if (state.currentLook.id === id && state.currentLook.name === original.name && lookFingerprint(state.currentLook) === lookFingerprint(original))
        state.currentLook = cloneLook(copy ?? restored)
      state.saveStates[id] = 'synced'
      if (copy) {
        state.savedLooks.unshift(copy)
        syncLookToRemote(copy)
      } else if (!flushDomain('works')) showToast('云端版本已加载，本机缓存更新失败')
    } catch { if (epoch === runtime.sessionEpoch) showToast('云端版本加载失败，本机设计已保留') }
  }
}

export function syncSavedLook(id: string): Promise<number | undefined> {
  const epoch = runtime.sessionEpoch
  const key = `${epoch}:${id}`
  const existing = lookWrites.get(key)
  if (existing) return existing
  if (state.backendStatus !== 'online') return Promise.resolve(undefined)

  state.saveStates[id] = 'syncing_cloud'
  const write = (async () => {
    try {
      for (;;) {
        const look = state.savedLooks.find((item) => item.id === id)
        if (!look || epoch !== runtime.sessionEpoch) return undefined
        let remoteId = serverLookId(id)
        const payload = {
          name: look.name,
          subtitle: look.subtitle,
          shape: look.shape,
          nails: remoteLookNails(look),
        }
        let version: number | undefined
        if (remoteId) {
          version = (await updateRemoteLook(remoteId, {...payload,version:look.version})).version
        } else {
          const created = await createRemoteLook({ ...payload, client_key: id })
          if (epoch !== runtime.sessionEpoch) return undefined
          remoteId = created.id
          state.remoteLookIds[id] = remoteId
          if (created.reused) throw new ApiError('云端已存在此作品',409)
          version = created.version
        }
        if (epoch !== runtime.sessionEpoch) return undefined
        const latest = state.savedLooks.find(item=>item.id===id)
        if (latest && latest.version === look.version) latest.version = version
        if (state.currentLook.id === id) state.currentLook.version = version
        runtime.looksRevision += 1
        if (state.savedLooks.find((item) => item.id === id) === look) {
          clearPendingLook(id)
          state.saveStates[id] = 'synced'
          if (!flushDomain('works')) showToast('已同步云端，但本机缓存更新失败')
          return remoteId
        }
      }
    } catch (error) {
      if (epoch !== runtime.sessionEpoch) return undefined
      if (error instanceof ApiError && error.status === 409) {
        state.saveStates[id] = 'conflict'
        flushDomain('works')
        resolveConflict(id)
      } else {
        reportIssue('cloud')
        state.saveStates[id] = 'sync_failed'
        showToast('云端同步失败，请在我的作品中重试')
      }
      if (epoch === runtime.sessionEpoch) console.warn('Unable to sync saved design.', error)
      return undefined
    }
  })().finally(() => lookWrites.delete(key))
  lookWrites.set(key, write)
  return write
}

export function lookSaveLabel(id:string) {
  if (state.saveStates[id] === 'offline_pending' && state.backendStatus !== 'online') return '本机草稿 · 点此重新联网'
  return saveLabels[state.saveStates[id] ?? (state.pendingLookIds.includes(id) ? 'offline_pending' : serverLookId(id) ? 'synced' : 'editing')]
}



export function syncLookToRemote(look: Look, notify=false) {
  runtime.looksRevision++
  state.saveStates[look.id] = 'saving_local'
  if (!state.pendingLookIds.includes(look.id)) state.pendingLookIds.push(look.id)
  const status = saveLocal(() => flushDomain('works'),state.backendStatus === 'online')
  state.saveStates[look.id] = status
  if (status === 'local_failed') {
    showToast('本机写入失败，请勿关闭页面，清理空间后重试')
    return false
  }
  if (notify) showToast('已保存到本机')
  if (status === 'saved_local') void syncSavedLook(look.id)
  return true
}


export async function completeLook(id:string) {
  const original=state.savedLooks.find(row=>row.id===id)
  if (!original?.summaryOnly) return original
  const remote=serverLookId(id), epoch=runtime.sessionEpoch
  if (!remote) return
  try {
    const data=await fetchCloudLook(remote)
    const index=state.savedLooks.indexOf(original)
    if (epoch!==runtime.sessionEpoch || index<0) return
    const full={...mapRemoteLook(data,original.theme),id,publishedPostId:original.publishedPostId}
    state.savedLooks.splice(index,1,full)
    return full
  } catch { showToast('作品详情加载失败，请联网重试') }
}

export async function loadSavedLooks(more=false) {
  if (state.lookListStatus === 'loading' || state.backendStatus !== 'online') return
  const epoch = runtime.sessionEpoch
  const revision = runtime.looksRevision
  state.lookListStatus = 'loading'
  try {
    const offset=more ? state.pages.looks : 0
    const rows = await fetchSavedLooks(offset)
    if (epoch !== runtime.sessionEpoch) return
    if (revision !== runtime.looksRevision) {
      state.lookListStatus = 'ready'
      return
    }
    state.pages.looks=rows.length===20 ? offset+20 : 0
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
      return local && (pending.has(id) || (!local.summaryOnly && local.version===row.version))
        ? { ...local, status: synced.status, publishedPostId: synced.publishedPostId }
        : synced
    })
    const localOnly = state.savedLooks.filter(look => !ids[look.id] && (pending.has(look.id) || !serverLookId(look.id)))
    for (const look of localOnly) {
      const remote = serverLookId(look.id)
      if (remote) ids[look.id] = remote
    }
    const keep=more ? state.savedLooks.filter(item=>!cloud.some(row=>row.id===item.id)) : localOnly
    state.savedLooks = [...keep, ...cloud]
    state.remoteLookIds = {...state.remoteLookIds,...ids}
    state.pendingLookIds = state.pendingLookIds.filter((id) => state.savedLooks.some((look) => look.id === id))
    state.lookListStatus = 'ready'
    for (const look of more ? [] : localOnly) {
      if (!look.summaryOnly && look.status !== 'published' && look.source !== 'curated') syncLookToRemote(look)
    }
    for (const id of pending) {
      if (ids[id] && !localOnly.some(item=>item.id===id)) void syncSavedLook(id)
    }
  } catch (error) {
    if (epoch !== runtime.sessionEpoch) return
    state.lookListStatus = 'error'
    reportIssue('offline'); showToast(feedback.offline)
  }
}




export function lookFingerprint(look: Look): string {
  return JSON.stringify([look.hands,look.shape,look.studioLayout])
}

export function uniqueLookName(name: string): string {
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
export function saveDesignToWorks(): Look | undefined {
  const copy = cloneLook(state.currentLook)
  copy.source = 'user'
  copy.updatedAt = new Date().toISOString()
  const signature = lookFingerprint(copy)
  const same = state.savedLooks.find((item) => !item.summaryOnly && lookFingerprint(item) === signature)

  if (same) {
    if (copy.id !== same.id) copy.version = same.version
    copy.id = same.id
    copy.name = same.name
    copy.status = same.status === 'published' ? 'published' : 'draft'
    copy.publishedPostId = same.publishedPostId
    const index = state.savedLooks.indexOf(same)
    state.savedLooks.splice(index, 1, copy)
  } else {
    delete copy.version
    copy.id = newSavedLookId()
    copy.status = 'draft'
    delete copy.publishedPostId
    copy.name = uniqueLookName(copy.name)
    state.savedLooks = [copy, ...state.savedLooks]
  }
  state.currentLook = cloneLook(copy)
  state.currentLook.id = copy.id
  return syncLookToRemote(copy,true) ? copy : undefined
}

export function saveCurrentLook(showMessage = true) {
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
    delete copy.version
    copy.id = newSavedLookId()
    copy.status = 'draft'
    state.currentLook.id = copy.id
    state.savedLooks.unshift(copy)
  }
  return syncLookToRemote(copy,showMessage)
}

export function removeSavedLook(id: string) {
  void deleteSavedLook(id)
}

export async function deleteSavedLook(id: string) {
  const look = state.savedLooks.find((item) => item.id === id)
  if (!look || state.deletingLookId) return
  const epoch = runtime.sessionEpoch
  state.deletingLookId = id
  try {
    let remoteId = serverLookId(id)
    if (state.pendingLookIds.includes(id)) remoteId = (await syncSavedLook(id)) || remoteId
    if (epoch !== runtime.sessionEpoch) return
    if (state.pendingLookIds.includes(id) && !remoteId) throw new ApiError('联网后重试删除')
    if (remoteId) await deleteRemoteLook(remoteId)
    if (epoch !== runtime.sessionEpoch) return
    runtime.looksRevision += 1
    state.savedLooks = state.savedLooks.filter((item) => item.id !== id)
    delete state.remoteLookIds[id]
    clearPendingLook(id)
    state.failedLookDeletes = state.failedLookDeletes.filter((item) => item !== id)
    if (state.currentLook.id === id) state.currentLook = cloneLook(DEFAULT_LOOK)
    if (state.publishTargetId === id) state.publishTargetId = null
    showToast(lookStatus(look) === 'published' ? '已从作品移除，社区帖子仍保留' : '已删除作品')
  } catch (error) {
    if (epoch !== runtime.sessionEpoch) return
    if (!state.failedLookDeletes.includes(id)) state.failedLookDeletes.push(id)
    showToast('删除失败，作品已保留，可以重试')
  } finally {
    if (epoch === runtime.sessionEpoch) state.deletingLookId = null
  }
}


export function addSavedLook(look: Look) {
  if (state.savedLooks.some((item) => item.id === look.id)) return
  state.savedLooks = [cloneLook(look), ...state.savedLooks]
}


export async function continueEditing(lookId: string) {
  const look = await completeLook(lookId)
  if (!look) return
  if (lookStatus(look) === 'published') {
    const copy = cloneLook(look)
    delete copy.version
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

export function markLookDraft(lookId: string) {
  const look = state.savedLooks.find((item) => item.id === lookId)
  if (look && lookStatus(look) !== 'published') look.status = 'draft'
}

export async function ensureRemoteLookId(lookId?: string): Promise<number | undefined> {
  if (!lookId) return undefined
  const cached = serverLookId(lookId)
  if (cached && !state.pendingLookIds.includes(lookId)) return cached
  return syncSavedLook(lookId)
}
