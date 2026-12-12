const test = require('node:test')
const assert = require('node:assert/strict')
const fs = require('node:fs')
const ts = require('typescript')

// Exercise the real store with deferred API responses. Only the transport is replaced.
const api = { onSessionExpired() {} }
const apiPath = require.resolve('../src/services/api.ts')
require.cache[apiPath] = { exports: api, loaded: true, filename: apiPath }
const oldLoader = require.extensions['.ts']
require.extensions['.ts'] = (module, file) => {
  const { outputText } = ts.transpileModule(fs.readFileSync(file, 'utf8'), {
    compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2020 },
  })
  module._compile(outputText, file)
}
const { useAppStore } = require('../src/composables/useAppStore.ts')
if (oldLoader) require.extensions['.ts'] = oldLoader
else delete require.extensions['.ts']

test('a delayed response from an earlier conversation cannot replace the current recipient', async () => {
  const store = useAppStore()
  store.state.backendStatus = 'online'
  let releaseA, startedA
  const waiting = new Promise(resolve => { startedA = resolve })
  const reads = []
  api.createConversation = async id => ({ id, peer: { id } })
  api.markConversationRead = async id => { reads.push(id) }
  api.fetchConversationMessages = async id => {
    if (id === 1) {
      startedA()
      await new Promise(resolve => { releaseA = resolve })
    }
    return { conversation: { peer: { id } }, messages: [{ id: id * 10 }] }
  }
  const first = store.openChat(1)
  await waiting
  await store.openChat(2)
  releaseA()
  await first
  assert.equal(store.state.activeConversationId, 2)
  assert.equal(store.state.chatPeer.id, 2)
  assert.deepEqual(store.state.chatMessages.map(item => item.id), [20])
  assert.deepEqual(reads, [2])
})

test('reconnect updates an existing remote draft without creating a duplicate', async () => {
  const store = useAppStore()
  store.state.backendStatus = 'online'
  const draft = { id: 'draft-4', remoteId: 4, title: 'updated', caption: '', tags: [],
    images: [], source: 'manual', pendingSync: true }
  store.state.publishDrafts = [draft]
  const writes = []
  api.fetchPostDrafts = async () => ({ drafts: [{ ...draft, title: 'old', pendingSync: false }] })
  api.updateRemoteDraft = async (id, data) => {
    writes.push([id, data.title])
    return { ...draft, pendingSync: false }
  }
  await store.loadPublishDrafts()
  await new Promise(resolve => setImmediate(resolve))
  assert.deepEqual(writes, [[4, 'updated']])
  assert.equal(store.state.publishDrafts.length, 1)
  assert.equal(store.state.publishDrafts[0].pendingSync, false)
})
