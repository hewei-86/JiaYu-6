<template>
  <scroll-view scroll-y class="screen-scroll community-scroll" :show-scrollbar="false">
    <view class="community-page">
      <view class="community-header">
        <view class="header-copy">
          <text class="header-kicker">THE NAIL DIARY</text>
          <view class="header-title-row">
            <text class="header-title">社区</text>
            <view class="live-chip">
              <view class="live-dot"></view>
              <text>{{ s.backendStatus === 'online' ? '云端同步' : '本地演示' }}</text>
            </view>
          </view>
        </view>
        <view class="header-actions">
          <button class="round-icon ui-icon-button" aria-label="搜索作品" hover-class="none" @tap="toggleSearch">
            <view class="search-icon"></view>
          </button>
          <button class="round-icon add-icon ui-icon-button" aria-label="发布作品" hover-class="none" @tap="app.openPublish">
            <text>＋</text>
          </button>
        </view>
      </view>

      <view class="intro-line">
        <text class="intro-serif">今天，指尖在上演什么？</text>
        <text class="intro-count">{{ filteredPosts.length }} 套灵感</text>
      </view>
      <text class="community-note">含小红书演示内容，版权归原作者；原帖链接见作品详情。</text>

      <view v-if="searchOpen" class="search-panel">
        <view class="search-field">
          <view class="search-icon search-icon-small"></view>
          <input
            v-model="searchText"
            class="search-input"
            type="text"
            placeholder="搜索款式、颜色或场景"
            placeholder-class="search-placeholder"
            confirm-type="search"
          />
          <text v-if="searchText" class="search-clear" @tap="searchText = ''">×</text>
        </view>
        <text class="cancel-search" @tap="toggleSearch">取消</text>
      </view>

      <scroll-view scroll-x class="filter-scroll" :show-scrollbar="false">
        <view class="filter-row">
          <view
            v-for="filter in filters"
            :key="filter"
            class="filter-chip"
            :class="{ active: activeFilter === filter }"
            @tap="activeFilter = filter"
          >
            <text>{{ filter }}</text>
          </view>
        </view>
      </scroll-view>

      <view v-if="featuredPost" class="featured-card">
        <view class="featured-copy">
          <view class="featured-kicker-row">
            <view class="gold-dash"></view>
            <text class="featured-kicker">EDITOR'S PICK</text>
          </view>
          <text class="featured-title">{{ featuredPost.title }}</text>
          <text class="featured-caption">{{ featuredPost.caption }}</text>
          <view class="featured-author">
            <view class="mini-avatar" :style="{ background: featuredPost.author.tone }">
              {{ featuredPost.author.initial }}
            </view>
            <view class="featured-author-copy">
              <text>{{ featuredPost.author.name }}</text>
              <text class="featured-author-handle">{{ featuredPost.author.handle }}</text>
            </view>
          </view>
          <view class="featured-link" @tap="app.openPost(featuredPost.id)">
            <text>看看这套</text>
            <text class="featured-arrow">→</text>
          </view>
        </view>
        <view class="featured-art" @tap="app.openPost(featuredPost.id)">
          <image
            v-if="coverOf(featuredPost) && !broken[featuredPost.id]" @error="imageFailed(featuredPost.id)"
            class="featured-cover"
            :src="coverOf(featuredPost)"
            mode="aspectFill"
          />
          <button v-else-if="broken[featuredPost.id]" @tap.stop="broken[featuredPost.id]=false">{{ feedback.image }}</button>
          <LookArtwork v-else :look="featuredPost.look" variant="poster" />
          <view v-if="(featuredPost.images?.length || 0) > 1" class="featured-count">
            {{ featuredPost.images?.length }} 张
          </view>
          <view v-if="featuredPost.external" class="featured-source">
            <text>{{ featuredPost.sourceLabel || '外部灵感' }}</text>
          </view>
          <view class="featured-art-frame"></view>
        </view>
      </view>

      <view v-if="!filteredPosts.length" class="empty-state">
        <text class="empty-symbol">✦</text>
        <text class="empty-title">这一页还没有灵感</text>
        <text class="empty-copy">换一个标签，或者发布你的第一套作品。</text>
        <view class="empty-button" @tap="app.openPublish">发布作品</view>
      </view>

      <view v-else class="posts-columns">
        <view v-for="column in columns" :key="column.side" class="posts-column">
          <view
            v-for="entry in column.items"
            :key="entry.post.id"
            class="post-card"
            @tap="app.openPost(entry.post.id)"
          >
            <view class="post-cover" :style="{ height: `${entry.height}px` }">
              <image
                v-if="coverOf(entry.post) && !broken[entry.post.id]" @error="imageFailed(entry.post.id)"
                class="post-cover-img" lazy-load
                :src="coverOf(entry.post)"
                mode="aspectFill"
              />
              <button v-else-if="broken[entry.post.id]" @tap.stop="broken[entry.post.id]=false">{{ feedback.image }}</button>
          <LookArtwork v-else :look="entry.post.look" variant="card" />
              <view v-if="entry.post.external" class="cover-source">
                <text>小红书</text>
              </view>
              <view v-if="(entry.post.images?.length || 0) > 1" class="cover-count">
                <text>{{ entry.post.images?.length }}</text>
              </view>
              <view class="cover-corner">
                <text>{{ entry.number }}</text>
              </view>
              <view class="cover-like" @tap.stop="app.likePost(entry.post.id)">
                <text class="heart" :class="{ liked: app.isLiked(entry.post.id) }">
                  {{ app.isLiked(entry.post.id) ? '♥' : '♡' }}
                </text>
              </view>
            </view>
            <view class="post-info">
              <view class="post-author-row" @tap.stop="openAuthorOf(entry.post)">
                <view class="post-avatar" :style="{ background: entry.post.author.tone }">
                  {{ entry.post.author.initial }}
                </view>
                <text class="post-author">{{ entry.post.author.name }}</text>
                <text class="post-time">{{ entry.post.time }}</text>
              </view>
              <text class="post-title">{{ entry.post.title }}</text>
              <text v-if="entry.post.external" class="post-source">{{ entry.post.sourceLabel }}</text>
              <view class="post-footer">
                <view class="post-tags">
                  <text v-for="tag in entry.post.tags.slice(0, 2)" :key="tag">{{ tag }}</text>
                </view>
                <text class="post-likes">{{ likeLabel(entry.post) }} 喜欢</text>
              </view>
            </view>
          </view>
        </view>
      </view>

      <view class="community-footer">
        <text>NAILTALE COMMUNITY</text>
        <text>慢慢看，慢慢喜欢</text>
      </view>
    </view>
      <button v-if="s.pages.posts" style="font-size:12px;color:#80593f" @tap="app.morePosts()">加载更多</button>

  </scroll-view>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue'
import LookArtwork from '../LookArtwork.vue'
import { useAppStore } from '../../composables/useAppStore'
import type { CommunityPost } from '../../types'

import { reactive as issueMap } from 'vue'
import { reportIssue } from '../../services/api'
import { feedback } from '../../utils/storageDomains'
const broken=issueMap<Record<string,boolean>>({})
function imageFailed(id:string) { broken[id]=true; reportIssue('image') }
const app = useAppStore()
const s = app.state

const filters = ['推荐', '法式', '通勤', '猫眼', '秋冬', '婚礼', 'Y2K', '暗黑']
const activeFilter = ref('推荐')
const searchOpen = ref(false)
const searchText = ref('')

const filteredPosts = computed(() => {
  return app.allPosts.value.filter((post) => {
    const filterMatch = activeFilter.value === '推荐' || post.tags.includes(activeFilter.value)
    const query = searchText.value.trim()
    const searchMatch =
      !query ||
      `${post.title}${post.caption}${post.tags.join('')}${post.author.name}`
        .toLowerCase()
        .includes(query.toLowerCase())
    return filterMatch && searchMatch
  })
})

const featuredPost = computed<CommunityPost | null>(() => {
  if (activeFilter.value !== '推荐' || searchText.value.trim()) return null
  return filteredPosts.value.find((post) => post.featured) ?? null
})

const columns = computed(() => {
  const posts = filteredPosts.value.filter((post) => post.id !== featuredPost.value?.id)
  const heights = [214, 178, 238, 196, 222, 184]
  const left: Array<{ post: CommunityPost; height: number; number: string }> = []
  const right: Array<{ post: CommunityPost; height: number; number: string }> = []
  posts.forEach((post, index) => {
    const item = {
      post,
      height: heights[index % heights.length],
      number: String(index + 1).padStart(2, '0'),
    }
    if (index % 2 === 0) left.push(item)
    else right.push(item)
  })
  return [
    { side: 'left', items: left },
    { side: 'right', items: right },
  ]
})

function toggleSearch() {
  searchOpen.value = !searchOpen.value
  if (!searchOpen.value) searchText.value = ''
}

function coverOf(post: CommunityPost): string {
  return post.images?.[0] || post.coverUrl || ''
}

async function openAuthorOf(post: CommunityPost) {
  if (post.external && !post.author.userId) {
    app.showToast('这是外部灵感作者，暂不支持关注')
    return
  }
  await app.openAuthor(post.author)
}

function likeLabel(post: CommunityPost) {
  const count = post.likes + (app.isLiked(post.id) ? 1 : 0)
  return count >= 1000 ? `${(count / 1000).toFixed(1)}k` : String(count)
}
</script>

<style scoped>
.community-scroll {
  height: 100%;
  background: #f8f1e7;
}

.community-page {
  min-height: 100%;
  padding: 21px 18px 20px;
  background:
    radial-gradient(circle at 98% 1%, rgba(233, 213, 195, 0.6), transparent 24%),
    #f8f1e7;
}

.community-header {
  display: flex;
  flex-direction: row;
  align-items: flex-start;
  justify-content: space-between;
}

.header-kicker {
  font-family: 'Manrope', 'Avenir Next', sans-serif;
  font-size: 7px;
  letter-spacing: 2.4px;
  color: #b08e70;
}

.header-title-row {
  display: flex;
  flex-direction: row;
  align-items: center;
  gap: 11px;
  margin-top: 5px;
}

.header-title {
  font-family: 'Noto Serif SC', 'Songti SC', 'SimSun', serif;
  font-size: 28px;
  font-weight: 500;
  letter-spacing: 3px;
  color: #2a201a;
}

.live-chip {
  display: inline-flex;
  flex-direction: row;
  align-items: center;
  gap: 5px;
  height: 22px;
  padding: 0 9px;
  border-radius: 11px;
  background: rgba(237, 226, 213, 0.8);
  color: #9d826b;
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 7px;
  letter-spacing: 0.3px;
}

.live-dot {
  width: 4px;
  height: 4px;
  border-radius: 50%;
  background: #ad7e4e;
}

.header-actions {
  display: flex;
  flex-direction: row;
  align-items: center;
  gap: 7px;
  margin-top: 4px;
}

.round-icon {
  width: 32px;
  height: 32px;
  border: 1px solid rgba(104, 76, 53, 0.17);
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(253, 248, 241, 0.62);
}

.add-icon {
  background: #2e231c;
  border-color: #2e231c;
  color: #f6eadb;
  font-family: 'Manrope', sans-serif;
  font-size: 17px;
  font-weight: 300;
}

.search-icon {
  position: relative;
  width: 12px;
  height: 12px;
  border: 1.3px solid #715a47;
  border-radius: 50%;
}

.search-icon::after {
  content: '';
  position: absolute;
  width: 5px;
  height: 1.2px;
  background: #715a47;
  right: -4px;
  bottom: 1px;
  transform: rotate(45deg);
}

.intro-line {
  margin-top: 24px;
  display: flex;
  flex-direction: row;
  align-items: baseline;
  justify-content: space-between;
  gap: 10px;
}

.intro-serif {
  font-family: 'Noto Serif SC', 'Songti SC', 'SimSun', serif;
  font-size: 15px;
  letter-spacing: 0.6px;
  color: #4e392b;
}

.intro-count {
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 8px;
  color: #ad927b;
  white-space: nowrap;
}

.community-note {
  display: block;
  margin-top: 6px;
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 8px;
  line-height: 1.5;
  color: #b49b84;
  letter-spacing: 0.2px;
}

.search-panel {
  margin-top: 14px;
  display: flex;
  flex-direction: row;
  align-items: center;
  gap: 10px;
}

.search-field {
  flex: 1;
  height: 37px;
  padding: 0 12px;
  border-radius: 19px;
  border: 1px solid rgba(117, 85, 58, 0.18);
  background: rgba(255, 251, 245, 0.7);
  display: flex;
  flex-direction: row;
  align-items: center;
  gap: 9px;
}

.search-icon-small {
  flex: none;
  width: 11px;
  height: 11px;
  border-color: #a58b73;
}

.search-icon-small::after {
  background: #a58b73;
}

.search-input {
  flex: 1;
  height: 37px;
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 11px;
  color: #4f3b2e;
}

.search-placeholder {
  color: #b39b85;
  font-size: 10px;
}

.search-clear {
  color: #9e856f;
  font-size: 16px;
  padding: 0 2px;
}

.cancel-search {
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 10px;
  color: #7d624c;
  white-space: nowrap;
}

.filter-scroll {
  width: 100%;
  margin-top: 15px;
  white-space: nowrap;
}

.filter-row {
  display: inline-flex;
  flex-direction: row;
  align-items: center;
  gap: 6px;
  padding: 1px 1px 3px;
}

.filter-chip {
  flex: none;
  height: 27px;
  padding: 0 13px;
  border-radius: 14px;
  background: rgba(237, 226, 214, 0.7);
  display: flex;
  align-items: center;
  justify-content: center;
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 9px;
  color: #866e59;
  border: 1px solid transparent;
  white-space: nowrap;
}

.filter-chip.active {
  background: #2e231c;
  color: #f7ecde;
  border-color: #2e231c;
}

.featured-card {
  margin-top: 15px;
  height: 218px;
  display: flex;
  flex-direction: row;
  overflow: hidden;
  border-radius: 24px;
  background: #2b201a;
  box-shadow: 0 13px 28px rgba(63, 42, 28, 0.12);
}

.featured-copy {
  flex: 1.08;
  padding: 18px 11px 15px 17px;
  display: flex;
  flex-direction: column;
  color: #f3e5d5;
}

.featured-kicker-row {
  display: flex;
  flex-direction: row;
  align-items: center;
  gap: 6px;
}

.gold-dash {
  width: 12px;
  height: 1px;
  background: #c99f6f;
}

.featured-kicker {
  font-family: 'Manrope', sans-serif;
  font-size: 5.8px;
  letter-spacing: 1.6px;
  color: #c7a37b;
}

.featured-title {
  margin-top: 11px;
  font-family: 'Noto Serif SC', 'Songti SC', 'SimSun', serif;
  font-size: 23px;
  font-weight: 400;
  letter-spacing: 1px;
  color: #f4e7d8;
}

.featured-caption {
  margin-top: 8px;
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 8px;
  line-height: 1.8;
  letter-spacing: 0.1px;
  color: #baa690;
  display: -webkit-box;
  -webkit-line-clamp: 3;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.featured-author {
  margin-top: auto;
  display: flex;
  flex-direction: row;
  align-items: center;
  gap: 7px;
}

.mini-avatar {
  width: 21px;
  height: 21px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #f8ede0;
  font-family: 'Noto Serif SC', 'Songti SC', serif;
  font-size: 8px;
  border: 1px solid rgba(255, 246, 235, 0.28);
}

.featured-author-copy {
  display: flex;
  flex-direction: column;
  gap: 1px;
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 8px;
  color: #e6d5c2;
}

.featured-author-handle {
  font-size: 6.5px;
  color: #9e8874;
}

.featured-link {
  margin-top: 12px;
  display: flex;
  flex-direction: row;
  align-items: center;
  gap: 9px;
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 8px;
  letter-spacing: 0.5px;
  color: #d6b387;
}

.featured-arrow {
  font-family: Georgia, serif;
  font-size: 14px;
}

.featured-art {
  position: relative;
  flex: 0 0 46%;
  margin: 8px;
  margin-left: 0;
  border-radius: 18px;
  overflow: hidden;
}

.featured-art-frame {
  position: absolute;
  inset: 7px;
  border: 1px solid rgba(245, 228, 209, 0.28);
  border-radius: 13px;
  pointer-events: none;
}

.featured-cover {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
}

.featured-source {
  position: absolute;
  left: 12px;
  bottom: 12px;
  z-index: 4;
  max-width: 84%;
  padding: 4px 8px;
  border-radius: 10px;
  background: rgba(28, 23, 18, 0.58);
  backdrop-filter: blur(7px);
  color: #f4e8d8;
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 6.5px;
  letter-spacing: 0.3px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.posts-columns {
  display: flex;
  flex-direction: row;
  align-items: flex-start;
  gap: 10px;
  margin-top: 16px;
}

.posts-column {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 17px;
}

.post-card {
  min-width: 0;
}

.post-cover {
  position: relative;
  width: 100%;
  overflow: hidden;
  border-radius: 20px;
  box-shadow: 0 7px 16px rgba(67, 45, 30, 0.08);
}

.post-cover-img {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
}

.cover-source {
  position: absolute;
  left: 9px;
  top: 9px;
  z-index: 5;
  height: 21px;
  padding: 0 8px;
  border-radius: 11px;
  display: flex;
  align-items: center;
  background: rgba(29, 23, 18, 0.58);
  backdrop-filter: blur(6px);
  color: #f7ecdc;
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 6.5px;
  letter-spacing: 0.5px;
}

.cover-corner {
  position: absolute;
  left: 10px;
  bottom: 9px;
  z-index: 4;
  font-family: 'Cormorant Garamond', Georgia, serif;
  font-size: 8px;
  letter-spacing: 1px;
  color: rgba(255, 247, 236, 0.72);
}

.cover-count,
.featured-count {
  position: absolute;
  right: 9px;
  bottom: 9px;
  z-index: 5;
  height: 19px;
  min-width: 19px;
  padding: 0 6px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(29, 23, 18, 0.52);
  backdrop-filter: blur(6px);
  color: #f8ecdc;
  font-family: 'Manrope', 'Noto Sans SC', sans-serif;
  font-size: 6.5px;
}

.featured-count {
  right: 12px;
  bottom: 12px;
  height: 21px;
  border-radius: 11px;
  font-size: 7px;
}

.cover-like {
  position: absolute;
  z-index: 5;
  right: 9px;
  top: 9px;
  width: 26px;
  height: 26px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(251, 244, 235, 0.76);
  backdrop-filter: blur(6px);
}

.heart {
  font-family: Georgia, serif;
  color: #655040;
  font-size: 14px;
  line-height: 1;
}

.heart.liked {
  color: #8a3e47;
}

.post-info {
  padding: 8px 2px 0;
}

.post-author-row {
  display: flex;
  flex-direction: row;
  align-items: center;
  gap: 5px;
}

.post-avatar {
  width: 17px;
  height: 17px;
  border-radius: 50%;
  flex: none;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fcf4e9;
  font-family: 'Noto Serif SC', 'Songti SC', serif;
  font-size: 6.5px;
}

.post-author {
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 7.5px;
  color: #665143;
}

.post-time {
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 6.5px;
  color: #ad9783;
  margin-left: auto;
}

.post-title {
  display: block;
  margin-top: 6px;
  font-family: 'Noto Serif SC', 'Songti SC', 'SimSun', serif;
  font-size: 13px;
  letter-spacing: 0.6px;
  color: #37281f;
}

.post-source {
  display: block;
  margin-top: 3px;
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 6.5px;
  letter-spacing: 0.2px;
  color: #aa9079;
}

.post-footer {
  margin-top: 5px;
  display: flex;
  flex-direction: row;
  align-items: center;
  justify-content: space-between;
  gap: 4px;
}

.post-tags {
  display: flex;
  flex-direction: row;
  gap: 4px;
  overflow: hidden;
}

.post-tags text {
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 6.2px;
  color: #a18b76;
  white-space: nowrap;
}

.post-tags text::before {
  content: '#';
  color: #bb9c7d;
}

.post-likes {
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 6.2px;
  color: #b29b85;
  white-space: nowrap;
}

.empty-state {
  margin-top: 34px;
  padding: 30px 20px;
  border: 1px dashed rgba(127, 96, 68, 0.25);
  border-radius: 22px;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 7px;
}

.empty-symbol {
  color: #b88d5e;
  font-family: Georgia, serif;
  font-size: 18px;
}

.empty-title {
  font-family: 'Noto Serif SC', 'Songti SC', serif;
  font-size: 16px;
  color: #49362a;
}

.empty-copy {
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 9px;
  color: #a28a74;
}

.empty-button {
  margin-top: 9px;
  height: 33px;
  padding: 0 19px;
  border-radius: 17px;
  background: #2e231c;
  color: #f8eddd;
  display: flex;
  align-items: center;
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 9px;
}

.community-footer {
  display: flex;
  flex-direction: row;
  align-items: center;
  justify-content: space-between;
  margin-top: 27px;
  padding: 0 2px;
  font-family: 'Manrope', sans-serif;
  font-size: 5.8px;
  letter-spacing: 1.2px;
  color: #b39e89;
}

.community-page {
  padding: calc(22px + env(safe-area-inset-top)) var(--app-gutter, 18px) 24px;
}

.header-actions {
  gap: 7px;
}

.round-icon {
  width: 44px;
  height: 44px;
}

.intro-count,
.community-note,
.post-time,
.post-source {
  color: var(--app-muted, #735b48);
}

.filter-chip {
  min-height: 34px;
  font-size: 12px;
}

.post-title {
  font-size: 14px;
  line-height: 1.4;
}

.post-author,
.post-time,
.post-source,
.post-tags text,
.post-likes {
  font-size: 11px;
}

.featured-link {
  font-size: 12px;
}

.post-tags {
  min-width: 0;
}

/* #ifdef H5 */
@media (min-width: 900px) {
  .community-page {
    padding-top: 26px;
  }

  .featured-card {
    height: 264px;
  }

  .featured-copy {
    padding: 22px 24px;
  }

  .featured-title {
    font-size: 26px;
  }

  .featured-caption {
    font-size: 14px;
  }

  .posts-columns {
    gap: 16px;
  }

  .posts-column {
    gap: 16px;
  }

  .post-cover {
    min-height: 200px;
  }
}
/* #endif */
</style>
