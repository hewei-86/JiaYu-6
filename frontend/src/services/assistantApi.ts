import { API_BASE, ApiError, getAuthToken, apiRequest } from '../infrastructure/request'
import type { RemoteAssistantReply, RemoteAssistantThreadSummary, RemoteAssistantThread } from './contracts'

export async function fetchRemoteAssistantThreads(cursor='', after='') {
  type Page = { threads: RemoteAssistantThreadSummary[]; deleted_thread_ids:number[]; next_cursor?:string; deleted_cursor?:string; more_deleted?:boolean }
  const load = (token:string) => apiRequest<Page>(`/assistant/threads?incremental=true${cursor ? '&cursor='+encodeURIComponent(cursor) : ''}${token ? '&deleted_after='+encodeURIComponent(token) : ''}`)
  const page = await load(after)
  let part = page
  while (part.more_deleted && part.deleted_cursor) {
    part = await load(part.deleted_cursor)
    page.deleted_thread_ids.push(...part.deleted_thread_ids)
  }
  page.deleted_cursor = part.deleted_cursor ?? after
  return page
}

export async function fetchRemoteAssistantThread(threadId: number): Promise<RemoteAssistantThread> {
  type Page = RemoteAssistantThread & { next_before_id?: number | null }
  const path = `/assistant/threads/${threadId}`
  const latest = await apiRequest<Page>(path)
  const pages = [latest.messages]
  let before = latest.next_before_id
  while (before) {
    const page = await apiRequest<Page>(`${path}?before_id=${before}`)
    pages.push(page.messages)
    before = page.next_before_id
  }
  return { ...latest, messages: pages.reverse().flat() }
}

export function deleteRemoteAssistantThread(threadId: number) {
  return apiRequest<void>(`/assistant/threads/${threadId}`, { method: 'DELETE' })
}

export async function createRemoteThread(): Promise<{ id: number; title: string }> {
  return apiRequest<{ id: number; title: string }>('/assistant/threads', { method: 'POST', data: {} })
}

export async function sendRemoteAssistantMessage(threadId: number, content: string, client_msg_id: string, preview?: (value:string)=>void): Promise<RemoteAssistantReply> {
  const token = getAuthToken()
  const send = () => apiRequest<RemoteAssistantReply>(`/assistant/threads/${threadId}/messages`, {
    method: 'POST', data: { content, client_msg_id },
  })
  // #ifdef H5
  if (preview && typeof fetch === 'function' && typeof TextDecoder !== 'undefined' && typeof AbortController !== 'undefined') {
    const controller = new AbortController()
    const timer = setTimeout(()=>controller.abort(),26000)
    try {
      const response = await fetch(API_BASE+'/assistant/threads/'+threadId+'/messages/stream', {
        method:'POST', headers:{'Content-Type':'application/json',Authorization:'Bearer '+token},
        body:JSON.stringify({content,client_msg_id}),signal:controller.signal
      })
      if (response.ok && response.body && response.headers.get('content-type')?.includes('application/x-ndjson')) {
        const reader=response.body.getReader(), decoder=new TextDecoder()
        let pending='', text=''
        while (true) {
          const part=await reader.read()
          if (part.done) break
          if (getAuthToken()!==token) throw new ApiError('登录状态已变更',401)
          pending+=decoder.decode(part.value,{stream:true})
          const lines=pending.split('\n')
          pending=lines.pop() || ''
          for (const line of lines) {
            if (!line.trim()) continue
            const event=JSON.parse(line)
            if (event.result) return event.result
            if (event.delta) { text+=event.delta; preview(text) }
          }
        }
      }
    } catch (error) {
      if (token!==getAuthToken()) throw error
      preview('')
    } finally {
      clearTimeout(timer)
      controller.abort()
    }
    if (token!==getAuthToken()) throw new ApiError('登录状态已变更',401)
  }
  // #endif
  try {
    return await send()
  } catch (error) {
    if (!(error instanceof ApiError) || (error.status !== 0 && error.status !== 409) || token !== getAuthToken()) throw error
    for (const wait of [500, 1200, 2500, 4000]) {
      await new Promise(resolve => setTimeout(resolve,wait))
      if (token !== getAuthToken()) throw error
      try { return await send() }
      catch (retry) {
        if (!(retry instanceof ApiError) || retry.status !== 409) throw retry
      }
    }
    throw error
  }
}
