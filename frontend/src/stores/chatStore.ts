import { feedback } from '../utils/storageDomains'
import { createConversation, fetchConversationMessages, fetchConversations, markConversationRead, sendChatMessage, reportIssue } from '../services/api'
import { runtime, state, showToast } from './core'

export function openMessages() {
  state.messagesOpen = true
}

export function closeMessages() {
  state.messagesOpen = false
}


export async function loadConversations(more=false) {
  const epoch = runtime.sessionEpoch
  if (state.backendStatus !== 'online') return
  try {
    const offset=more ? state.pages.chats : 0
    const result = await fetchConversations(offset)
    if (epoch!==runtime.sessionEpoch || (more && offset!==state.pages.chats)) return
    state.pages.chats=result.conversations.length===20 ? offset+20 : 0
    state.conversations = more ? [...state.conversations,...result.conversations.filter(row=>!state.conversations.some(c=>c.id===row.id))] : result.conversations
    state.conversationsUnread = result.unreadTotal
    state.conversationsLoaded = true
  } catch (error) {
    if (epoch !== runtime.sessionEpoch) return
    reportIssue('offline'); showToast(feedback.offline)
  }
}


export async function openChat(peerId: number) {
  const epoch = runtime.sessionEpoch
  const selection = ++runtime.chatSelection
  if (state.backendStatus !== 'online') {
    showToast('消息功能需要连接云端后使用')
    return
  }
  try {
    const conversation = await createConversation(peerId)
    if (epoch !== runtime.sessionEpoch || selection !== runtime.chatSelection) return
    state.activeConversationId = conversation.id
    state.chatPeer = conversation.peer
    state.chatMessages = []
    state.chatOpen = true
    const throughId = await loadMessages(conversation.id, 0)
    if (epoch !== runtime.sessionEpoch || selection !== runtime.chatSelection || state.activeConversationId !== conversation.id) return
    if (throughId) await markChatRead(conversation.id, throughId)
  } catch (error) {
    if (epoch !== runtime.sessionEpoch) return
    if (selection !== runtime.chatSelection) return
    state.chatLoading = false
    console.warn('Unable to open conversation.', error)
    showToast('会话打开失败')
  }
}

export async function loadMessages(conversationId: number, afterId = 0) {
  const epoch = runtime.sessionEpoch
  const selection = runtime.chatSelection
  const isCurrent = () => epoch === runtime.sessionEpoch && selection === runtime.chatSelection && state.activeConversationId === conversationId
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
    if (epoch !== runtime.sessionEpoch) return
    if (isCurrent()) { reportIssue('offline'); showToast('消息加载失败，请重新打开会话') }
  } finally {
    if (isCurrent()) state.chatLoading = false
  }
}

export async function markChatRead(conversationId: number, throughId: number) {
  const epoch = runtime.sessionEpoch
  const selection = runtime.chatSelection
  if (state.activeConversationId !== conversationId) return
  try {
    const remaining = await markConversationRead(conversationId, throughId)
    if (epoch !== runtime.sessionEpoch || selection !== runtime.chatSelection) return
    const item = state.conversations.find((conversation) => conversation.id === conversationId)
    if (item) {
      state.conversationsUnread = Math.max(0, state.conversationsUnread - item.unreadCount + remaining)
      item.unreadCount = remaining
    }
  } catch (error) {
    if (epoch !== runtime.sessionEpoch) return
    reportIssue('offline')
  }
}

export async function sendMessage(payload: { content?: string; kind?: 'text' | 'post'; postId?: number }) {
  const epoch = runtime.sessionEpoch
  const conversationId = state.activeConversationId
  if (!conversationId) return
  const content = (payload.content || '').trim()
  if ((payload.kind ?? 'text') === 'text' && !content) return
  try {
    const message = await sendChatMessage(conversationId, { ...payload, content })
    if (epoch !== runtime.sessionEpoch) return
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
    if (epoch !== runtime.sessionEpoch) return
    console.warn('Unable to send message.', error)
    showToast('消息发送失败')
  }
}

export function closeChat() {
  runtime.chatSelection++
  state.chatLoading = false
  state.chatOpen = false
  state.activeConversationId = null
  state.chatPeer = null
  state.chatMessages = []
  void loadConversations()
}

export function pollChat() {
  if (!state.chatOpen || state.chatLoading || !state.activeConversationId) return
  const epoch = runtime.sessionEpoch
  const conversationId = state.activeConversationId
  const lastId = state.chatMessages[state.chatMessages.length - 1]?.id ?? 0
  void (async () => {
    const throughId = await loadMessages(conversationId, lastId)
    if (throughId && epoch === runtime.sessionEpoch && state.activeConversationId === conversationId) {
      await markChatRead(conversationId, throughId)
    }
  })()
}
