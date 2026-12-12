<template>
  <div v-if="!admin" class="login-page">
    <div class="login-art">
      <div class="login-orb orb-a"></div>
      <div class="login-orb orb-b"></div>
      <div class="login-brand">
        <div class="serif login-brand-cn">甲语</div>
        <div class="mono login-brand-en">NAILTALE</div>
      </div>
      <div class="login-art-content">
        <div class="login-kicker"><span></span> NAIL ATELIER · ADMIN</div>
        <h1 class="serif">把每一份<br /><em>灵感，安放好。</em></h1>
        <p>用户、社区、颜色与 AI 内容的运营后台。<br />只做维护，不碰用户的私人素材。</p>
      </div>
      <div class="login-nails">
        <div class="login-nail nail-a"></div>
        <div class="login-nail nail-b"></div>
        <div class="login-nail nail-c"></div>
      </div>
      <div class="login-art-footer">
        <span>PRIVATE ADMINISTRATION</span>
        <span>2026 / 01</span>
      </div>
    </div>

    <div class="login-panel">
      <div class="login-card">
        <div class="login-card-kicker mono">NAILTALE</div>
        <h2 class="serif">登录甲语管理后台</h2>
        <p class="login-copy">使用超级管理员账号进入甲语运营后台。</p>
        <form class="login-form" @submit.prevent="submitLogin">
          <label class="field-label" for="admin-username">管理员账号</label>
          <input id="admin-username" v-model="loginForm.username" class="text-input" autocomplete="username" />
          <label class="field-label" for="admin-password">密码</label>
          <input
            id="admin-password"
            v-model="loginForm.password"
            class="text-input"
            type="password"
            autocomplete="current-password"
          />
          <div v-if="loginError" class="form-error" role="alert">{{ loginError }}</div>
          <button class="primary-button login-button" type="submit" :disabled="loggingIn">
            {{ loggingIn ? '正在进入…' : '进入管理后台' }}
          </button>
        </form>
        <div v-if="isDev" class="dev-hint">
          <span class="hint-dot"></span>
          请使用本地配置的管理员密码。
        </div>
      </div>
    </div>
  </div>

  <div v-else class="admin-shell">
    <aside class="sidebar">
      <button class="sidebar-brand" type="button" @click="switchView('overview')">
        <div class="brand-mark">甲语</div>
        <div class="brand-sub mono">NAILTALE / ADMIN</div>
      </button>

      <div class="sidebar-section-label">WORKSPACE</div>
      <nav class="sidebar-nav" aria-label="管理后台导航">
        <button
          v-for="item in navItems"
          :key="item.id"
          class="nav-button"
          :class="{ active: activeView === item.id }"
          :aria-current="activeView === item.id ? 'page' : undefined"
          @click="switchView(item.id)"
        >
          <span class="nav-icon" :class="`nav-icon-${item.id}`">{{ item.icon }}</span>
          <span class="nav-label">{{ item.label }}</span>
          <span v-if="item.id === 'community' && overview?.stats.pending_reports" class="nav-badge">
            {{ overview.stats.pending_reports }}
          </span>
        </button>
      </nav>

      <div class="sidebar-note">
        <div class="sidebar-note-dot"></div>
        <div>
          <div class="sidebar-note-title">第一版管理后台</div>
          <div class="sidebar-note-copy">单管理员 · 无角色体系<br />敏感素材默认不可见</div>
        </div>
      </div>

      <div class="sidebar-footer">
        <div class="admin-mini">
          <div class="admin-avatar">{{ admin.display_name?.[0] || '管' }}</div>
          <div class="admin-mini-copy">
            <div class="admin-mini-name">{{ admin.display_name }}</div>
            <div class="admin-mini-role">超级管理员</div>
          </div>
        </div>
        <button class="logout-button" title="退出登录" @click="logout">↗</button>
      </div>
    </aside>

    <main class="main-area">
      <header class="main-header">
        <div>
          <div class="page-kicker mono">{{ currentPage.kicker }}</div>
          <h1 class="serif page-title">{{ currentPage.title }}</h1>
        </div>
        <div class="header-actions">
          <div class="status-pill"><span class="status-dot"></span> API 已连接</div>
          <button class="ghost-button" :disabled="loading" @click="refreshCurrent">
            {{ loading ? '刷新中…' : '刷新数据' }}
          </button>
          <button class="icon-button" title="退出" @click="logout">⏻</button>
        </div>
      </header>

      <div class="content-scroll">
        <div v-if="actionError" class="page-error" role="alert">
          <strong>操作未完成</strong>
          <span>{{ actionError }}</span>
          <button aria-label="关闭错误提示" @click="actionError = ''">×</button>
        </div>

        <Dashboard v-if="activeView === 'overview'" />

        <UserManagement v-else-if="activeView === 'users'" />

        <CommunityManagement v-else-if="activeView === 'community'" />

        <ColorManagement v-else-if="activeView === 'colors'" />

        <MerchantManagement v-else-if="activeView === 'salon'" :key="salonRefresh" />
        <TryonOperations v-else-if="activeView === 'tryon'" :key="tryonUserId ?? 'all'" ref="tryonOperations" :initial-user-id="tryonUserId"
          @session-error="handleError" />
        <SystemMonitor v-else-if="activeView === 'logs'" />

        <div class="content-bottom">
          <span>甲语 NAILTALE · ADMIN CONSOLE</span>
          <span>第一版 · 单管理员</span>
        </div>
      </div>
    </main>

    <div v-if="colorModalOpen" class="modal-backdrop" @click.self="colorModalOpen = false">
      <div class="modal-card color-modal">
        <div class="modal-head">
          <div>
            <div class="panel-kicker mono">{{ editingColorId ? 'EDIT COLOR' : 'NEW COLOR' }}</div>
            <h3 class="serif">{{ editingColorId ? '编辑颜色' : '新增颜色' }}</h3>
          </div>
          <button class="icon-button" @click="colorModalOpen = false">×</button>
        </div>
        <div class="form-grid">
          <label>
            <span>色号</span>
            <input v-model="colorForm.code" :disabled="Boolean(editingColorId)" class="modal-input mono" />
          </label>
          <label>
            <span>名称</span>
            <input v-model="colorForm.name" class="modal-input" />
          </label>
          <label>
            <span>品牌</span>
            <input v-model="colorForm.brand" class="modal-input" />
          </label>
          <label>
            <span>颜色</span>
            <div class="hex-field">
              <input v-model="colorForm.hex" class="modal-input mono" />
              <input v-model="colorForm.hex" class="color-picker" type="color" />
            </div>
          </label>
          <label>
            <span>色系</span>
            <select v-model="colorForm.color_family" class="modal-input">
              <option v-for="(label, value) in colorFamilies" :key="value" :value="value">{{ label }}</option>
            </select>
          </label>
          <label>
            <span>质感</span>
            <select v-model="colorForm.finish" class="modal-input">
              <option v-for="(label, value) in finishes" :key="value" :value="value">{{ label }}</option>
            </select>
          </label>
          <label>
            <span>状态</span>
            <select v-model="colorForm.status" class="modal-input">
              <option value="active">上架</option>
              <option value="hidden">下架</option>
            </select>
          </label>
          <label>
            <span>排序</span>
            <input v-model.number="colorForm.sort_order" type="number" class="modal-input" />
          </label>
        </div>
        <div class="color-edit-preview">
          <ColorSwatch :hex="colorForm.hex" :finish="colorForm.finish" />
          <label><input v-model="colorForm.is_new" type="checkbox" /> 加入创作页「本期新色」</label>
        </div>
        <div v-if="modalError" class="form-error" role="alert">{{ modalError }}</div>
        <div class="modal-actions">
          <button class="ghost-button" @click="colorModalOpen = false">取消</button>
          <button class="primary-button" :disabled="savingColor" @click="saveColor">
            {{ savingColor ? '保存中…' : editingColorId ? '保存修改' : '创建颜色' }}
          </button>
        </div>
      </div>
    </div>

    <dialog ref="reviewDialog" class="review-dialog" aria-labelledby="review-title" @close="clearReview" @cancel="reviewSaving && $event.preventDefault()">
      <div class="modal-head">
        <h3 id="review-title" class="serif">{{ reviewHeading }}</h3>
        <button class="icon-button" aria-label="关闭详情" :disabled="reviewSaving" @click="reviewDialog.close()">×</button>
      </div>
      <p v-if="reviewError" class="form-error" role="alert">{{ reviewError }}</p>
      <p v-if="reviewLoading" role="status">正在加载详情…</p>
      <template v-if="reviewData && review.kind === 'phone'">
        <p class="revealed-user-phone mono">{{ reviewData.phone }}</p>
        <p class="cell-muted">本次查看已记入操作记录。</p>
      </template>
        <MembershipManagement v-else-if="reviewData && review.kind === 'membership'" />
      <template v-else-if="reviewData">
        <p v-if="review.kind === 'reports'" class="review-reason"><strong>举报原因</strong> {{ review.item.reason }}</p>
        <div v-if="reviewData.post">
          <h4>{{ reviewData.post.title }}</h4>
          <p class="cell-muted">{{ reviewData.post.author?.nickname }} · {{ postStatusLabel(reviewData.post.status) }}</p>
          <p class="review-caption">{{ reviewData.post.caption }}</p>
          <div v-if="reviewPhotos.length" class="review-gallery">
            <a v-for="(url, i) in reviewPhotos" :key="i" :href="url" target="_blank" rel="noopener noreferrer">
              <img :src="url" :alt="`作品原图 ${i + 1}`" />
            </a>
          </div>
        </div>
        <p v-else class="cell-muted">原帖已不可查看。</p>
        <blockquote v-if="reviewData.comment">
          <strong>被举报评论 · {{ commentStatusLabel(reviewData.comment.status) }}</strong>
          <p class="review-caption">{{ reviewData.comment.content }}</p>
        </blockquote>
        <template v-if="review.kind === 'reports'">
          <label v-if="review.item.status === 'pending'" class="review-note">处理备注
            <textarea v-model="reviewNote" class="modal-input" rows="3" maxlength="500" placeholder="填写处理依据（选填）"></textarea>
          </label>
          <p v-else-if="reviewData.note" class="review-caption"><strong>处理备注</strong> {{ reviewData.note }}</p>
          <div v-if="review.item.status === 'pending'" class="modal-actions">
            <button class="ghost-button" :disabled="reviewSaving" @click="saveReport('rejected')">驳回</button>
            <button class="ghost-button" :disabled="reviewSaving" @click="saveReport('resolved')">标记已处理</button>
            <button v-if="canHideReportTarget" class="primary-button" :disabled="reviewSaving" @click="saveReport('resolved', true)">下架内容并处理</button>
          </div>
        </template>
        <div v-else-if="['published', 'hidden'].includes(reviewData.post?.status)" class="modal-actions">
          <button class="primary-button" :disabled="reviewSaving" @click="reviewPostStatus">{{ reviewData.post.status === 'published' ? '下架作品' : '恢复作品' }}</button>
        </div>
      </template>
    </dialog>

    <div v-if="quotaModalOpen" class="modal-backdrop" @click.self="quotaModalOpen = false">
      <div class="modal-card quota-modal">
        <div class="modal-head">
          <div>
            <div class="panel-kicker mono">USER QUOTA</div>
            <h3 class="serif">调整免费试戴额度</h3>
          </div>
          <button class="icon-button" @click="quotaModalOpen = false">×</button>
        </div>
        <p class="modal-copy">为 <strong>{{ quotaUser?.nickname }}</strong> 调整剩余 AI 试戴次数。不会展示或修改该用户的私密素材。</p>
        <label class="quota-field">
          <span>剩余次数</span>
          <select v-model="quotaMode" class="modal-input" @change="quotaDraft = ''">
            <option value="set">设置余额</option><option value="add">增加次数</option><option value="subtract">扣减次数</option>
          </select>
          <input v-model.trim="quotaReason" class="modal-input" maxlength="200" placeholder="调整原因（必填）"/>
          <input v-model.number="quotaDraft" type="number" min="0" max="1000" class="modal-input" />
        </label>
        <div class="modal-actions">
          <button class="ghost-button" @click="quotaModalOpen = false">取消</button>
          <button class="primary-button" :disabled="savingQuota" @click="saveQuota">
            {{ savingQuota ? '保存中…' : '保存额度' }}
          </button>
        </div>
      </div>
    </div>

    <transition name="toast">
      <div v-if="toastMessage" class="toast-message">
        <span class="toast-dot"></span>{{ toastMessage }}
      </div>
    </transition>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { getToken, login, request, reviewImage, setToken } from './api'
import ColorSwatch from './components/ColorSwatch.vue'
import MerchantManagement from './pages/MerchantManagement.vue'
import { provide } from 'vue'
import { pageKey } from './services/context'
import { createAdminData } from './services/adminData'
import Dashboard from './pages/Dashboard.vue'
import UserManagement from './pages/UserManagement.vue'
import CommunityManagement from './pages/CommunityManagement.vue'
import ColorManagement from './pages/ColorManagement.vue'
import SystemMonitor from './pages/SystemMonitor.vue'
import MembershipManagement from './pages/MembershipManagement.vue'
import TryonOperations from './TryonOperations.vue'

const isDev = import.meta.env.DEV
const admin = ref(null)
const loggingIn = ref(false)
const loginError = ref('')
const loginForm = reactive({
  username: 'admin',
  password: '',
})

const activeView = ref('overview')
const salonRefresh = ref(0)
const tryonOperations = ref(null)
const tryonUserId = ref(null)
const loading = ref(false)
const actionError = ref('')
const toastMessage = ref('')
let toastTimer = null

const overview = ref(null)
const users = ref([])
const userQuery = ref('')
const userSearch = ref('')
const posts = ref([])
const comments = ref([])
const reports = ref([])
const communityTab = ref('posts')
const reportStatus = ref('pending')
const colors = ref([])
const logs = ref([])
const lists = { users, posts, comments, reports, logs }
const pages = reactive(Object.fromEntries(
  Object.keys(lists).map(key => [key, { page: 1, total: 0, limit: key === 'logs' ? 50 : 30, busy: false }]),
))
const rebuilding = ref(false)
const colorQuery = ref('')
const colorFamily = ref('')
const colorFinish = ref('')
const colorStatus = ref('')
const filteredColors = computed(() => {
  const query = colorQuery.value.trim().toLowerCase()
  return colors.value.filter(color =>
    (!query || [color.code, color.name].some(value => value.toLowerCase().includes(query))) &&
    (!colorFamily.value || color.color_family === colorFamily.value) &&
    (!colorFinish.value || color.finish === colorFinish.value) &&
    (!colorStatus.value || color.status === colorStatus.value))
})
const reviewDialog = ref(null)
const review = ref(null)
const reviewData = ref(null)
const reviewNote = ref('')
const reviewError = ref('')
const reviewLoading = ref(false)
const reviewSaving = ref(false)
let reviewRequest = 0
const reviewHeading = computed(() => ({
  membership: review.value?.item.nickname + ' · 会员与订单',
  phone: review.value?.item.nickname + ' · 手机号',
  posts: '作品详情',
  reports: '举报详情',
})[review.value?.kind] || '详情')
const reviewPhotos = computed(() => (reviewData.value?.post?.images || []).map(reviewImage).filter(Boolean))
const canHideReportTarget = computed(() => reviewData.value?.has_target &&
  (reviewData.value.comment || reviewData.value.post)?.status === 'published')

const colorModalOpen = ref(false)
const editingColorId = ref(null)
const modalError = ref('')
const savingColor = ref(false)
const colorForm = reactive({
  brand: 'NAILTALE',
  code: '',
  name: '',
  hex: '#D5BBA4',
  color_family: 'nude',
  finish: 'gloss',
  status: 'active',
  sort_order: 0,
  is_new: false,
})

const quotaModalOpen = ref(false)
const quotaUser = ref(null)
const quotaDraft = ref(0)
const quotaMode = ref('set')
const quotaReason = ref('')
const originalQuota = ref(0)
const savingQuota = ref(false)

const navItems = [
  { id: 'overview', label: '总览', icon: '◐', kicker: 'OVERVIEW', title: '运营总览' },
  { id: 'users', label: '用户', icon: '◌', kicker: 'MEMBERS', title: '用户管理' },
  { id: 'community', label: '社区审核', icon: '◫', kicker: 'COMMUNITY', title: '社区审核' },
  { id: 'colors', label: '颜色库', icon: '◍', kicker: 'GEL LIBRARY', title: '颜色库' },
  { id: 'salon', label: '商家审核', icon: '◇', kicker: 'NAIL STUDIOS', title: '商家审核' },
  { id: 'tryon', label: 'AI 试戴任务', icon: '✦', kicker: 'AI TRY-ON', title: 'AI 试戴任务' },
  { id: 'logs', label: '系统监控', icon: '✧', kicker: 'SYSTEM', title: '系统监控与操作记录' },
]

const colorFamilies = {
  nude: '裸色',
  rose: '玫瑰',
  red: '红色',
  caramel: '焦糖',
  earth: '大地',
  cool: '冷调',
  green: '绿色',
  dark: '深色',
  special: '特别',
}

const finishes = {
  gloss: '亮面',
  cat: '猫眼',
  matte: '磨砂',
  french: '法式',
  chrome: '镜面',
  pearl: '贝母',
  glitter: '碎钻',
}

const currentPage = computed(() => navItems.find((item) => item.id === activeView.value) || navItems[0])
const todayLabel = computed(() =>
  new Date().toLocaleDateString('zh-CN', { timeZone: 'Asia/Shanghai', year: 'numeric', month: 'long', day: 'numeric', weekday: 'short' }),
)
const indexPercent = computed(() => {
  if (!overview.value) return 0
  const done = overview.value.stats.index_done || 0
  const pending = overview.value.stats.index_pending || 0
  return done + pending === 0 ? 0 : Math.round((done / (done + pending)) * 100)
})
const statCards = computed(() => {
  const stats = overview.value?.stats || {}
  return [
    { key: 'users', icon: '◌', label: '注册用户', value: stats.total_users || 0, note: `今日 +${stats.new_users_today || 0}` },
    { key: 'posts', icon: '◫', label: '公开作品', value: stats.published_posts || 0, note: '社区可试戴内容' },
    { key: 'reports', icon: '◇', label: '待处理举报', value: stats.pending_reports || 0, note: '需要审核关注' },
    { key: 'generations', icon: '✦', label: '今日试戴提交 · 北京时间', value: stats.generations_today || 0,
      note: `成功 ${stats.generations_succeeded_today || 0} · 失败 ${stats.generations_failed_today || 0}` },
  ]
})

async function submitLogin() {
  loginError.value = ''
  loggingIn.value = true
  try {
    const result = await login(loginForm.username.trim(), loginForm.password)
    loginForm.password = ''
    setToken(result.access_token)
    admin.value = result.admin
    await loadOverview()
  } catch (error) {
    loginError.value = error.message || '登录失败'
  } finally {
    loggingIn.value = false
  }
}

async function restoreSession() {
  if (!getToken()) return
  try {
    admin.value = await request('/admin/me')
    await loadOverview()
  } catch {
    logout()
  }
}

function logout() {
  reviewDialog.value?.close()
  clearReview()
  setToken('')
  admin.value = null
  overview.value = null
  userQuery.value = ''
  userSearch.value = ''
  users.value = []
  tryonUserId.value = null
  activeView.value = 'overview'
}

function switchView(view, userId = null) {
  if (view === 'tryon') tryonUserId.value = userId
  activeView.value = view
  actionError.value = ''
  loadCurrent()
}

function refreshCurrent() {
  loadCurrent()
}

function openTryonJobs(userId) {
  switchView('tryon', userId)
}

function openPendingReports() {
  communityTab.value = 'reports'
  reportStatus.value = 'pending'
  pages.reports.page = 1
  switchView('community')
}

function switchCommunity(tab) {
  communityTab.value = tab
  actionError.value = ''
  loadCurrent()
}

function showToast(message) {
  toastMessage.value = message
  if (toastTimer) clearTimeout(toastTimer)
  toastTimer = setTimeout(() => {
    toastMessage.value = ''
  }, 2400)
}

async function toggleUserStatus(user) {
  try {
    const status = user.status === 'active' ? 'disabled' : 'active'
    await request(`/admin/users/${user.id}`, { method: 'PATCH', body: { status } })
    user.status = status
    showToast(status === 'active' ? '用户已恢复' : '用户已禁用')
    await loadOverview()
  } catch (error) {
    handleError(error)
  }
}

function openQuota(user) {
  quotaUser.value = user
  quotaMode.value = 'set'
  quotaReason.value = ''
  originalQuota.value = user.generation_quota
  quotaDraft.value = user.generation_quota
  quotaModalOpen.value = true
}

async function saveQuota() {
  const target = quotaUser.value
  if (!target || savingQuota.value) return
  if (!Number.isInteger(quotaDraft.value) || quotaDraft.value < (quotaMode.value === 'set' ? 0 : 1) ||
      quotaDraft.value > 1000 || !quotaReason.value) return showToast('请填写有效次数和调整原因')
  savingQuota.value = true
  try {
    const result = await request(`/admin/users/${target.id}`, {
      method: 'PATCH',
      body: { generation_quota: quotaDraft.value, operation: quotaMode.value, expected_quota: originalQuota.value, reason: quotaReason.value },
    })
    target.generation_quota = result.user.generation_quota
    if (quotaUser.value !== target) return
    quotaModalOpen.value = false
    showToast('生成额度已更新')
  } catch (error) {
    handleError(error)
  } finally {
    savingQuota.value = false
  }
}

async function toggleFeatured(post) {
  try {
    await request(`/admin/posts/${post.id}`, { method: 'PATCH', body: { featured: !post.featured } })
    post.featured = !post.featured
    showToast(post.featured ? '已设为精选' : '已取消精选')
  } catch (error) {
    handleError(error)
  }
}

async function togglePostStatus(post) {
  try {
    const next = post.status === 'published' ? 'hidden' : 'published'
    const result = await request(`/admin/posts/${post.id}`, { method: 'PATCH', body: { status: next } })
    post.status = result.status
    post.embedding_status = result.embedding_status
    showToast(next === 'published' ? '作品已恢复' : '作品已下架')
  } catch (error) {
    handleError(error)
  }
}

async function toggleCommentStatus(comment) {
  try {
    const next = comment.status === 'published' ? 'hidden' : 'published'
    await request(`/admin/comments/${comment.id}`, { method: 'PATCH', body: { status: next } })
    comment.status = next
    showToast(next === 'published' ? '评论已恢复' : '评论已隐藏')
  } catch (error) {
    handleError(error)
  }
}

function clearReview() {
  reviewRequest += 1
  review.value = null
  reviewData.value = null
  reviewLoading.value = false
  reviewSaving.value = false
  reviewError.value = ''
}

async function showReview(kind, item) {
  clearReview()
  const ticket = reviewRequest
  review.value = { kind, item }
  reviewNote.value = ''
  reviewLoading.value = true
  reviewDialog.value.showModal()
  const route = kind === 'phone' || kind === 'membership' ? `users/${item.id}/${kind}` : `${kind}/${item.id}`
  try {
    const data = await request(`/admin/${route}`, kind === 'phone' ? { method: 'POST' } : undefined)
    if (ticket === reviewRequest) reviewData.value = kind === 'posts' ? { post: data } : data
  } catch (error) {
    if (ticket === reviewRequest) showReviewError(error)
  } finally {
    if (ticket === reviewRequest) reviewLoading.value = false
  }
}

function showReviewError(error) {
  if ([401, 403].includes(error.status)) handleError(error)
  else reviewError.value = error.message || '加载失败'
}

async function saveReport(status, hideTarget = false) {
  if (reviewSaving.value) return
  const { item } = review.value
  const ticket = reviewRequest
  reviewSaving.value = true
  reviewError.value = ''
  try {
    const body = { status, hide_target: hideTarget, note: reviewNote.value }
    await request(`/admin/reports/${item.id}`, { method: 'PATCH', body })
    if (ticket !== reviewRequest) return
    reviewDialog.value.close()
    showToast(hideTarget ? '内容已下架，举报已处理' : status === 'resolved' ? '举报已处理' : '举报已驳回')
    await Promise.all([loadOverview(), loadPage('reports')])
  } catch (error) {
    if (reviewDialog.value?.open && ticket === reviewRequest) showReviewError(error)
    else if (admin.value) handleError(error)
  } finally {
    if (ticket === reviewRequest) reviewSaving.value = false
  }
}

async function reviewPostStatus() {
  if (reviewSaving.value) return
  const post = reviewData.value.post
  const ticket = reviewRequest
  const status = post.status === 'published' ? 'hidden' : 'published'
  reviewSaving.value = true
  reviewError.value = ''
  try {
    await request(`/admin/posts/${post.id}`, { method: 'PATCH', body: { status } })
    if (ticket !== reviewRequest) return
    post.status = status
    showToast(status === 'published' ? '作品已恢复' : '作品已下架')
    if (communityTab.value === 'posts') await loadPage('posts')
  } catch (error) {
    if (ticket === reviewRequest) showReviewError(error)
  } finally {
    if (ticket === reviewRequest) reviewSaving.value = false
  }
}

async function rebuildIndex() {
  rebuilding.value = true
  try {
    const result = await request('/admin/index/rebuild', { method: 'POST' })
    showToast(result.failed
      ? `索引已写入 ${result.indexed} 条，失败 ${result.failed} 条，可重建重试`
      : `索引已重建：${result.indexed} 条作品`)
    await loadOverview()
  } catch (error) {
    handleError(error)
  } finally {
    rebuilding.value = false
  }
}

function openColorModal(color = null) {
  modalError.value = ''
  editingColorId.value = color?.id || null
  Object.assign(colorForm, {
    brand: color?.brand || 'NAILTALE',
    code: color?.code || '',
    name: color?.name || '',
    hex: color?.hex || '#D5BBA4',
    color_family: color?.color_family || 'nude',
    finish: color?.finish || 'gloss',
    status: color?.status || 'active',
    sort_order: color?.sort_order || 0,
    is_new: Boolean(color?.is_new),
  })
  colorModalOpen.value = true
}

async function saveColor() {
  modalError.value = ''
  if (!colorForm.code.trim() || !colorForm.name.trim() || !/^#[0-9a-fA-F]{6}$/.test(colorForm.hex)) {
    modalError.value = '请填写有效的色号、名称和十六进制颜色。'
    return
  }
  savingColor.value = true
  try {
    if (editingColorId.value) {
      const body = {
        brand: colorForm.brand,
        name: colorForm.name,
        hex: colorForm.hex,
        color_family: colorForm.color_family,
        finish: colorForm.finish,
        status: colorForm.status,
        sort_order: Number(colorForm.sort_order) || 0,
        is_new: colorForm.is_new,
      }
      await request(`/admin/colors/${editingColorId.value}`, { method: 'PATCH', body })
    } else {
      await request('/admin/colors', {
        method: 'POST',
        body: {
          ...colorForm,
          sort_order: Number(colorForm.sort_order) || 0,
        },
      })
    }
    colorModalOpen.value = false
    showToast(editingColorId.value ? '颜色已更新' : '颜色已创建')
    await loadColors()
  } catch (error) {
    modalError.value = error.message || '保存失败'
  } finally {
    savingColor.value = false
  }
}

async function toggleColorStatus(color) {
  try {
    const status = color.status === 'active' ? 'hidden' : 'active'
    await request(`/admin/colors/${color.id}`, { method: 'PATCH', body: { status } })
    color.status = status
    showToast(status === 'active' ? '颜色已上架' : '颜色已下架')
  } catch (error) {
    handleError(error)
  }
}

function formatDate(value) {
  if (!value) return '—'
  const date = new Date(value)
  return `${date.getFullYear()}/${String(date.getMonth() + 1).padStart(2, '0')}/${String(date.getDate()).padStart(2, '0')}`
}

function formatDateTime(value) {
  if (!value) return '—'
  const date = new Date(value)
  return `${formatDate(value)} ${String(date.getHours()).padStart(2, '0')}:${String(date.getMinutes()).padStart(2, '0')}`
}

function formatTime(value) {
  if (!value) return '—'
  const date = new Date(value)
  return `${String(date.getHours()).padStart(2, '0')}:${String(date.getMinutes()).padStart(2, '0')}`
}

function userStatusLabel(value) {
  return { active: '正常', disabled: '已禁用', deleted: '已注销' }[value] || value
}

function postStatusLabel(value) {
  return { published: '已发布', hidden: '已下架', deleted: '已删除', draft: '草稿' }[value] || value
}

function commentStatusLabel(value) {
  return { published: '公开', hidden: '已隐藏', deleted: '已删除' }[value] || value
}

function reportStatusLabel(value) {
  return { pending: '待处理', resolved: '已处理', rejected: '已驳回' }[value] || value
}

function indexLabel(value) {
  return { indexed: '已索引', pending: '待索引', failed: '失败', hidden: '已移除', none: '未索引' }[value] || value
}

function actionLabel(action) {
  const map = {
    'admin.login': '登录后台',
    'user.update': '调整用户',
    'user.phone_view': '查看用户手机号',
    'post.update': '处理作品',
    'comment.update': '处理评论',
    'report.update': '处理举报',
    'salon_merchant.review': '审核商家',
    'color.create': '新增颜色',
    'color.update': '编辑颜色',
    'index.rebuild': '重建索引',
  }
  return map[action] || action
}

function familyLabel(value) {
  return colorFamilies[value] || value
}

function finishLabel(value) {
  return finishes[value] || value
}


const {loadPage,goToPage,loadCurrent,loadOverview,loadColors,handleError} = createAdminData({
  request,getToken,pages,lists,userQuery,userSearch,reportStatus,admin,loginError,logout,
  actionError,loading,activeView,communityTab,overview,colors,salonRefresh,tryonOperations
})
provide(pageKey, {
  handleError,
  actionLabel, admin, colorFamilies, colorFamily, colorFinish, colorQuery, colorStatus, colors,
  commentStatusLabel, comments, communityTab, familyLabel, filteredColors, finishLabel,
  finishes, formatDate, formatDateTime, formatTime, goToPage, indexLabel, indexPercent,
  loading, logs, openColorModal, openPendingReports, openQuota, openTryonJobs, overview, pages,
  postStatusLabel, posts, rebuildIndex, rebuilding, reportStatus, reportStatusLabel, reports,
  review, reviewData, reviewImage, showReview, statCards, switchCommunity, switchView,
  todayLabel, toggleColorStatus, toggleCommentStatus, toggleFeatured, togglePostStatus,
  toggleUserStatus, userQuery, userStatusLabel, users
})
onMounted(restoreSession)
</script>

<style src="./console.css"></style>
