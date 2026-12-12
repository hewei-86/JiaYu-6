import { feedback } from '../utils/storageDomains'
import type { AssistantMessage, AssistantThread } from '../types'
import { buildLocalAssistantReply, recentRecommendationPreferences } from '../utils/assistant'
import { mapAssistantMessage, mergeAssistantMessages, mergeAssistantThreads } from '../utils/assistantHistory'
import { createRemoteThread, deleteRemoteAssistantThread, fetchRemoteAssistantThread, fetchRemoteAssistantThreads, sendRemoteAssistantMessage, reportIssue, ApiError } from '../services/api'
import { runtime, state, allPosts, activeThread, showToast, flushDomain } from './core'

export async function loadAssistantHistory(restoreLatest = false, more=false) {
  if (state.backendStatus !== 'online' || state.assistantHistoryStatus === 'loading') return
  const epoch = runtime.sessionEpoch
  const request = ++runtime.assistantHistoryRequest
  const selection = runtime.assistantDetailRequest
  state.assistantHistoryStatus = 'loading'
  try {
    const result = await fetchRemoteAssistantThreads(more ? state.pages.threads : '', state.pages.deleted)
    if (epoch !== runtime.sessionEpoch || request !== runtime.assistantHistoryRequest) return
    state.pages.threads=result.next_cursor || ''
    state.pages.deleted=result.deleted_cursor || state.pages.deleted
    const { threads, remoteIds } = mergeAssistantThreads(
      state.threads, state.remoteThreadIds, result.threads, result.deleted_thread_ids,
    )
    state.threads = threads
    state.remoteThreadIds = remoteIds
    state.assistantHistoryStatus = 'ready'
    if (state.activeThreadId && !threads.some((thread) => thread.id === state.activeThreadId)) {
      newAssistantThread()
    }
    flushDomain('assistant')
    if (restoreLatest && selection === runtime.assistantDetailRequest && !state.activeThreadId && threads.length) {
      void openAssistantThread(threads[0].id)
    }
  } catch {
    if (epoch === runtime.sessionEpoch && request === runtime.assistantHistoryRequest) state.assistantHistoryStatus = 'error'
  }
}

export async function openAssistantThread(threadId: string) {
  if (state.deletingAssistantThreadId === threadId) return
  const request = ++runtime.assistantDetailRequest
  const epoch = runtime.sessionEpoch
  state.activeThreadId = threadId
  const remoteId = state.remoteThreadIds[threadId]
  const shouldLoad = remoteId && state.backendStatus === 'online' && state.assistantSendingThreadId !== threadId
  state.assistantDetailStatus = shouldLoad ? 'loading' : 'idle'
  flushDomain('assistant')
  if (!shouldLoad) return
  try {
    const detail = await fetchRemoteAssistantThread(remoteId)
    if (epoch !== runtime.sessionEpoch || request !== runtime.assistantDetailRequest) return
    const thread = state.threads.find((item) => item.id === threadId)
    if (thread) {
      thread.title = detail.title
      thread.messages = mergeAssistantMessages(thread.messages, detail.messages.map(mapAssistantMessage))
      thread.messageCount = thread.messages.length
      flushDomain('assistant')
    }
    state.assistantDetailStatus = 'ready'
  } catch (error) {
    if (epoch !== runtime.sessionEpoch || request !== runtime.assistantDetailRequest) return
    if (error instanceof ApiError && error.status === 404) {
      removeAssistantThread(threadId)
      showToast('这条对话已不存在')
    } else {
      state.assistantDetailStatus = 'error'
    }
  }
}

export function createThread(title: string): AssistantThread {
  const thread: AssistantThread = {
    id: `thread-${Date.now()}`,
    title: title.slice(0, 16) || '新的对话',
    messages: [],
    createdAt: Date.now(),
  }
  state.threads = [thread, ...state.threads]
  state.activeThreadId = thread.id
  return state.threads[0]
}

export function newAssistantThread() {
  runtime.assistantDetailRequest += 1
  state.activeThreadId = null
  state.assistantDetailStatus = 'idle'
  flushDomain('assistant')
}

export function removeAssistantThread(threadId: string) {
  state.threads = state.threads.filter((thread) => thread.id !== threadId)
  delete state.remoteThreadIds[threadId]
  // A list request started before deletion may still contain this conversation.
  if (state.assistantHistoryStatus === 'loading') {
    runtime.assistantHistoryRequest += 1
    state.assistantHistoryStatus = 'idle'
    void loadAssistantHistory()
  }
  if (state.activeThreadId === threadId) newAssistantThread()
  else flushDomain('assistant')
}

export async function deleteAssistantThread(threadId: string) {
  if (state.deletingAssistantThreadId || !state.threads.some((thread) => thread.id === threadId)) return
  if (state.assistantSendingThreadId === threadId) {
    showToast('请等这一轮回复结束再删除')
    return
  }
  const remoteId = state.remoteThreadIds[threadId]
  if (remoteId && state.backendStatus !== 'online') {
    showToast('联网后才能删除已同步的对话')
    return
  }
  const epoch = runtime.sessionEpoch
  state.deletingAssistantThreadId = threadId
  try {
    if (remoteId) await deleteRemoteAssistantThread(remoteId)
    if (epoch !== runtime.sessionEpoch) return
    removeAssistantThread(threadId)
    showToast('对话已删除')
  } catch {
    if (epoch === runtime.sessionEpoch) showToast('删除失败，请重试')
  } finally {
    if (epoch === runtime.sessionEpoch) state.deletingAssistantThreadId = null
  }
}

export async function sendAssistantMessage(raw: string) {
  const epoch = runtime.sessionEpoch
  const text = raw.trim()
  if (!text || state.aiTyping || (state.activeThreadId && state.deletingAssistantThreadId === state.activeThreadId)
    || state.assistantDetailStatus === 'loading'
    || (state.assistantDetailStatus === 'error' && !activeThread.value?.messages.length)) return
  const thread = activeThread.value ?? createThread(text)
  const userMessage: AssistantMessage = {
    id: `msg-${Date.now()}-${Math.random().toString(36).slice(2)}`,
    role: 'user',
    content: text,
    time: '刚刚',
  }
  thread.messages.push(userMessage)
  state.assistantPreview = ''
  state.aiTyping = true
  state.assistantSendingThreadId = thread.id
  flushDomain('assistant')

  const capturedThreadId = thread.id
  const previousMessages = thread.messages.slice(0, -1)
  const recentAssistantReplies = previousMessages.filter((message) => message.role === 'assistant').reverse()
  const lastCardIds = recentAssistantReplies.find((message) => message.cards?.length)?.cards?.map((card) => card.postId) ?? []
  const previousIds = previousMessages.flatMap((message) => message.cards?.map((card) => card.postId) ?? [])
  const previousPreferences = recentRecommendationPreferences(previousMessages.slice(-10)
    .filter((message) => message.role === 'user')
    .map((message) => message.content))
  const followups = text.includes('黄皮') || text.includes('显白')
    ? ['再深一点', '不要太红', '换一批']
    : text.includes('通勤')
      ? ['更日常一点', '想要显手长', '换一批']
      : ['再温柔一点', '想更显白', '换一批']

  if (state.backendStatus === 'online') {
    try {
      await new Promise((resolve) => setTimeout(resolve, 450))
      if (epoch !== runtime.sessionEpoch) return
      let remoteThreadId = state.remoteThreadIds[capturedThreadId]
      if (!remoteThreadId) {
        const remoteThread = await createRemoteThread()
        if (epoch !== runtime.sessionEpoch) return
        remoteThreadId = remoteThread.id
        state.remoteThreadIds = {
          ...state.remoteThreadIds,
          [capturedThreadId]: remoteThreadId,
        }
      }
      const result = await sendRemoteAssistantMessage(remoteThreadId, text, userMessage.id, value => {
        if (epoch===runtime.sessionEpoch && state.assistantSendingThreadId===capturedThreadId) state.assistantPreview=value
      })
      if (epoch !== runtime.sessionEpoch) return
      const target = state.threads.find((item) => item.id === capturedThreadId)
      if (target) {
        const index = target.messages.findIndex((message) => message.id === userMessage.id)
        if (index >= 0) target.messages.splice(index, 1, mapAssistantMessage(result.user_message))
        const answer = mapAssistantMessage(result.assistant_message)
        target.messages.push({ ...answer, followups: answer.cards?.length ? followups : undefined })
        target.title = result.title
        target.updatedAt = Date.now()
        target.messageCount = target.messages.length
        state.threads = [target, ...state.threads.filter((item) => item.id !== capturedThreadId)]
        flushDomain('assistant')
      }
      state.assistantSendingThreadId = null
      state.aiTyping = false
      return
    } catch (error) {
      if (epoch !== runtime.sessionEpoch) return
      state.assistantPreview = ''
      reportIssue('ai'); showToast(feedback.ai)
    }
  }

  setTimeout(() => {
    if (epoch !== runtime.sessionEpoch) return
    const target = state.threads.find((item) => item.id === capturedThreadId)
    if (!target) {
      state.assistantSendingThreadId = null
      state.aiTyping = false
      return
    }
    const reply = buildLocalAssistantReply(
      text,
      allPosts.value,
      previousIds,
      previousPreferences,
      lastCardIds,
      Boolean(recentAssistantReplies[0]?.cards?.length),
    )
    const assistantMessage: AssistantMessage = {
      id: `msg-${Date.now()}-ai`,
      role: 'assistant',
      content: reply.content,
      cards: reply.cards,
      followups: reply.followups,
      time: '刚刚',
    }
    target.messages.push(assistantMessage)
    target.updatedAt = Date.now()
    target.messageCount = target.messages.length
    state.threads = [target, ...state.threads.filter((item) => item.id !== capturedThreadId)]
    state.assistantSendingThreadId = null
    state.aiTyping = false
    flushDomain('assistant')
  }, 900)
}
