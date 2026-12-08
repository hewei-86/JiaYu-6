const test = require('node:test')
const assert = require('node:assert/strict')
const { readFileSync } = require('node:fs')
const { resolve } = require('node:path')

const source = (path) => readFileSync(resolve(__dirname, '../src', path), 'utf8')

test('profile history reads owned server jobs and opens the existing try-on screen', () => {
  const profile = source('components/views/ProfileView.vue')
  assert.match(profile, /label: '试戴记录'/)
  assert.match(profile, /await fetchAiTryonJobs\(\)/)
  assert.match(profile, /app\.resumeAiTryOn\(job\.id\)/)
  assert.match(source('pages/index/index.vue'), /:initial-job-id="s\.aiTryOnJobId"/)
})

test('the try-on screen reloads a saved job and reuses the upload request key', () => {
  const screen = source('components/views/AiTryOnSheet.vue')
  assert.match(screen, /ref<number \| null>\(props\.initialJobId \?\? null\)/)
  assert.match(screen, /await getAiTryonJob\(id\)/)
  assert.match(screen, /await retryAiTryonJob\(id\)/)
  assert.match(screen, /request_key: requestKey/)
  assert.match(screen, /saved_look_id/)
  assert.match(screen, /await saveAiTryonResult\(id\)/)
})
