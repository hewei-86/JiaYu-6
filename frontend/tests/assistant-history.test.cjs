const { test } = require('node:test')
const { deepEqual, equal } = require('node:assert/strict')
const { mapAssistantMessage, mergeAssistantMessages, mergeAssistantThreads } = require('../src/utils/assistantHistory.ts')

const created = '2026-12-09T10:00:00Z'
const summary = { id: 5, title: '通勤美甲', message_count: 2, created_at: created, updated_at: created }
const cloudMessage = {
  id: 12, role: 'assistant', content: '这款适合通勤', created_at: created,
  cards: [{ post_id: 37, reason: '低饱和' }], sources: [37],
}

test('history reuses earlier local thread IDs and adds threads from other devices', () => {
  const legacy = { id: 'thread-1', title: '旧标题', messages: [], createdAt: 1 }
  const local = { id: 'thread-2', title: '本地对话', messages: [], createdAt: 2 }
  const result = mergeAssistantThreads([legacy, local], { 'thread-1': 5 }, [summary, { ...summary, id: 6 }])
  deepEqual(result.threads.map(({ id }) => id), ['thread-1', 'remote-6', 'thread-2'])
  equal(result.threads[0].messageCount, 2)
  deepEqual(result.remoteIds, { 'thread-1': 5, 'remote-6': 6 })
})

test('history restores recommendation cards and keeps unmatched cached messages', () => {
  const remote = mapAssistantMessage(cloudMessage)
  const cached = { id: 'msg-1-ai', role: 'assistant', content: cloudMessage.content, time: '刚刚', followups: ['换一批'] }
  const local = { id: 'msg-2', role: 'user', content: '再推荐一个', time: '刚刚' }
  const result = mergeAssistantMessages([cached, local], [remote])
  deepEqual(result, [{ ...remote, followups: ['换一批'] }, local])
  deepEqual(remote.cards, [{ postId: '37', reason: '低饱和' }])
})

test('deletions from another device remove matching cached history without dropping older or local threads', () => {
  const thread = (id) => ({ id, title: id, messages: [], createdAt: 1 })
  const result = mergeAssistantThreads(
    [thread('thread-1'), thread('remote-6'), thread('local')],
    { 'thread-1': 5, 'remote-6': 6 },
    [],
    [5],
  )
  deepEqual(result.threads.map(({ id }) => id), ['remote-6', 'local'])
  deepEqual(result.remoteIds, { 'remote-6': 6 })
})
