export const domains = {
  studio:['currentLook','studioHandScale','skinTone'],
  works:['savedLooks','remoteLookIds','pendingLookIds','workbenchHistory'],
  community:['userPosts','likedPostIds','favoritePostIds','favoritePostCache','userComments'],
  assistant:['threads','activeThreadId','remoteThreadIds'],
  drafts:['publishDrafts'],
} as const
export type Domain = keyof typeof domains
export const names = Object.keys(domains) as Domain[]
export const feedback = {
  offline:'网络未连接，请联网后重试',
  cloud:'云端保存失败，请在我的作品中重试',
  ai:'AI 响应超时，正在尝试本地回答',
  image:'图片加载失败，点击重试',
  storage:'本机缓存写入失败，请清理空间后重试',
  payment:'支付状态未确认，请刷新订单后再试',
}
export function serializeDomain(state: object, domain:Domain, dragging=false) {
  if (dragging && domain==='studio') return
  const result: Record<string,unknown> = {}
  for (const key of domains[domain]) {
    const value = state[key as keyof typeof state] as unknown
    result[key] = key==='favoritePostCache' && Array.isArray(value) ? value.slice(0,50) : value
  }
  return JSON.stringify(result)
}
