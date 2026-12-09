const { test } = require('node:test')
const { equal } = require('node:assert/strict')
const { resolvePostMediaUrl } = require('../src/utils/postMediaUrl.ts')

test('post media uses the backend origin on mini-program and the current origin on same-origin H5', () => {
  equal(resolvePostMediaUrl('/media/posts/a.jpg', 'http://127.0.0.1:8000/api/v1'), 'http://127.0.0.1:8000/media/posts/a.jpg')
  equal(resolvePostMediaUrl('/media/posts/a.jpg', '/api/v1'), '/media/posts/a.jpg')
})

test('legacy loopback URLs follow the current API while bundled and external images keep their original addresses', () => {
  const api = 'https://api.example.com/api/v1'
  equal(resolvePostMediaUrl('http://localhost:8000/media/posts/a.jpg', api), 'https://api.example.com/media/posts/a.jpg')
  equal(resolvePostMediaUrl('http://api.example.com/media/posts/a.jpg', api), 'https://api.example.com/media/posts/a.jpg')
  equal(resolvePostMediaUrl('/static/community/a.jpg', api), '/static/community/a.jpg')
  equal(resolvePostMediaUrl('https://images.example.org/media/a.jpg', api), 'https://images.example.org/media/a.jpg')
  equal(resolvePostMediaUrl(null, api), undefined)
})
