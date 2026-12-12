const { test } = require('node:test')
const assert = require('node:assert/strict')
const { resolve } = require('node:path')
const { buildSync } = require('esbuild')

function makeStore(request) {
  const bundle = buildSync({
    entryPoints: [resolve(__dirname, '../src/composables/useAppStore.ts')],
    bundle: true, write: false, platform: 'node', format: 'cjs', external: ['vue'],
    define: { 'import.meta.env': '{}' },
  }).outputFiles[0].text
  const mod = { exports: {} }
  const uni = { getStorageSync: () => '', request }
  new Function('module', 'exports', 'require', 'uni', bundle)(mod, mod.exports, require, uni)
  const app = mod.exports.useAppStore()
  app.state.backendStatus = 'online'
  return app
}

function favorite(id) {
  return { id, title: 'Post ' + id, caption: '', tags: [], author: { id: 1 },
    look: { id, name: 'Design' }, like_count: 10, liked: false, favorited: true }
}

test('favorites survive a partial feed and reconcile cross-device deletions across pages', async () => {
  const requests = []
  const pages = [{ posts: [favorite(5)], next_cursor: 9 }, { posts: [favorite(3)], next_cursor: null }]
  const app = makeStore(({ url, success }) => {
    requests.push(url)
    success({ statusCode: 200, data: pages.shift() })
  })
  app.state.favoritePostIds = ['xhs-06', '8']
  await app.loadFavoritePosts()
  assert.equal(requests.length, 1)
  assert.equal(app.isFavorite('8'), true)
  assert.deepEqual(app.state.favoritePostCache.map((post) => post.id), ['5'])
  await app.loadFavoritePosts(true)
  assert.match(requests[1], /before=9$/)
  assert.deepEqual([...app.state.favoritePostIds].sort(), ['3', '5', 'xhs-06'])
  assert.equal(app.getPost('3').title, 'Post 3')
  assert.equal(app.state.remotePosts.length, 0)
  pages.push({ posts: [favorite(3)], next_cursor: null })
  await app.loadFavoritePosts()
  assert.deepEqual([...app.state.favoritePostIds].sort(), ['3', 'xhs-06'])
})

test('duplicate taps issue one state-setting request and optimistic likes add one', async () => {
  const requests = []
  const app = makeStore((request) => requests.push(request))
  app.state.remotePosts = [{ id: '7', likes: 10 }]
  const first = app.likePost('7')
  await app.likePost('7')
  assert.equal(requests.length, 1)
  assert.match(requests[0].url, /like\?active=true$/)
  assert.equal(app.getPost('7').likes + Number(app.isLiked('7')), 11)
  requests[0].success({ statusCode: 200, data: { liked: true, like_count: 12 } })
  await first
  assert.equal(app.getPost('7').likes + Number(app.isLiked('7')), 12)
})
