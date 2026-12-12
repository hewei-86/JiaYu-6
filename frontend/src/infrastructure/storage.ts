import { names } from '../utils/storageDomains'
import { readStudioHandScale } from '../utils/studioLayout'
import type { PersistedState } from '../stores/core'

export function readPersisted(key:string): PersistedState {
  const saved:PersistedState = {}
  for (const suffix of ['', ...names.map(name=>':'+name)]) {
    try {
      const value = uni.getStorageSync(key+suffix)
      if (value) Object.assign(saved, JSON.parse(value))
    } catch {
      uni.showToast({title:'部分缓存读取失败，请联网重新同步',icon:'none'})
    }
  }
  saved.studioHandScale=readStudioHandScale(saved.studioHandScale)
  return saved
}
