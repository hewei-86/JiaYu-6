<template>
  <view class="profile-frame">
  <scroll-view scroll-y class="screen-scroll profile-scroll" :show-scrollbar="false">
    <view class="profile-page">
      <view class="profile-topbar">
        <text class="profile-heading">我的</text>
        <button class="topbar-action" @tap="settings = 'menu'">设置</button>
      </view>

      <view class="profile-card" :class="{ 'member-profile': activeMembership }">
        <view class="profile-card-orb orb-one"></view>
        <view class="profile-card-orb orb-two"></view>
        <view class="profile-card-top">
          <view class="large-avatar">
            <image v-if="app.user.avatarUrl" :src="app.user.avatarUrl" mode="aspectFill" />
            <text v-else>{{ app.user.initial }}</text>
          </view>
          <view class="profile-identity">
            <view class="profile-name-row">
              <text class="profile-name">{{ app.user.name }}</text>
              <text v-if="activeMembership" class="member-badge">{{ memberLabel }}</text>
            </view>
            <text class="profile-handle">{{ app.user.handle }}</text>
          </view>
          <button class="edit-button" @tap="settings = 'edit'">编辑资料</button>
        </view>
        <text v-if="app.user.bio" class="profile-bio">{{ app.user.bio }}</text>
        <view class="profile-stats">
          <view class="stat-item">
            <text class="stat-number">{{ savedLooks.length }}</text>
            <text class="stat-label">作品</text>
          </view>
          <view class="stat-divider"></view>
          <view class="stat-item">
            <text class="stat-number">{{ s.myFollowingCount }}</text>
            <text class="stat-label">关注</text>
          </view>
          <view class="stat-divider"></view>
          <view class="stat-item">
            <text class="stat-number">{{ s.myFollowerCount }}</text>
            <text class="stat-label">粉丝</text>
          </view>
        </view>
      </view>

      <view class="profile-shortcuts">
        <button class="profile-shortcut messages-entry" @tap="app.openMessages">
          <view class="shortcut-icon" aria-hidden="true"><view class="message-icon"></view></view>
          <view class="shortcut-copy">
            <text class="shortcut-label">消息</text>
            <text v-if="s.conversationsUnread" class="shortcut-note messages-entry-unread">{{ s.conversationsUnread }} 条未读</text>
            <text v-else class="shortcut-note">私信会话</text>
          </view>
          <text class="shortcut-arrow" aria-hidden="true">›</text>
        </button>
        <button class="profile-shortcut membership-entry" :class="{ 'member-shortcut': activeMembership }" @tap="app.openMembership">
          <view class="shortcut-icon member-icon" aria-hidden="true">✦</view>
          <view class="shortcut-copy">
            <text class="shortcut-label">会员中心</text>
            <template v-if="activeMembership">
              <text class="shortcut-note member-quota">会员试戴剩 {{ activeMembership.member_remaining }} 次</text>
              <text v-if="memberExpiryDate" class="shortcut-note member-expiry">{{ memberExpiryDate }} 到期</text>
            </template>
            <text v-else class="shortcut-note">试戴额度与订单</text>
          </view>
          <text class="shortcut-arrow" aria-hidden="true">›</text>
        </button>
      </view>

      <view class="profile-tabs">
        <button v-for="item in sections" :key="item.id" class="profile-tab"
          :class="{ selected: section === item.id }" :aria-pressed="section === item.id"
          @tap="section = item.id">{{ item.label }}</button>
      </view>

      <view v-if="section === 'works'" class="section-block">
        <view class="works-toolbar">
          <view class="work-filters">
            <button v-for="option in filters" :key="option.id" class="work-filter"
              :class="{ selected: filter === option.id }" :aria-pressed="filter === option.id"
              @tap="filter = option.id">{{ option.label }}</button>
          </view>
          <button class="sync-action" :disabled="s.lookListStatus === 'loading'" @tap="app.loadSavedLooks">
            {{ s.lookListStatus === 'loading' ? '同步中…' : s.lookListStatus === 'error' ? '重试同步' : '同步' }}
          </button>
        </view>
        <text v-if="s.lookListStatus === 'error'" class="works-hint">云端作品暂时无法加载，已保留本机作品。</text>
        <text v-else-if="!visibleLooks.length" class="works-hint">{{ filter === 'published' ? '还没有已发布作品。' : '还没有可查看的作品。' }}</text>
        <view class="looks-grid">
          <view v-for="look in visibleLooks" :key="look.id" class="saved-look">
            <view class="saved-cover" @tap="lookStatus(look) === 'published' ? viewPublished(look) : app.continueEditing(look.id)">
              <image v-if="look.coverUrl" class="saved-cover-image" :src="look.coverUrl" mode="aspectFill" />
              <text v-else-if="look.summaryOnly">{{ look.name }}</text>
              <LookArtwork v-else :look="look" variant="card" :show-labels="false" />
              <view class="status-badge" :class="lookStatus(look) === 'published' ? 'badge-published' : 'badge-draft'">
                {{ lookStatus(look) === 'published' ? '已发布' : '设计稿' }}
              </view>
              <button class="saved-remove" :disabled="Boolean(s.deletingLookId)" @tap.stop="confirmRemoveLook(look)">
                {{ s.deletingLookId === look.id ? '删除中…' : s.failedLookDeletes.includes(look.id) ? '重试删除' : '删除' }}
              </button>
            </view>
            <view class="saved-meta">
              <text class="saved-name">{{ look.name }}</text>
              <text class="saved-sub" @tap.stop="app.retryLook(look.id)">{{ app.lookSaveLabel(look.id) }}</text>
              <text class="saved-sub">{{ SHAPE_META[look.shape].label }}甲{{ look.source === 'ai-tryon' ? ' · AI 上手图' : '' }}</text>
              <text v-if="s.pendingLookIds.includes(look.id)" class="sync-label">待同步</text>
            </view>
            <view class="saved-actions">
              <button v-if="look.source !== 'ai-tryon'" class="saved-action saved-try-on"
                @tap.stop="app.openSavedDesignTryOn(look.id)">试戴这套</button>
              <button class="saved-action ghost" @tap.stop="app.continueEditing(look.id)">继续创作</button>
              <button
                v-if="lookStatus(look) === 'draft'"
                class="saved-action ghost"
                @tap.stop="app.openPublish(look.id)"
              >
                发布
              </button>
              <button v-else class="saved-action ghost" @tap.stop="viewPublished(look)">查看</button>
            </view>
          </view>

      <button v-if="s.pages.looks" style="font-size:12px;color:#80593f" @tap="app.loadSavedLooks(true)">加载更多</button>
          <view v-if="filter !== 'published'" class="saved-look create-look" @tap="app.setTab('studio')">
            <view class="create-look-inner">
              <view class="create-plus">＋</view>
              <text class="create-label">新建设计</text>
            </view>
          </view>
        </view>
      </view>

      <view v-else-if="section === 'tryons'" class="section-block">
        <view class="section-head">
          <text class="section-title">最近试戴</text>
          <button class="sync-action" :disabled="tryonHistoryState === 'loading'" @tap="loadTryonHistory">
            {{ tryonHistoryState === 'loading' ? '加载中…' : '刷新' }}
          </button>
        </view>
        <text v-if="tryonHistoryState === 'error'" class="works-hint">试戴记录暂时无法加载，可以刷新重试。</text>
        <text v-else-if="tryonHistoryState === 'ready' && !tryonJobs.length" class="works-hint">还没有试戴记录。</text>
        <view class="tryon-history">
          <button v-for="job in tryonJobs" :key="job.id" class="tryon-history-item" @tap="app.resumeAiTryOn(job.id)">
            <image v-if="job.result_url" class="tryon-history-cover" :src="job.result_url" mode="aspectFill" lazy-load />
            <view v-else class="tryon-history-cover tryon-history-placeholder" aria-hidden="true">✦</view>
            <view class="tryon-history-copy">
              <text class="tryon-history-name">{{ job.title || 'AI 试戴' }}</text>
              <text class="tryon-history-meta">{{ formatTryonDate(job.created_at) }} · {{ tryonJobLabel(job) }}</text>
            </view>
            <text class="shortcut-arrow" aria-hidden="true">›</text>
          </button>
        </view>
      </view>

      <view v-else-if="section === 'drafts'" class="section-block">
        <view class="section-head">
          <view class="section-heading-copy">
            <text class="section-title">发布草稿</text>
          </view>
          <text class="section-count">{{ draftCountLabel }}</text>
        </view>

        <scroll-view v-if="publishDrafts.length" scroll-x class="drafts-scroll" :show-scrollbar="false">
          <view class="drafts-row">
            <view v-for="draft in publishDrafts" :key="draft.id" class="draft-card">
              <view class="draft-cover" @tap="app.openPublishDraft(draft.id)">
                <image
                  v-if="draft.images[0]"
                  class="draft-cover-image"
                  :src="draft.images[0]"
                  mode="aspectFill"
                />
                <view v-else class="draft-cover-empty">
                  <text class="draft-cover-glyph">✦</text>
                </view>
                <view v-if="draft.images.length" class="draft-count">{{ draft.images.length }} 图</view>
                <view v-if="draft.source === 'ai-tryon'" class="draft-source">AI</view>
                <view v-if="draft.pendingSync" class="draft-source draft-pending">本机</view>
              </view>
              <text class="draft-title" @tap="app.openPublishDraft(draft.id)">
                {{ draft.title || '未命名草稿' }}
              </text>
              <text class="draft-meta">{{ draftMeta(draft) }}</text>
              <view class="draft-actions">
                <view class="draft-action ghost" @tap.stop="app.openPublishDraft(draft.id)">编辑</view>
                <view class="draft-action solid" @tap.stop="publishDraftNow(draft.id)">发布</view>
                <view class="draft-remove" @tap.stop="confirmRemoveDraft(draft.id, draft.title)">×</view>
              </view>
            </view>
          </view>
        </scroll-view>

        <view v-else class="draft-empty" @tap="app.setTab('studio')">
          <view class="draft-empty-mark">✎</view>
          <view class="draft-empty-copy">
            <text class="draft-empty-title">草稿箱是空的</text>
            <text class="draft-empty-sub">发布页填一半可以先存下来，AI 上手图也能一键存进来</text>
          </view>
          <text class="draft-empty-arrow">→</text>
        </view>
      </view>

      <view v-else class="section-block">
        <view class="section-head">
          <view class="section-heading-copy">
            <text class="section-title">收藏的灵感</text>
          </view>
          <text class="section-count">{{ s.favoriteCursor !== null ? '已加载 ' : '' }}{{ favoritePosts.length }} 套</text>
        </view>
        <scroll-view v-if="favoritePosts.length" scroll-x class="favorites-scroll" :show-scrollbar="false" @scrolltolower="app.loadFavoritePosts(true)">
          <view class="favorites-row">
            <view
              v-for="post in favoritePosts"
              :key="post.id"
              class="favorite-card"
              @tap="app.openPost(post.id)"
            >
              <view class="favorite-art">
                <image
                  v-if="post.images?.[0] || post.coverUrl"
                  class="favorite-photo"
                  :src="post.images?.[0] || post.coverUrl"
                  mode="aspectFill"
                  lazy-load
                />
                <text v-else class="favorite-no-photo">原帖无照片</text>
              </view>
              <text class="favorite-title">{{ post.title }}</text>
              <text v-if="post.caption" class="favorite-caption">{{ post.caption }}</text>
            </view>
          </view>
        </scroll-view>
        <view v-if="s.favoriteStatus === 'error'" class="empty-favorites" @tap="app.loadFavoritePosts(s.favoriteCursor !== null)">收藏加载失败，点击重试</view>
        <view v-else-if="!favoritePosts.length && s.favoriteStatus === 'loading'" class="empty-favorites">正在加载收藏…</view>
        <view v-else-if="s.favoriteCursor !== null && favoritePosts.length < 3" class="empty-favorites" @tap="app.loadFavoritePosts(true)">查看更多收藏</view>
        <view v-else-if="!favoritePosts.length" class="empty-favorites" @tap="app.setTab('community')">
          <text>还没有收藏，去社区逛逛</text>
          <text class="empty-arrow">→</text>
        </view>
      </view>

      <button class="about-entry" @tap="openSalonPage('merchant')">
        <text>美甲师／门店入驻与工作台</text>
        <text class="about-arrow" aria-hidden="true">›</text>
      </button>
      <button class="about-entry" @tap="openSalonPage('customer')">
        <text>我的咨询</text>
        <text class="about-arrow" aria-hidden="true">›</text>
      </button>
      <button class="about-entry" @tap="openAbout">
        <text>关于甲语</text>
        <text class="about-arrow" aria-hidden="true">›</text>
      </button>
    </view>
  </scroll-view>
  <ProfileSettingsSheet v-if="settings" :initial-panel="settings" @close="settings = null" />
  </view>
</template>

<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, toRef, watch } from 'vue'
import LookArtwork from '../LookArtwork.vue'
import ProfileSettingsSheet from './ProfileSettingsSheet.vue'
import { lookStatus, useAppStore } from '../../composables/useAppStore'
import { SHAPE_META } from '../../data/catalog'
import { fetchAiTryonJobs, getMembership, type AiTryonJob, type MembershipSummary } from '../../services/api'
import type { Look, PublishDraft } from '../../types'

const app = useAppStore()
const s = app.state

const activeMembership = ref<MembershipSummary | null>(null)
let membershipRequest = 0
let membershipExpiryTimer: ReturnType<typeof setTimeout> | undefined

const memberLabel = computed(() =>
  activeMembership.value?.plan.duration_days === 30 ? '甲语会员 · 月度' : '甲语会员',
)
const memberExpiryDate = computed(() => {
  const value = activeMembership.value?.expires_at
  if (!value) return ''
  const date = new Date(value)
  if (!Number.isFinite(date.getTime())) return ''
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')
  return `${date.getFullYear()}.${month}.${day}`
})

function scheduleMembershipExpiry() {
  clearTimeout(membershipExpiryTimer)
  const expiresAt = activeMembership.value?.expires_at
  const delay = expiresAt ? Date.parse(expiresAt) - Date.now() : NaN
  if (!Number.isFinite(delay)) return
  if (delay <= 0) {
    activeMembership.value = null
    return
  }
  membershipExpiryTimer = setTimeout(scheduleMembershipExpiry, Math.min(delay, 86_400_000))
}

async function refreshMembership() {
  const request = ++membershipRequest
  try {
    const summary = await getMembership()
    if (request !== membershipRequest) return
    activeMembership.value = summary.active ? summary : null
    scheduleMembershipExpiry()
  } catch {
    // Keep the last verified status while its expiry timer is still valid.
  }
}

watch(() => s.membershipOpen || s.aiTryOnOpen, (open) => {
  if (!open) void refreshMembership()
})

const savedLooks = computed(() => s.savedLooks)
const favoritePosts = computed(() =>
  [...s.favoritePostIds.filter((id) => !/^[1-9]\d*$/.test(id)), ...s.favoritePostCache.map((post) => post.id)]
    .filter((id) => app.isFavorite(id))
    .map((id) => app.getPost(id))
    .filter((post): post is NonNullable<typeof post> => Boolean(post)),
)
const settings = ref<'menu' | 'edit' | null>(null)
const section = toRef(s, 'profileSection')
const sections = [
  { id: 'works', label: '我的作品' },
  { id: 'tryons', label: '试戴记录' },
  { id: 'drafts', label: '发布草稿' },
  { id: 'favorites', label: '收藏' },
] as const
const tryonJobs = ref<AiTryonJob[]>([])
const tryonHistoryState = ref<'idle' | 'loading' | 'ready' | 'error'>('idle')
let tryonHistoryRequest = 0

async function loadTryonHistory() {
  const request = ++tryonHistoryRequest
  tryonHistoryState.value = 'loading'
  try {
    const jobs = await fetchAiTryonJobs()
    if (request !== tryonHistoryRequest) return
    tryonJobs.value = jobs
    tryonHistoryState.value = 'ready'
  } catch {
    if (request === tryonHistoryRequest) tryonHistoryState.value = 'error'
  }
}

function formatTryonDate(value: string) {
  const date = new Date(value)
  const minutes = String(date.getMinutes()).padStart(2, '0')
  return `${date.getMonth() + 1}月${date.getDate()}日 ${date.getHours()}:${minutes}`
}

function tryonJobLabel(job: AiTryonJob) {
  if (job.status === 'succeeded') return job.saved_look_id ? '已保存到作品' : '已生成'
  if (job.status === 'failed') return '生成失败'
  return job.status === 'processing' ? '生成中' : '等待生成'
}

watch([section, () => s.aiTryOnOpen], ([current, tryonOpen]) => {
  if (current === 'tryons' && !tryonOpen) void loadTryonHistory()
}, { immediate: true })

watch([section, () => s.backendStatus], ([current, status]) => {
  if (current === 'favorites' && status === 'online') void app.loadFavoritePosts()
}, { immediate: true })

const filter = ref<'all' | 'draft' | 'published'>('all')
const filters = [
  { id: 'all', label: '全部' },
  { id: 'draft', label: '设计稿' },
  { id: 'published', label: '已发布' },
] as const
const visibleLooks = computed(() =>
  filter.value === 'all' ? savedLooks.value : savedLooks.value.filter((look) => lookStatus(look) === filter.value),
)

const publishDrafts = computed(() => s.publishDrafts)
const draftCountLabel = computed(() =>
  publishDrafts.value.length ? `${publishDrafts.value.length} 份` : '空',
)

function openAbout() {
  uni.navigateTo({ url: '/pages/about/index' })
}

function openSalonPage(mode: 'merchant' | 'customer') {
  uni.navigateTo({ url: `/pages/salon-business/index?mode=${mode}` })
}

function draftMeta(draft: PublishDraft): string {
  const time = relativeDraftTime(draft.updatedAt)
  const link = draft.lookId ? savedLooks.value.find((item) => item.id === draft.lookId)?.name : ''
  if (link) return `${link} · ${time}`
  if (draft.source === 'ai-tryon') return `AI 生成图 · ${time}`
  return draft.images.length ? `只发图片 · ${time}` : `待补图片 · ${time}`
}

function relativeDraftTime(iso: string): string {
  const diff = Date.now() - new Date(iso).getTime()
  if (Number.isNaN(diff) || diff < 60_000) return '刚刚'
  if (diff < 3_600_000) return `${Math.floor(diff / 60_000)} 分钟前`
  if (diff < 86_400_000) return `${Math.floor(diff / 3_600_000)} 小时前`
  return `${Math.floor(diff / 86_400_000)} 天前`
}

function publishDraftNow(draftId: string) {
  const draft = publishDrafts.value.find((item) => item.id === draftId)
  if (!draft) return
  if (!draft.images.length) {
    app.showToast('草稿还没有图片，先补一张再发布')
    app.openPublishDraft(draftId)
    return
  }
  if (!draft.title.trim()) {
    app.showToast('先给草稿起个标题')
    app.openPublishDraft(draftId)
    return
  }
  uni.showModal({
    title: '发布这份草稿？',
    content: `「${draft.title}」会立即出现在社区。`,
    confirmText: '发布',
    cancelText: '再改改',
    success: (result) => {
      if (result.confirm) void app.publishDraft(draftId)
      else app.openPublishDraft(draftId)
    },
  })
}

function confirmRemoveDraft(draftId: string, title: string) {
  uni.showModal({
    title: '删除草稿？',
    content: `「${title || '未命名草稿'}」删除后无法恢复。`,
    confirmText: '删除',
    confirmColor: '#a2594b',
    cancelText: '取消',
    success: (result) => {
      if (result.confirm) void app.removePublishDraft(draftId)
    },
  })
}

function confirmRemoveLook(look: Look) {
  const published = lookStatus(look) === 'published'
  uni.showModal({
    title: '删除这件作品？',
    content: published
      ? `「${look.name}」会从我的作品移除，已发布的帖子仍保留在社区。`
      : `「${look.name}」删除后无法恢复。`,
    confirmText: '删除',
    confirmColor: '#a2594b',
    cancelText: '取消',
    success: (result) => {
      if (result.confirm) void app.deleteSavedLook(look.id)
    },
  })
}

onMounted(() => {
  if (!s.publishDraftsLoaded) void app.loadPublishDrafts()
  void app.loadSavedLooks()
  void refreshMembership()
})

onUnmounted(() => {
  membershipRequest++
  tryonHistoryRequest++
  clearTimeout(membershipExpiryTimer)
})

function viewPublished(look: Look) {
  if (look.publishedPostId) {
    void app.openLinkedPost(look.publishedPostId)
  } else {
    app.showToast('这条帖子目前不可查看')
  }
}
</script>

<style scoped>
.profile-frame {
  --profile-paper: #f8f1e9;
  --profile-card: #fffaf5;
  --profile-ink: #35251f;
  --profile-muted: #73574b;
  --profile-border: #e9d9cb;
  --profile-tint: #f0e2d6;
  --profile-accent: #6c4036;
  --profile-serif: 'Noto Serif SC', 'Songti SC', 'SimSun', serif;
  position: relative;
  height: 100%;
  overflow: hidden;
}

.profile-scroll { height: 100%; background: var(--profile-paper); }

.profile-page {
  min-height: 100%;
  padding: 22px 18px calc(26px + env(safe-area-inset-bottom));
  background:
    radial-gradient(ellipse at 99% 0%, #f0e0d0 0, transparent 47%),
    var(--profile-paper);
  color: var(--profile-ink);
}

.profile-topbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 16px;
}

.profile-heading {
  font-family: var(--profile-serif);
  font-size: 32px;
  font-weight: 600;
  letter-spacing: .05em;
  line-height: 1.2;
}

.topbar-action,
.edit-button {
  flex: none;
  min-height: 38px;
  margin: 0;
  padding: 0 13px;
  border: 1px solid var(--profile-border);
  border-radius: 20px;
  background: var(--profile-card);
  color: var(--profile-ink);
  font-size: 12px;
  line-height: 36px;
}

.profile-card {
  position: relative;
  overflow: hidden;
  padding: 16px 16px 13px;
  border: 1px solid #725345;
  border-radius: 24px;
  background:
    radial-gradient(ellipse at 98% -14%, #8f5c4c 0, transparent 62%),
    linear-gradient(128deg, #4b302a, #33231f 80%);
  box-shadow: 0 9px 23px rgba(72, 46, 34, .16);
  color: #ffefe0;
}

.profile-card.member-profile {
  border-color: #d8aa6d;
  background:
    radial-gradient(ellipse at 96% -15%, #9a6744 0, transparent 62%),
    linear-gradient(128deg, #4b302a, #33231f 80%);
  box-shadow: 0 0 0 1px rgba(222, 172, 113, .22), 0 9px 23px rgba(72, 46, 34, .16);
}

.profile-card-orb {
  position: absolute;
  right: -54px;
  top: -94px;
  width: 234px;
  height: 190px;
  border: 1px solid rgba(242, 193, 154, .23);
  border-radius: 50%;
  transform: rotate(-29deg);
  pointer-events: none;
}

.orb-two {
  right: -62px;
  top: -78px;
  width: 190px;
  height: 166px;
}

.profile-card-top {
  position: relative;
  display: flex;
  align-items: center;
  gap: 12px;
}

.large-avatar {
  display: flex;
  flex: none;
  align-items: center;
  justify-content: center;
  width: 58px;
  height: 58px;
  overflow: hidden;
  border: 2px solid #e9b897;
  border-radius: 50%;
  background: radial-gradient(circle at 35% 20%, #c59076, #9a6251 70%);
  box-shadow: 0 0 0 4px rgba(238, 195, 168, .13);
  color: #fff8ec;
  font-family: var(--profile-serif);
  font-size: 24px;
}

.large-avatar image { width: 100%; height: 100%; }

.member-profile .large-avatar {
  border-color: #f6d49e;
  box-shadow: 0 0 0 4px rgba(248, 205, 145, .25), 0 0 15px rgba(242, 200, 146, .22);
}

.profile-identity {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 3px;
  min-width: 0;
}

.profile-name-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 4px 7px;
  min-width: 0;
}

.profile-name-row .profile-name { max-width: 100%; }

.member-badge {
  flex: none;
  padding: 2px 7px;
  border: 1px solid #f6d39e;
  border-radius: 9px;
  background: linear-gradient(120deg, #f9e4bd, #e5b976);
  color: #57381f;
  font-size: 10px;
  font-weight: 600;
  line-height: 1.35;
  white-space: nowrap;
}

.profile-name,
.profile-handle,
.saved-name,
.draft-title,
.draft-meta,
.favorite-title {
  display: block;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.profile-name {
  font-family: var(--profile-serif);
  color: #ffefe1;
  font-size: 22px;
  font-weight: 600;
  line-height: 1.3;
}

.profile-handle { color: #edd1be; font-size: 12px; line-height: 1.35; }

.edit-button {
  padding: 0 10px;
  border-color: rgba(248, 218, 197, .43);
  background: rgba(255, 228, 210, .12);
  color: #fff0e2;
}

.profile-bio {
  position: relative;
  display: block;
  margin: 10px 0 0;
  color: #f4dbcb;
  font-size: 12px;
  line-height: 1.55;
  overflow-wrap: anywhere;
}

.profile-stats {
  position: relative;
  display: flex;
  align-items: center;
  margin-top: 12px;
  padding-top: 10px;
  border-top: 1px solid rgba(248, 218, 197, .25);
}

.stat-item {
  display: flex;
  flex: 1;
  align-items: baseline;
  justify-content: center;
  gap: 6px;
  min-width: 0;
}

.stat-number {
  color: #fff1e1;
  font: 600 22px/1.2 'Manrope', Georgia, serif;
  font-variant-numeric: tabular-nums;
}

.stat-label { color: #e8c9b5; font-size: 11px; }
.stat-divider { width: 1px; height: 17px; background: rgba(248, 218, 197, .22); }

.profile-shortcuts {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 9px;
  margin-top: 12px;
}

.profile-shortcut,
.about-entry {
  display: flex;
  align-items: center;
  width: 100%;
  margin: 0;
  border: 1px solid var(--profile-border);
  border-radius: 15px;
  background: var(--profile-card);
  color: var(--profile-ink);
  text-align: left;
  box-sizing: border-box;
}

.profile-shortcut {
  gap: 8px;
  min-width: 0;
  min-height: 64px;
  padding: 8px 9px;
}

.profile-shortcut.member-shortcut {
  border-color: #e1c5a0;
  background: linear-gradient(145deg, #fffbf4, #f8ede0);
}

.shortcut-icon,
.create-plus,
.draft-empty-mark {
  display: flex;
  flex: none;
  align-items: center;
  justify-content: center;
  background: #f1dfd4;
  color: var(--profile-accent);
}

.shortcut-icon { width: 32px; height: 32px; border-radius: 11px; }
.member-icon { background: #f0e1ce; color: #825934; font-size: 18px; line-height: 1; }

.message-icon {
  position: relative;
  width: 15px;
  height: 11px;
  border: 1.4px solid currentColor;
  border-radius: 4px;
}

.message-icon::after {
  position: absolute;
  bottom: -4px;
  left: 3px;
  width: 4px;
  height: 4px;
  border-bottom: 1.4px solid currentColor;
  border-left: 1.4px solid currentColor;
  background: #f1dfd4;
  transform: skewY(-30deg);
  content: '';
}

.shortcut-copy { display: flex; flex: 1; flex-direction: column; min-width: 0; gap: 3px; }
.shortcut-label { font-size: 13px; font-weight: 600; line-height: 1.15; }
.shortcut-note { color: var(--profile-muted); font-size: 10px; line-height: 1.25; }
.member-quota { color: #754c2c; font-weight: 600; }
.member-expiry { color: #765c47; }
.messages-entry-unread { color: #9b4233; font-weight: 600; }
.shortcut-arrow, .about-arrow { color: #986f5a; font: 18px/1 Georgia, serif; }

.profile-tabs {
  display: flex;
  gap: 6px;
  margin-top: 19px;
  border-bottom: 1px solid var(--profile-border);
}

.profile-tab {
  flex: 1;
  min-width: 0;
  margin: 0;
  padding: 0 4px;
  border: 0;
  border-bottom: 2px solid transparent;
  border-radius: 0;
  color: var(--profile-muted);
  background: transparent;
  font-size: 14px;
  line-height: 40px;
}

.profile-tab.selected {
  border-bottom-color: #8b5647;
  color: var(--profile-accent);
  font-weight: 600;
}

.section-block { margin-top: 13px; }

.tryon-history { display: grid; gap: 8px; margin-top: 10px; }
.tryon-history-item {
  display: flex;
  align-items: center;
  gap: 10px;
  margin: 0;
  padding: 8px 12px 8px 8px;
  border: 1px solid var(--profile-border);
  border-radius: 12px;
  background: var(--profile-card);
  color: var(--profile-ink);
  text-align: left;
  line-height: 1.35;
}
.tryon-history-item::after { border: 0; }
.tryon-history-cover { width: 48px; height: 48px; flex: none; border-radius: 8px; }
.tryon-history-placeholder { display: grid; place-items: center; background: #f1e3d7; color: #8b5647; }
.tryon-history-copy { display: flex; flex: 1; flex-direction: column; gap: 3px; min-width: 0; }
.tryon-history-name { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-size: 13px; font-weight: 600; }
.tryon-history-meta { color: var(--profile-muted); font-size: 11px; }

.section-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 10px;
}

.section-title { font-family: var(--profile-serif); font-size: 18px; color: var(--profile-ink); }
.section-count { color: var(--profile-muted); font-size: 12px; }

.works-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.work-filters { display: flex; flex-wrap: wrap; gap: 4px; }

.work-filter,
.sync-action {
  min-height: 34px;
  margin: 0;
  padding: 0 9px;
  border-radius: 9px;
  background: transparent;
  color: var(--profile-muted);
  font-size: 12px;
  line-height: 34px;
}

.work-filter.selected {
  background: var(--profile-tint);
  color: var(--profile-accent);
  font-weight: 600;
}

.sync-action { padding-right: 2px; }
.works-hint { display: block; margin-top: 10px; color: var(--profile-muted); font-size: 12px; }

.looks-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
  margin-top: 9px;
}

.saved-look,
.draft-card,
.favorite-card {
  min-width: 0;
  overflow: hidden;
  border: 1px solid var(--profile-border);
  border-radius: 16px;
  background: var(--profile-card);
  box-shadow: 0 3px 10px rgba(80, 52, 38, .055);
}

.saved-cover,
.draft-cover,
.favorite-art {
  position: relative;
  overflow: hidden;
  background: var(--profile-tint);
}

.saved-cover { height: clamp(125px, 37vw, 172px); }

.saved-cover-image,
.draft-cover-image,
.favorite-photo {
  display: block;
  width: 100%;
  height: 100%;
}

.status-badge,
.saved-remove,
.draft-count,
.draft-source {
  position: absolute;
  z-index: 2;
  top: 6px;
  padding: 0 7px;
  border-radius: 10px;
  background: #fff7ed;
  color: #654d40;
  font-size: 10px;
  line-height: 20px;
}

.status-badge { left: 6px; }
.badge-published { background: #4e342a; color: #fff1e3; }

.saved-remove {
  right: 6px;
  min-width: 36px;
  min-height: 30px;
  margin: 0;
  border: 1px solid rgba(111, 73, 49, .15);
  color: #803b31;
  line-height: 28px;
}

.saved-meta {
  display: flex;
  flex-direction: column;
  gap: 3px;
  padding: 9px 9px 6px;
}

.saved-name, .draft-title, .favorite-title {
  font-family: var(--profile-serif);
  color: var(--profile-ink);
  font-size: 14px;
  font-weight: 600;
  line-height: 1.35;
}

.saved-sub, .draft-meta, .sync-label {
  color: var(--profile-muted);
  font-size: 11px;
  line-height: 1.35;
}

.sync-label { color: #995337; }

.saved-actions {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 4px;
  padding: 0 8px 8px;
}

.saved-action,
.draft-action {
  display: flex;
  align-items: center;
  justify-content: center;
  min-width: 0;
  min-height: 34px;
  margin: 0;
  padding: 0 4px;
  border: 1px solid var(--profile-border);
  border-radius: 9px;
  background: transparent;
  color: var(--profile-muted);
  font-size: 11px;
  line-height: 1.25;
  white-space: nowrap;
}

.saved-try-on,
.draft-action.solid {
  border-color: var(--profile-accent);
  background: var(--profile-accent);
  color: #fff2e6;
  font-weight: 600;
}

.saved-try-on { grid-column: 1 / -1; min-height: 37px; font-size: 12px; }

.create-look {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 185px;
  border: 1px dashed #d6baaa;
  background: linear-gradient(145deg, #f9eee5, #f5e6da);
  box-shadow: none;
}

.create-look-inner { display: flex; flex-direction: column; align-items: center; gap: 8px; }
.create-plus, .draft-empty-mark { width: 35px; height: 35px; border-radius: 50%; font-size: 20px; }
.create-label { color: var(--profile-accent); font-size: 13px; font-weight: 600; }

.drafts-scroll, .favorites-scroll { width: 100%; margin-top: 10px; white-space: nowrap; }

.drafts-row,
.favorites-row {
  display: inline-flex;
  align-items: stretch;
  gap: 10px;
  padding: 0 1px 6px;
}

.draft-card,
.favorite-card {
  flex: none;
  width: clamp(148px, 42vw, 210px);
  padding: 7px 7px 9px;
  white-space: normal;
  box-sizing: border-box;
}

.draft-cover, .favorite-art { height: clamp(110px, 33vw, 165px); border-radius: 11px; }
.draft-title, .favorite-title { margin: 7px 2px 0; }
.draft-meta { margin: 4px 2px 0; }
.draft-count { right: 6px; }
.draft-source { left: 6px; }
.draft-pending { top: 30px; right: 6px; left: auto; }

.draft-cover-empty,
.favorite-art {
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--profile-muted);
}

.draft-cover-empty { height: 100%; font-size: 21px; }
.favorite-no-photo { font-size: 12px; }

.draft-actions { display: flex; align-items: center; gap: 5px; margin-top: 8px; }
.draft-action { flex: 1; }
.draft-remove {
  display: flex;
  flex: none;
  align-items: center;
  justify-content: center;
  width: 28px;
  min-height: 34px;
  color: #8d483d;
  font-size: 16px;
}

.favorite-caption {
  display: -webkit-box;
  overflow: hidden;
  margin: 4px 2px 0;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
  overflow-wrap: anywhere;
  color: var(--profile-muted);
  font-size: 12px;
  line-height: 1.5;
}

.draft-empty, .empty-favorites {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 9px;
  margin-top: 10px;
  padding: 13px 11px;
  border: 1px dashed #d6baaa;
  border-radius: 14px;
  background: #f9eee5;
  color: var(--profile-muted);
  font-size: 13px;
}

.draft-empty-copy { display: flex; flex: 1; flex-direction: column; gap: 4px; min-width: 0; }
.draft-empty-title { color: var(--profile-ink); font-size: 13px; font-weight: 600; }
.draft-empty-sub { font-size: 11px; line-height: 1.4; }
.draft-empty-arrow, .empty-arrow { color: #9b674d; font-size: 16px; }

.about-entry {
  justify-content: space-between;
  min-height: 46px;
  margin-top: 20px;
  padding: 0 13px;
  font-size: 13px;
  line-height: 1.3;
}

.topbar-action::after, .edit-button::after, .profile-shortcut::after, .about-entry::after,
.profile-tab::after, .work-filter::after, .sync-action::after, .saved-remove::after,
.saved-action::after { border: 0; }

/* #ifdef H5 */
@media (min-width: 900px) {
  .profile-page { padding: 30px clamp(26px, 4vw, 52px) 38px; }
  .profile-card { padding: 19px 22px 17px; }
  .profile-shortcuts { gap: 13px; }
  .looks-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 14px; }
  .saved-cover { height: clamp(144px, 18vw, 204px); }
}
/* #endif */
</style>
