<template>
  <view v-if="post" class="detail-overlay">
    <view class="detail-topbar">
      <button class="topbar-button ui-icon-button" aria-label="关闭作品详情" hover-class="none" @tap="app.closePost">
        <text class="back-glyph">‹</text>
      </button>
      <view class="detail-topbar-copy">
        <text class="detail-topbar-kicker">NAILTALE COMMUNITY</text>
        <text class="detail-topbar-title">作品详情</text>
      </view>
      <view class="topbar-button share-button" @tap="app.showToast('作品链接已复制')">
        <view class="share-icon">
          <view class="share-dot"></view>
          <view class="share-line"></view>
        </view>
      </view>
    </view>

    <scroll-view scroll-y class="detail-scroll" :show-scrollbar="false">
      <view class="detail-page">
        <view class="detail-cover">
          <swiper
            v-if="gallery.length"
            class="detail-cover-swiper"
            :current="activeImage"
            :circular="gallery.length > 1"
            @change="onImageChange"
          >
            <swiper-item v-for="(image, index) in gallery" :key="`${image}-${index}`">
              <image class="detail-cover-img" :src="image" mode="aspectFill" @tap="previewGallery(index)" />
            </swiper-item>
          </swiper>
          <LookArtwork v-else :look="post.look" variant="detail" :index-label="`N° ${post.look.id.slice(-2).toUpperCase()}`" />
          <view class="cover-frame"></view>
          <view v-if="gallery.length > 1" class="cover-counter">{{ activeImage + 1 }}/{{ gallery.length }}</view>
          <view class="cover-meta">
            <view class="cover-chip">
              <text>{{ shapeLabel }}</text>
            </view>
            <view class="cover-chip">
              <text>{{ finishLabel }}</text>
            </view>
          </view>
        </view>

        <view class="detail-author-row">
          <view class="author-main" @tap="openAuthorOfPost">
            <view class="author-avatar" :style="{ background: post.author.tone }">
              {{ post.author.initial }}
            </view>
            <view class="author-copy">
              <text class="author-name">{{ post.author.name }}</text>
              <text class="author-handle">{{ post.author.handle }} · {{ post.time }}</text>
            </view>
          </view>
          <view
            v-if="canFollow"
            class="author-follow"
            :class="{ followed: isFollowing }"
            @tap="followAuthor"
          >
            {{ isFollowing ? '已关注' : '关注' }}
          </view>
        </view>

        <view class="detail-copy">
          <text class="detail-title">{{ post.title }}</text>
          <text class="detail-caption">{{ post.caption }}</text>
          <view class="detail-tags">
            <text v-for="tag in post.tags" :key="tag">#{{ tag }}</text>
          </view>
        </view>

        <button v-if="/^\d+$/.test(post.id)" class="salon-consult-button" @tap="consultForPost">
          找美甲师做这款
        </button>

        <view v-if="post.external" class="source-row" @tap="copySource">
          <view class="source-main">
            <text class="source-kicker">ORIGINAL INSPIRATION</text>
            <text class="source-label">{{ post.sourceLabel }}</text>
          </view>
          <text class="source-action">复制原帖链接 ↗</text>
        </view>

        <view v-if="hasRecipe" class="recipe-card">
          <view class="recipe-head">
            <view class="recipe-title-wrap">
              <text class="recipe-kicker">THE RECIPE</text>
              <text class="recipe-title">这套的配方</text>
            </view>
            <text class="recipe-shape">{{ shapeLabel }}甲</text>
          </view>
          <view class="recipe-divider"></view>
          <view class="recipe-swatches">
            <view v-for="(swatch, index) in recipeSwatches" :key="index" class="recipe-swatch">
              <view class="recipe-color" :style="{ background: swatch.hex }"></view>
              <view class="recipe-color-meta">
                <text class="recipe-code">{{ swatch.code }}</text>
                <text class="recipe-name">{{ swatch.name }}</text>
              </view>
            </view>
          </view>
          <view class="recipe-note">
            <text>轻触「创作同款」，把这套十指配方带进创作台。</text>
            <text class="recipe-arrow">→</text>
          </view>
        </view>

        <view class="engagement-row">
          <view class="engagement-item" @tap="app.likePost(post.id)">
            <text class="engagement-heart" :class="{ liked: app.isLiked(post.id) }">
              {{ app.isLiked(post.id) ? '♥' : '♡' }}
            </text>
            <text>{{ likeCount }}</text>
          </view>
          <view class="engagement-item" @tap="toggleFavorite">
            <text class="engagement-bookmark" :class="{ active: app.isFavorite(post.id) }">⌑</text>
            <text>{{ app.isFavorite(post.id) ? '已收藏' : '收藏' }}</text>
          </view>
          <view class="engagement-item" @tap="app.showToast('评论已展开')">
            <text class="engagement-comment">◌</text>
            <text>{{ comments.length }}</text>
          </view>
        </view>

        <view class="comments-section">
          <view class="comments-head">
            <text class="comments-title">指尖上的讨论</text>
            <text class="comments-count">{{ comments.length }} 条</text>
          </view>
          <view v-if="comments.length" class="comment-list">
            <view v-for="comment in comments" :key="comment.id" class="comment-item">
              <view class="comment-avatar" :style="{ background: comment.author.tone }">
                {{ comment.author.initial }}
              </view>
              <view class="comment-content">
                <view class="comment-meta">
                  <text class="comment-name">{{ comment.author.name }}</text>
                  <text class="comment-time">{{ comment.time }}</text>
                </view>
                <text class="comment-text">{{ comment.text }}</text>
              </view>
            </view>
          </view>
          <view v-else class="empty-comments">
            <text>还没有评论，来留下第一句喜欢。</text>
          </view>

          <view class="comment-compose">
            <view class="comment-input-wrap">
              <input
                v-model="commentText"
                class="comment-input"
                type="text"
                placeholder="说点什么…"
                placeholder-class="comment-placeholder"
                confirm-type="send"
                @confirm="submitComment"
              />
            </view>
            <view class="comment-send" :class="{ visible: commentText.trim() }" @tap="submitComment">发送</view>
          </view>
        </view>

        <view class="detail-bottom-space"></view>
      </view>
    </scroll-view>

    <view class="detail-actions">
      <view class="action-icon-button" @tap="app.likePost(post.id)">
        <text class="action-heart" :class="{ liked: app.isLiked(post.id) }">
          {{ app.isLiked(post.id) ? '♥' : '♡' }}
        </text>
      </view>
      <view class="action-icon-button" @tap="toggleFavorite">
        <text class="action-bookmark" :class="{ active: app.isFavorite(post.id) }">⌑</text>
      </view>
      <button class="tryon-button" hover-class="post-action-pressed" @tap="app.openPostTryOn(post, activeImage)">
        <text>AI 试戴</text>
      </button>
      <button class="same-style-button" hover-class="post-action-pressed" @tap="tryOnLook">
        <text>{{ hasRecipe ? '创作同款' : '用原图做参考' }}</text>
      </button>
    </view>
  </view>
</template>

<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import LookArtwork from '../LookArtwork.vue'
import { useAppStore } from '../../composables/useAppStore'
import { FINISH_META, SHAPE_META } from '../../data/catalog'

const app = useAppStore()
const s = app.state
const commentText = ref('')

const post = computed(() => (s.postDetailId ? app.getPost(s.postDetailId) : undefined))
const hasRecipe = computed(() => post.value && !post.value.referenceOnly && !post.value.external &&
  post.value.look.source !== 'ai-tryon')
const comments = computed(() => (post.value ? app.getComments(post.value.id) : []))
const activeImage = ref(0)
const gallery = computed(() => {
  if (!post.value) return []
  if (post.value.images?.length) return post.value.images
  return post.value.coverUrl ? [post.value.coverUrl] : []
})
const isSelf = computed(
  () => Boolean(post.value?.author.userId && post.value.author.userId === s.myUserId),
)
const isFollowing = computed(() =>
  Boolean(post.value?.author.userId && s.followingIds.includes(post.value.author.userId)),
)
const canFollow = computed(() => Boolean(post.value && !isSelf.value && !post.value.external))
const shapeLabel = computed(() => (post.value ? SHAPE_META[post.value.look.shape].label : ''))
const finishLabel = computed(() => {
  if (!post.value) return ''
  const finishes = Array.from(new Set(post.value.look.hands.right.map((nail) => nail.finish)))
  return finishes.map((finish) => FINISH_META[finish].label).slice(0, 2).join(' · ')
})

const recipeSwatches = computed(() => {
  if (!post.value) return []
  const seen = new Set<string>()
  return post.value.look.hands.right
    .map((nail) => nail.color)
    .filter((color) => {
      if (seen.has(color.id)) return false
      seen.add(color.id)
      return true
    })
    .slice(0, 5)
})

const likeCount = computed(() => {
  if (!post.value) return ''
  const count = post.value.likes + (app.isLiked(post.value.id) ? 1 : 0)
  return count >= 1000 ? `${(count / 1000).toFixed(1)}k` : String(count)
})

function toggleFavorite() {
  if (post.value) app.favoritePost(post.value.id)
}

function onImageChange(event: { detail: { current: number } }) {
  activeImage.value = event.detail.current
}

function previewGallery(index: number) {
  if (!gallery.value.length) return
  uni.previewImage({ current: gallery.value[index], urls: gallery.value })
}

async function openAuthorOfPost() {
  if (!post.value) return
  if (post.value.external && !post.value.author.userId) {
    app.showToast('这是外部灵感作者，暂不支持关注')
    return
  }
  await app.openAuthor(post.value.author)
}

async function followAuthor() {
  if (!post.value) return
  if (post.value.author.userId) {
    await app.toggleFollow(post.value.author.userId)
    return
  }
  await app.openAuthor(post.value.author)
}

watch(
  () => s.postDetailId,
  () => {
    activeImage.value = 0
  },
)

function consultForPost() {
  if (!post.value) return
  uni.navigateTo({ url: `/pages/salon-business/index?mode=request&post_id=${encodeURIComponent(post.value.id)}` })
}

function tryOnLook() {
  if (!post.value) return
  app.createFromPost(post.value)
}

function submitComment() {
  if (!post.value) return
  const text = commentText.value.trim()
  if (!text) return
  app.commentPost(post.value.id, text)
  commentText.value = ''
}

function copySource() {
  if (!post.value?.sourceUrl) return
  uni.setClipboardData({
    data: post.value.sourceUrl,
    success: () => app.showToast('原帖链接已复制，可在浏览器打开'),
  })
}
</script>

<style scoped>
.detail-overlay {
  position: absolute;
  inset: 0;
  z-index: 90;
  background: #f8f1e7;
  display: flex;
  flex-direction: column;
  animation: detail-in 260ms cubic-bezier(0.2, 0.8, 0.2, 1);
}

@keyframes detail-in {
  from {
    opacity: 0;
    transform: translateY(18px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.detail-topbar {
  flex: none;
  height: 60px;
  padding: 10px 16px 8px;
  display: flex;
  flex-direction: row;
  align-items: center;
  justify-content: space-between;
  background: rgba(248, 241, 231, 0.96);
  border-bottom: 1px solid rgba(104, 77, 54, 0.08);
  z-index: 4;
}

.topbar-button {
  width: 34px;
  height: 34px;
  border: 1px solid rgba(100, 74, 52, 0.16);
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(255, 251, 245, 0.54);
}

.back-glyph {
  margin-top: -3px;
  font-family: Georgia, serif;
  font-size: 28px;
  line-height: 1;
  color: #5b4635;
}

.detail-topbar-copy {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 2px;
}

.detail-topbar-kicker {
  font-family: 'Manrope', sans-serif;
  font-size: 5.5px;
  letter-spacing: 1.8px;
  color: #b0947a;
}

.detail-topbar-title {
  font-family: 'Noto Serif SC', 'Songti SC', serif;
  font-size: 13px;
  letter-spacing: 1.4px;
  color: #3c2b21;
}

.share-icon {
  position: relative;
  width: 17px;
  height: 16px;
}

.share-dot {
  position: absolute;
  right: 0;
  top: 0;
  width: 5px;
  height: 5px;
  border: 1px solid #725943;
  border-radius: 50%;
}

.share-line {
  position: absolute;
  right: 4px;
  bottom: 2px;
  width: 11px;
  height: 8px;
  border: 1px solid #725943;
  border-radius: 2px;
}

.detail-scroll {
  flex: 1;
  min-height: 0;
}

.detail-page {
  padding: 13px 16px 0;
}

.detail-cover {
  position: relative;
  width: 100%;
  height: 330px;
  border-radius: 26px;
  overflow: hidden;
  box-shadow: 0 14px 28px rgba(61, 39, 24, 0.1);
}

.detail-cover-img {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
}

.detail-cover-swiper {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
}

.cover-counter {
  position: absolute;
  right: 12px;
  bottom: 12px;
  z-index: 3;
  padding: 4px 9px;
  border-radius: 10px;
  background: rgba(38, 28, 22, 0.55);
  color: #f8ecdd;
  font-family: 'Manrope', 'Noto Sans SC', sans-serif;
  font-size: 7px;
  letter-spacing: 0.5px;
}

.author-follow.followed {
  background: rgba(233, 220, 205, 0.85);
  border-color: rgba(126, 93, 63, 0.18);
  color: #8a6d52;
}

.cover-frame {
  position: absolute;
  inset: 10px;
  border: 1px solid rgba(255, 244, 232, 0.25);
  border-radius: 19px;
  pointer-events: none;
}

.cover-meta {
  position: absolute;
  right: 13px;
  top: 13px;
  z-index: 4;
  display: flex;
  flex-direction: row;
  gap: 5px;
}

.cover-chip {
  height: 22px;
  padding: 0 9px;
  border-radius: 11px;
  background: rgba(252, 246, 238, 0.78);
  display: flex;
  align-items: center;
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 7px;
  color: #7a604b;
  backdrop-filter: blur(6px);
}

.detail-author-row {
  margin-top: 15px;
  display: flex;
  flex-direction: row;
  align-items: center;
  justify-content: space-between;
}

.author-main {
  display: flex;
  flex-direction: row;
  align-items: center;
  gap: 9px;
}

.author-avatar {
  width: 34px;
  height: 34px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff8ef;
  font-family: 'Noto Serif SC', 'Songti SC', serif;
  font-size: 12px;
  border: 1px solid rgba(255, 250, 241, 0.4);
}

.author-copy {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.author-name {
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 10px;
  font-weight: 500;
  color: #49362a;
}

.author-handle {
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 7.5px;
  color: #a68c77;
}

.author-follow {
  height: 28px;
  padding: 0 13px;
  border: 1px solid rgba(126, 93, 63, 0.3);
  border-radius: 14px;
  display: flex;
  align-items: center;
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 8px;
  color: #725840;
}

.detail-copy {
  margin-top: 17px;
}

.detail-title {
  display: block;
  font-family: 'Noto Serif SC', 'Songti SC', 'SimSun', serif;
  font-size: 25px;
  line-height: 1.35;
  letter-spacing: 1.2px;
  color: #2e221b;
}

.detail-caption {
  display: block;
  margin-top: 8px;
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 10px;
  line-height: 1.9;
  letter-spacing: 0.2px;
  color: #7f6956;
}

.detail-tags {
  margin-top: 9px;
  display: flex;
  flex-direction: row;
  flex-wrap: wrap;
  gap: 7px;
}

.detail-tags text {
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 8px;
  color: #a37f5d;
}

.source-row {
  margin-top: 14px;
  padding: 11px 12px;
  border: 1px solid rgba(123, 93, 65, 0.16);
  border-radius: 14px;
  background: rgba(250, 243, 233, 0.72);
  display: flex;
  flex-direction: row;
  align-items: center;
  justify-content: space-between;
}

.source-main {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.source-kicker {
  font-family: 'Manrope', sans-serif;
  font-size: 6px;
  letter-spacing: 1.5px;
  color: #b09277;
}

.source-label {
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 8px;
  color: #6d5543;
}

.source-action {
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 7.5px;
  color: #a57b53;
}

.recipe-card {
  margin-top: 18px;
  padding: 16px 14px 13px;
  border-radius: 20px;
  background: rgba(252, 247, 239, 0.72);
  border: 1px solid rgba(116, 86, 61, 0.12);
}

.recipe-head {
  display: flex;
  flex-direction: row;
  align-items: flex-end;
  justify-content: space-between;
}

.recipe-title-wrap {
  display: flex;
  flex-direction: column;
  gap: 3px;
}

.recipe-kicker {
  font-family: 'Manrope', sans-serif;
  font-size: 5.8px;
  letter-spacing: 1.7px;
  color: #b39579;
}

.recipe-title {
  font-family: 'Noto Serif SC', 'Songti SC', serif;
  font-size: 14px;
  color: #443126;
}

.recipe-shape {
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 8px;
  color: #a48870;
}

.recipe-divider {
  height: 1px;
  margin: 12px 0 13px;
  background: rgba(118, 87, 61, 0.11);
}

.recipe-swatches {
  display: flex;
  flex-direction: row;
  justify-content: space-between;
  gap: 3px;
}

.recipe-swatch {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
}

.recipe-color {
  width: 27px;
  height: 27px;
  border-radius: 50%;
  border: 1px solid rgba(255, 250, 241, 0.7);
  box-shadow:
    inset 0 1px 3px rgba(255, 255, 255, 0.4),
    0 2px 4px rgba(62, 41, 28, 0.1);
}

.recipe-color-meta {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 2px;
}

.recipe-code {
  font-family: 'Manrope', sans-serif;
  font-size: 5.5px;
  letter-spacing: 0.2px;
  color: #9d8067;
  white-space: nowrap;
}

.recipe-name {
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 5.7px;
  color: #b19a85;
  white-space: nowrap;
}

.recipe-note {
  margin-top: 13px;
  padding-top: 10px;
  border-top: 1px solid rgba(118, 87, 61, 0.09);
  display: flex;
  flex-direction: row;
  justify-content: space-between;
  align-items: center;
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 7.5px;
  color: #a68b75;
}

.recipe-arrow {
  font-family: Georgia, serif;
  font-size: 13px;
  color: #a7774b;
}

.engagement-row {
  margin-top: 14px;
  display: flex;
  flex-direction: row;
  gap: 20px;
  align-items: center;
  padding: 0 3px;
}

.engagement-item {
  display: flex;
  flex-direction: row;
  align-items: center;
  gap: 5px;
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 8px;
  color: #937b67;
}

.engagement-heart,
.engagement-bookmark,
.engagement-comment {
  font-family: Georgia, serif;
  font-size: 17px;
  color: #6a5240;
}

.engagement-heart.liked {
  color: #8d3e48;
}

.engagement-bookmark.active {
  color: #a77a4c;
}

.comments-section {
  margin-top: 22px;
}

.comments-head {
  display: flex;
  flex-direction: row;
  align-items: center;
  justify-content: space-between;
  padding-bottom: 9px;
  border-bottom: 1px solid rgba(106, 78, 55, 0.12);
}

.comments-title {
  font-family: 'Noto Serif SC', 'Songti SC', serif;
  font-size: 15px;
  letter-spacing: 0.7px;
  color: #3e2d23;
}

.comments-count {
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 8px;
  color: #a68c76;
}

.comment-list {
  padding-top: 14px;
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.comment-item {
  display: flex;
  flex-direction: row;
  align-items: flex-start;
  gap: 8px;
}

.comment-avatar {
  width: 25px;
  height: 25px;
  flex: none;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff7ed;
  font-family: 'Noto Serif SC', 'Songti SC', serif;
  font-size: 8px;
}

.comment-content {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.comment-meta {
  display: flex;
  flex-direction: row;
  align-items: center;
  gap: 8px;
}

.comment-name {
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 8.5px;
  font-weight: 500;
  color: #5b4534;
}

.comment-time {
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 6.5px;
  color: #b49d87;
}

.comment-text {
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 9px;
  line-height: 1.6;
  color: #7b6653;
}

.empty-comments {
  padding: 18px 2px 13px;
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 8.5px;
  color: #a58b75;
}

.comment-compose {
  margin-top: 16px;
  display: flex;
  flex-direction: row;
  align-items: center;
  gap: 8px;
}

.comment-input-wrap {
  flex: 1;
  height: 36px;
  border-radius: 18px;
  background: #f0e4d7;
  padding: 0 13px;
  display: flex;
  align-items: center;
}

.comment-input {
  flex: 1;
  height: 36px;
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 9px;
  color: #4c392b;
}

.comment-placeholder {
  color: #ad9580;
  font-size: 9px;
}

.comment-send {
  height: 32px;
  padding: 0 12px;
  border-radius: 16px;
  display: flex;
  align-items: center;
  background: #eee2d4;
  color: #ac9079;
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 8px;
  transition: background 160ms ease, color 160ms ease;
}

.comment-send.visible {
  background: #2e231c;
  color: #f7ecde;
}

.detail-bottom-space {
  height: 96px;
}

.detail-actions {
  flex: none;
  position: relative;
  display: flex;
  flex-direction: row;
  align-items: center;
  gap: 8px;
  padding: 11px 16px calc(12px + env(safe-area-inset-bottom));
  background: rgba(250, 244, 236, 0.97);
  border-top: 1px solid rgba(102, 75, 54, 0.1);
  box-shadow: 0 -8px 22px rgba(73, 48, 31, 0.05);
}

.salon-consult-button {
  margin: 0 0 16px;
  border-radius: 14px;
  background: #ecd8c5;
  color: #513628;
  font-size: 14px;
}

.action-icon-button {
  width: 42px;
  height: 42px;
  border-radius: 50%;
  border: 1px solid rgba(103, 77, 54, 0.17);
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(255, 250, 243, 0.6);
}

.action-heart,
.action-bookmark {
  font-family: Georgia, serif;
  font-size: 20px;
  color: #5e4735;
}

.action-heart.liked {
  color: #8d3e48;
}

.action-bookmark.active {
  color: #a77749;
}

.tryon-button,
.same-style-button {
  flex: 1;
  min-width: 0;
  margin: 0;
  padding: 0 5px;
  height: 46px;
  border: 1px solid transparent;
  border-radius: 23px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 13px;
  font-weight: 650;
  white-space: nowrap;
}

.tryon-button { background: #2b211b; color: #f8eddf; }
.same-style-button { background: #fff9f0; color: #5b4333; border-color: #deccb9; }
.tryon-button::after, .same-style-button::after { border: 0; }
.post-action-pressed, .tryon-button:active, .same-style-button:active {
  opacity: .72;
  transform: scale(.97);
}

.detail-topbar {
  height: calc(60px + env(safe-area-inset-top));
  padding-top: env(safe-area-inset-top);
}

.topbar-button {
  width: 44px;
  height: 44px;
}

.detail-scroll {
  height: 0;
}

.detail-caption,
.comment-text {
  font-size: 14px;
  line-height: 1.65;
  overflow-wrap: anywhere;
}

.comment-input {
  font-size: 16px;
}

.comment-input-wrap,
.comment-input,
.comment-send,
.action-icon-button {
  min-height: 44px;
}

.action-icon-button {
  min-width: 44px;
}

@media (max-width: 360px) {
  .detail-cover {
    height: 280px;
  }

  .detail-actions {
    gap: 7px;
    padding-inline: 12px;
  }
}

/* #ifdef H5 */
@media (min-width: 900px) {
  .detail-page,
  .detail-actions {
    width: 100%;
    max-width: 760px;
    margin-inline: auto;
  }

  .detail-cover {
    height: min(48vh, 465px);
  }

  .detail-cover-img {
    object-fit: contain;
  }
}
/* #endif */
</style>

