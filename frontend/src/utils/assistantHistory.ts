import type { RemoteAssistantMessage, RemoteAssistantThreadSummary } from '../services/api'
import type { AssistantMessage, AssistantThread } from '../types'

export function mapAssistantMessage(message: RemoteAssistantMessage): AssistantMessage {
  const time = new Date(message.created_at)
  return {
    id: `remote-message-${message.id}`,
    role: message.role === 'user' ? 'user' : 'assistant',
    content: message.content,
    cards: (message.cards ?? []).map((card) => ({ postId: String(card.post_id), reason: card.reason })),
    time: Number.isNaN(time.getTime()) ? '' : time.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' }),
  }
}

export function mergeAssistantMessages(cached: AssistantMessage[], remote: AssistantMessage[]): AssistantMessage[] {
  const matched = new Set<number>()
  const messages = remote.map((message) => {
    let index = cached.findIndex((item) => item.id === message.id)
    if (index < 0) {
      index = cached.findIndex((item, i) =>
        !matched.has(i) && !item.id.startsWith('remote-message-')
        && item.role === message.role && item.content === message.content)
    }
    if (index < 0) return message
    matched.add(index)
    return { ...message, followups: cached[index].followups }
  })
  return [...messages, ...cached.filter((item, i) => !matched.has(i) && !item.id.startsWith('remote-message-'))]
}

export function mergeAssistantThreads(
  cached: AssistantThread[],
  knownRemoteIds: Record<string, number>,
  summaries: RemoteAssistantThreadSummary[],
  deletedRemoteIds: number[] = [],
) {
  const deleted = new Set(deletedRemoteIds)
  const remoteIds = Object.fromEntries(Object.entries(knownRemoteIds).filter(([, remoteId]) => !deleted.has(remoteId)))
  const cachedById = new Map(cached
    .filter((thread) => !deleted.has(knownRemoteIds[thread.id]))
    .map((thread) => [thread.id, thread]))
  const localIdByRemote = new Map(Object.entries(remoteIds).map(([id, remoteId]) => [remoteId, id]))
  const threads = summaries.filter((summary) => !deleted.has(summary.id)).map((summary): AssistantThread => {
    const id = localIdByRemote.get(summary.id) ?? `remote-${summary.id}`
    const saved = cachedById.get(id)
    remoteIds[id] = summary.id
    cachedById.delete(id)
    const updatedAt = Date.parse(summary.updated_at)
    return {
      id,
      title: (saved?.updatedAt ?? 0) > updatedAt && saved ? saved.title : summary.title,
      createdAt: Date.parse(summary.created_at),
      updatedAt: Math.max(saved?.updatedAt ?? 0, updatedAt),
      messages: saved?.messages ?? [],
      messageCount: summary.message_count,
    }
  })
  threads.push(...cachedById.values())
  threads.sort((a, b) => (b.updatedAt ?? b.createdAt) - (a.updatedAt ?? a.createdAt))
  return { threads, remoteIds }
}
