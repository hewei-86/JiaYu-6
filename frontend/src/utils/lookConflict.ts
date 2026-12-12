import type { Look } from '../types'

export function conflictCopy(source: Look, id: string): Look {
  const copy: Look = JSON.parse(JSON.stringify(source))
  delete copy.version
  delete copy.publishedPostId
  return { ...copy, id, name: copy.name.slice(0, 74) + ' · 副本', status: 'draft', source: 'user' }
}

export type SaveState = 'editing'|'saving_local'|'saved_local'|'syncing_cloud'|'synced'|'offline_pending'|'sync_failed'|'local_failed'|'conflict'
export const saveLabels:Record<SaveState,string> = {
  editing:'编辑中', saving_local:'正在保存到本机', saved_local:'已保存到本机',
  syncing_cloud:'本机草稿 · 正在同步', synced:'云端作品 · 已同步',
  offline_pending:'本机草稿 · 等待联网', sync_failed:'本机草稿 · 同步失败，点此重试',
  local_failed:'本机保存失败 · 点此重试', conflict:'版本冲突 · 点此处理',
}

export function saveLocal(write:()=>boolean, online:boolean): SaveState {
  if (!write()) return 'local_failed'
  return online ? 'saved_local' : 'offline_pending'
}
