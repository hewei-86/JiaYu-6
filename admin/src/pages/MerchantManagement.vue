<template>
  <section class="salon-review" aria-labelledby="salon-review-title">
    <header class="queue-header">
      <div>
        <h2 id="salon-review-title">入驻申请</h2>
        <p v-if="loaded">共 {{ total }} 条{{ filters[status] === '全部' ? '申请' : filters[status] + '申请' }}</p>
      </div>
      <button type="button" class="ghost-button" :disabled="busy" @click="refresh">刷新队列</button>
    </header>
    <div class="queue-tools">
      <div class="status-filters" aria-label="申请状态">
        <button v-for="(label, value) in filters" :key="value" type="button"
          :aria-pressed="status === value" :disabled="busy" @click="setStatus(value)">{{ label }}</button>
      </div>
      <form class="queue-search" role="search" @submit.prevent="search">
        <input v-model="draftQuery" type="search" maxlength="100" placeholder="搜索商家名称或地区" aria-label="商家名称或地区" />
        <button type="submit" class="ghost-button" :disabled="busy">搜索</button>
      </form>
    </div>
    <p v-if="error" class="queue-error" role="alert">{{ error }}</p>
    <p v-if="feedback" class="queue-feedback" role="status">{{ feedback }}</p>

    <div class="review-layout" :class="{ 'has-selection': selected }">
      <div class="queue-list">
        <p v-if="!loaded && busy" class="queue-empty">正在加载申请…</p>
        <p v-else-if="loaded && !rows.length" class="queue-empty">
          {{ appliedQuery ? '没有找到匹配的商家' : status === 'pending' ? '当前没有待审核申请' : '暂无申请' }}
        </p>
        <ul v-else class="application-list" aria-label="商家申请">
          <li v-for="row in rows" :key="row.id">
            <button type="button" class="application-row" :class="{ selected: selected?.id === row.id }"
              :aria-current="selected?.id === row.id ? 'true' : undefined" :disabled="busy" @click="open(row.id)">
              <span class="application-name">{{ row.name }}</span>
              <span class="status-label" :data-status="row.status">{{ statuses[row.status] }}</span>
              <span class="application-area">{{ row.area }} · {{ kindLabel(row.kind) }}</span>
            </button>
          </li>
        </ul>
        <PageControls :page="page" :limit="limit" :total="total" :busy="busy" @change="changePage" />
      </div>

      <article v-if="selected" class="review-detail" aria-labelledby="merchant-name">
        <div class="detail-heading">
          <h3 id="merchant-name" ref="detailHeading" tabindex="-1">{{ selected.name }}</h3>
          <span class="status-label" :data-status="selected.status">{{ statuses[selected.status] }}</span>
        </div>
        <dl class="merchant-info">
          <div><dt>商家类型</dt><dd>{{ kindLabel(selected.kind) }}</dd></div>
          <div><dt>申请账号</dt><dd>#{{ selected.owner_id }}</dd></div>
          <div><dt>服务区域</dt><dd>{{ selected.area }}</dd></div>
          <div><dt>高德地点 ID</dt><dd>{{ selected.poi_id || '未关联' }}</dd></div>
          <div v-if="selected.specialties"><dt>擅长风格</dt><dd>{{ selected.specialties }}</dd></div>
          <div v-if="selected.price_note"><dt>参考价格</dt><dd>{{ selected.price_note }}</dd></div>
        </dl>
        <a v-if="portfolio" :href="portfolio" class="portfolio" target="_blank" rel="noopener noreferrer">
          <img v-if="!photoFailed" :src="portfolio" alt="商家提交的美甲实拍" referrerpolicy="no-referrer" @error="photoFailed = true" />
          <span>打开实拍原图 <span aria-hidden="true">↗</span></span>
        </a>
        <p v-else class="detail-muted">未提交实拍作品</p>
        <form v-if="selected.status !== 'rejected'" class="decision" @submit.prevent>
          <label for="salon-note">本次审核备注</label>
          <textarea id="salon-note" v-model="note" rows="2" maxlength="200" placeholder="驳回或停用时，请填写原因" />
          <div class="decision-actions">
            <button v-if="selected.status === 'pending' || selected.status === 'disabled'" type="button" class="primary-button"
              :disabled="busy" @click="review('approved')">{{ selected.status === 'disabled' ? '恢复入驻' : '通过申请' }}</button>
            <button v-if="selected.status === 'pending'" type="button" class="ghost-button" :disabled="busy"
              @click="review('rejected')">驳回</button>
            <button v-if="selected.status === 'approved'" type="button" class="ghost-button" :disabled="busy"
              @click="review('disabled')">停用</button>
          </div>
        </form>
        <section class="review-history">
          <h4>审核记录</h4>
          <p v-if="!history.length" class="detail-muted">{{ selected.review_note || '暂无审核记录' }}</p>
          <ol v-else>
            <li v-for="entry in history" :key="entry.id">
              <strong>{{ statuses[entry.status] || '状态变更' }}</strong>
              <span>{{ entry.admin_name || '管理员' }} · {{ formatDate(entry.created_at) }}</span>
              <p v-if="entry.note">{{ entry.note }}</p>
            </li>
          </ol>
        </section>
      </article>
      <div v-else-if="rows.length" class="no-selection">选择一条申请查看入驻资料和审核记录</div>
    </div>
  </section>
</template>

<script setup>
import { computed, nextTick, onMounted, ref } from 'vue'
import { request, reviewImage } from '../api'
import PageControls from '../components/PageControls.vue'

const statuses = { pending: '待审核', approved: '已入驻', rejected: '已驳回', disabled: '已停用' }
const filters = { pending: '待审核', approved: '已入驻', rejected: '已驳回', disabled: '已停用', '': '全部' }
const status = ref('pending')
const draftQuery = ref('')
const appliedQuery = ref('')
const rows = ref([])
const page = ref(1)
const total = ref(0)
const limit = 20
const selected = ref(null)
const history = ref([])
const note = ref('')
const busy = ref(false)
const loaded = ref(false)
const error = ref('')
const feedback = ref('')
const detailHeading = ref(null)
const photoFailed = ref(false)
const portfolio = computed(() => reviewImage(selected.value?.portfolio_url))
const dateFormat = new Intl.DateTimeFormat('zh-CN', { dateStyle: 'short', timeStyle: 'short', timeZone: 'Asia/Shanghai' })
const kindLabel = kind => kind === 'store' ? '门店' : '独立美甲师'
const formatDate = value => value ? dateFormat.format(new Date(value)) : '时间未记录'
const endpoint = '/admin/salon-merchants'

async function run(action) {
  if (busy.value) return
  busy.value = true
  error.value = ''
  try {
    await action()
  } catch (err) {
    error.value = err.message || '操作失败，请刷新后重试'
  } finally {
    busy.value = false
  }
}

async function load(target = page.value) {
  const params = new URLSearchParams({ limit, offset: (target - 1) * limit })
  if (status.value) params.set('status', status.value)
  if (appliedQuery.value) params.set('q', appliedQuery.value)
  const data = await request(`${endpoint}?${params}`)
  const lastPage = Math.max(1, Math.ceil(data.total / limit))
  if (target > lastPage) return load(lastPage)
  rows.value = data.merchants
  total.value = data.total
  page.value = target
  loaded.value = true
}

async function loadDetail(id) {
  const data = await request(`${endpoint}/${id}`)
  selected.value = data.merchant
  history.value = data.history
  note.value = ''
  photoFailed.value = false
  await nextTick()
  detailHeading.value?.focus()
}

function open(id) {
  feedback.value = ''
  return run(() => loadDetail(id))
}

function changePage(target) {
  selected.value = null
  feedback.value = ''
  return run(() => load(target))
}

function setStatus(value) {
  if (status.value === value) return
  status.value = value
  changePage(1)
}

function search() {
  appliedQuery.value = draftQuery.value.trim()
  changePage(1)
}

function refresh() {
  const id = selected.value?.id
  return run(async () => {
    await load()
    if (id && rows.value.some(row => row.id === id)) await loadDetail(id)
    else selected.value = null
  })
}

function review(nextStatus) {
  const row = selected.value
  const reason = note.value.trim()
  if (nextStatus !== 'approved' && !reason) {
    error.value = '请填写驳回或停用的原因'
    return
  }
  const position = rows.value.findIndex(item => item.id === row.id)
  return run(async () => {
    await request(`${endpoint}/${row.id}/review`, {
      method: 'POST', body: { status: nextStatus, note: reason },
    })
    feedback.value = `${row.name} · ${statuses[nextStatus]}`
    selected.value = null
    await load()
    const next = status.value === 'pending' ? rows.value[Math.min(position, rows.value.length - 1)] :
      rows.value.find(item => item.id === row.id)
    if (next) await loadDetail(next.id)
  })
}

onMounted(refresh)
</script>

<style scoped>
.salon-review { display: grid; gap: 12px; }
.queue-header, .queue-tools, .detail-heading { display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; }
h2, h3, h4, p, dl, dd, ul, ol { margin: 0; }
.queue-header h2, .detail-heading h3 { font-size: 20px; overflow-wrap: anywhere; }
.queue-header p, .detail-muted, dt, .application-area { color: #755a49; font-size: 13px; }
.queue-header p { margin-top: 4px; }
.status-filters, .queue-search, .decision-actions { display: flex; gap: 6px; flex-wrap: wrap; }
.status-filters button, .queue-search input, textarea { border: 1px solid var(--line); border-radius: 8px; padding: 8px 10px; background: var(--paper); color: var(--ink); font: inherit; }
.status-filters button { cursor: pointer; }
.ghost-button, .primary-button { border: 1px solid var(--line); border-radius: 8px; padding: 8px 12px; background: var(--paper); color: var(--ink); font: inherit; cursor: pointer; }
.primary-button { background: #553a2d; color: #fff8ef; border-color: #553a2d; }
button:disabled { cursor: default; opacity: .55; }
.status-filters [aria-pressed="true"] { background: #ede0d3; border-color: #b59a83; font-weight: 650; }
.queue-search input { min-width: 0; }
.queue-error { padding: 10px 12px; background: #f7e5e4; color: #882f36; border-radius: 8px; }
.queue-feedback { padding: 10px 12px; background: #e9eee4; color: #3c5936; border-radius: 8px; }
.review-layout { display: grid; grid-template-columns: minmax(240px, .9fr) minmax(0, 1.4fr); gap: 14px; align-items: start; }
.queue-list, .review-detail, .no-selection { min-width: 0; border: 1px solid var(--line); border-radius: 12px; background: var(--paper); }
.application-list, .review-history ol { list-style: none; padding: 0; }
.application-list li + li { border-top: 1px solid var(--line); }
.application-row { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 4px 8px; width: 100%; padding: 12px 13px; border: 0; background: transparent; color: var(--ink); text-align: left; cursor: pointer; }
.application-row:hover, .application-row.selected { background: #f4e7d9; }
.application-name, dd, .review-history li { overflow-wrap: anywhere; }
.application-name { font-weight: 650; }
.application-area { grid-column: 1 / -1; }
.status-label { align-self: start; border-radius: 999px; padding: 3px 8px; background: #eee6e0; color: #604b41; font-size: 12px; white-space: nowrap; }
.status-label[data-status="pending"] { background: #f4e3c7; color: #714616; }
.status-label[data-status="approved"] { background: #e9eee4; color: #3c5936; }
.review-detail, .queue-empty, .no-selection { padding: 16px; }
.review-detail { display: grid; gap: 15px; }
.detail-heading h3:focus { outline: none; }
.merchant-info { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }
dd { margin-top: 3px; }
.portfolio { display: grid; justify-items: start; gap: 6px; color: #694028; }
.portfolio img { max-width: 100%; width: 260px; height: 160px; object-fit: contain; background: #f3e9de; border-radius: 8px; }
.decision { display: grid; gap: 8px; }
textarea { width: 100%; box-sizing: border-box; resize: vertical; }
.review-history { border-top: 1px solid var(--line); padding-top: 12px; }
.review-history li { display: grid; gap: 3px; padding: 7px 0; }
.review-history li span { font-size: 12px; color: #755a49; }
:deep(.list-pages) { padding: 9px; flex-wrap: wrap; }
@media (max-width: 720px) {
  .review-layout { grid-template-columns: minmax(0, 1fr); }
  .review-layout.has-selection .review-detail { grid-row: 1; }
  .no-selection { display: none; }
}
</style>
