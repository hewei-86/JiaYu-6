import type { ChatMessage, ConversationSummary } from '../types'
import { apiRequest } from '../infrastructure/request'
import type { RemoteAuthor } from './contracts'

export interface RemoteConversation {
  id: number
  peer: RemoteAuthor | null
  last_message: string
  last_message_at: string
  unread_count: number
}

export interface RemoteChatMessage {
  id: number
  conversation_id: number
  sender_id: number
  kind: 'text' | 'post'
  content: string
  post: { id: number; title: string; cover_url?: string | null; images?: string[]; look_id?: number } | null
  mine: boolean
  created_at: string
}

export function mapRemoteConversation(raw: RemoteConversation): ConversationSummary {
  return {
    id: raw.id,
    peer: raw.peer
      ? {
          id: raw.peer.id,
          name: raw.peer.nickname,
          handle: raw.peer.handle,
          initial: raw.peer.initial,
          tone: raw.peer.tone,
          bio: raw.peer.bio,
        }
      : null,
    lastMessage: raw.last_message || '',
    lastMessageAt: raw.last_message_at,
    unreadCount: raw.unread_count || 0,
  }
}

export function mapRemoteChatMessage(raw: RemoteChatMessage): ChatMessage {
  return {
    id: raw.id,
    conversationId: raw.conversation_id,
    mine: Boolean(raw.mine),
    kind: raw.kind,
    content: raw.content,
    post: raw.post
      ? {
          id: raw.post.id,
          title: raw.post.title,
          coverUrl: raw.post.cover_url || undefined,
          images: raw.post.images?.length ? raw.post.images : raw.post.cover_url ? [raw.post.cover_url] : [],
          lookId: raw.post.look_id,
        }
      : null,
    createdAt: raw.created_at,
  }
}

export async function fetchConversations(offset=0): Promise<{ conversations: ConversationSummary[]; unreadTotal: number }> {
  const raw = await apiRequest<{ conversations: RemoteConversation[]; unread_total: number }>(`/conversations?offset=${offset}`)
  return {
    conversations: (raw.conversations || []).map(mapRemoteConversation),
    unreadTotal: raw.unread_total || 0,
  }
}

export async function createConversation(peerId: number): Promise<ConversationSummary> {
  const raw = await apiRequest<RemoteConversation>('/conversations', {
    method: 'POST',
    data: { peer_id: peerId },
  })
  return mapRemoteConversation(raw)
}

export async function fetchConversationMessages(
  conversationId: number,
  afterId = 0,
): Promise<{ messages: ChatMessage[]; conversation: ConversationSummary }> {
  const raw = await apiRequest<{ messages: RemoteChatMessage[]; conversation: RemoteConversation }>(
    `/conversations/${conversationId}/messages${afterId ? `?after_id=${afterId}` : ''}`,
  )
  return {
    messages: (raw.messages || []).map(mapRemoteChatMessage),
    conversation: mapRemoteConversation(raw.conversation),
  }
}

export async function sendChatMessage(
  conversationId: number,
  payload: { content?: string; kind?: 'text' | 'post'; postId?: number },
): Promise<ChatMessage> {
  const raw = await apiRequest<RemoteChatMessage>(`/conversations/${conversationId}/messages`, {
    method: 'POST',
    data: { content: payload.content || '', kind: payload.kind || 'text', post_id: payload.postId ?? null },
  })
  return mapRemoteChatMessage(raw)
}

export async function markConversationRead(conversationId: number, throughId: number): Promise<number> {
  const result = await apiRequest<{ remaining?: number }>(
    `/conversations/${conversationId}/read?through_id=${throughId}`, { method: 'POST', data: {} },
  )
  return result.remaining ?? 0
}
