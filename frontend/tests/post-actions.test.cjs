const test = require('node:test')
const { match } = require('node:assert/strict')
const { readFileSync } = require('node:fs')
const { resolve } = require('node:path')

const source = (name) => readFileSync(resolve(__dirname, '../src', name), 'utf8')

test('post detail stays mounted but hidden while AI try-on is active', () => {
  match(source('pages/index/index.vue'), /<PostDetailView v-if="s\.postDetailId" v-show="!s\.aiTryOnOpen"\s*\/>/)
})

test('community uses distinct try-on and creation buttons with tap feedback', () => {
  const detail = source('components/views/PostDetailView.vue')
  match(detail, /<button class="tryon-button" hover-class="post-action-pressed" @tap="app\.openPostTryOn\(post, activeImage\)">/)
  match(detail, /<button class="same-style-button" hover-class="post-action-pressed" @tap="tryOnLook">/)
  match(detail, /hasRecipe \? '创作同款' : '用原图做参考'/)
})
