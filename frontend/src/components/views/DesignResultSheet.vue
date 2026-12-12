<template>
  <view class="result-overlay" @tap="app.closeDesignResult">
    <view class="result-sheet" @tap.stop>
      <view class="sheet-handle"></view>
      <view class="result-top">
        <view class="result-mark">✦</view>
        <view class="result-heading-copy">
          <text class="result-kicker" @tap="app.retryLook(look.id)">{{ app.lookSaveLabel(look.id) }}</text>
          <text class="result-title">你的十指，完成了。</text>
        </view>
        <button class="result-close ui-icon-button" aria-label="关闭设计结果" hover-class="none" @tap="app.closeDesignResult">×</button>
      </view>

      <view class="result-preview">
        <view class="preview-art">
          <LookArtwork :look="look" variant="detail" show-name />
        </view>
        <view class="preview-badge">
          <view class="preview-dot"></view>
          <text>已存入我的作品 · 草稿</text>
        </view>
      </view>

      <view class="result-name">
        <text>作品名</text>
        <input v-model="draftName" aria-label="作品名" maxlength="80" confirm-type="done" @confirm="saveName" />
        <button :disabled="!draftName.trim() || draftName.trim() === look.name" @tap="saveName">保存名称</button>
      </view>
      <view class="result-meta">
        <view class="meta-item">
          <text class="meta-label">甲形</text>
          <text class="meta-value">{{ shapeLabel }}</text>
        </view>
        <view class="meta-divider"></view>
        <view class="meta-item">
          <text class="meta-label">配色</text>
          <text class="meta-value">{{ colorCount }} 色</text>
        </view>
        <view class="meta-divider"></view>
        <view class="meta-item">
          <text class="meta-label">甲片</text>
          <text class="meta-value">十指</text>
        </view>
      </view>

      <view class="result-actions">
        <view class="primary-action" @tap="tryOn">
          <text>试戴这套</text>
          <text class="action-arrow">↗</text>
        </view>
        <view class="secondary-action" @tap="publish">
          <text>发布到社区</text>
          <text class="action-arrow">↗</text>
        </view>
      </view>

      <view class="result-links">
        <text @tap="openWorks">去我的作品</text>
        <view class="link-divider"></view>
        <text @tap="app.closeDesignResult">继续编辑</text>
      </view>
    </view>
  </view>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue'
import LookArtwork from '../LookArtwork.vue'
import { useAppStore } from '../../composables/useAppStore'
import { SHAPE_META } from '../../data/catalog'

const app = useAppStore()
const s = app.state
const look = computed(() => s.currentLook)
const draftName = ref(look.value.name)
function saveName() {
  const name = draftName.value.trim()
  if (!name || name === look.value.name) return
  look.value.name = name
  draftName.value = name
  app.saveCurrentLook(true)
}
const shapeLabel = computed(() => `${SHAPE_META[look.value.shape].label}甲`)
const colorCount = computed(() => {
  const ids = new Set<string>()
  ;(['left', 'right'] as const).forEach((hand) => {
    look.value.hands[hand].forEach((nail) => ids.add(nail.color.id))
  })
  return ids.size
})

function tryOn() {
  app.openSavedDesignTryOn(look.value.id)
}

function publish() {
  app.closeDesignResult()
  app.openPublish(look.value.id)
}

function openWorks() {
  app.closeDesignResult()
  app.setTab('profile')
}

</script>

<style scoped>
.result-name { display:flex; align-items:center; gap:9px; margin-top:10px; font-size:12px; color:#6d513c; }
.result-name input { flex:1; min-width:0; font-size:14px; border-bottom:1px solid #d9c6ae; color:#3c291d; }
.result-name button { margin:0; padding:4px 8px; font-size:12px; line-height:1.6; background:#eee0ce; }
.result-overlay {
  position: absolute;
  inset: 0;
  z-index: 110;
  background: rgba(30, 22, 17, 0.38);
  display: flex;
  flex-direction: row;
  align-items: flex-end;
  animation: fade-in 180ms ease;
}

.result-sheet {
  width: 100%;
  padding: 10px 18px calc(16px + env(safe-area-inset-bottom));
  border-radius: 27px 27px 0 0;
  background: #faf4ea;
  animation: result-up 260ms cubic-bezier(0.2, 0.8, 0.2, 1);
}

@keyframes result-up {
  from {
    opacity: 0.5;
    transform: translateY(28px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.sheet-handle {
  width: 33px;
  height: 3px;
  border-radius: 3px;
  margin: 0 auto 12px;
  background: rgba(99, 73, 51, 0.18);
}

.result-top {
  display: flex;
  flex-direction: row;
  align-items: flex-start;
  gap: 9px;
}

.result-mark {
  width: 29px;
  height: 29px;
  border-radius: 50%;
  background: #2e231c;
  color: #e3c595;
  display: flex;
  align-items: center;
  justify-content: center;
  font-family: Georgia, serif;
  font-size: 14px;
  margin-top: 1px;
}

.result-heading-copy {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 3px;
}

.result-kicker {
  font-family: 'Manrope', sans-serif;
  font-size: 5.7px;
  letter-spacing: 1.8px;
  color: #b29478;
}

.result-title {
  font-family: 'Noto Serif SC', 'Songti SC', 'SimSun', serif;
  font-size: 22px;
  letter-spacing: 0.7px;
  color: #32241b;
}

.result-close {
  width: 28px;
  height: 28px;
  border-radius: 50%;
  border: 1px solid rgba(105, 76, 53, 0.16);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 19px;
  line-height: 1;
  color: #8c715a;
}

.result-preview {
  position: relative;
  height: 198px;
  margin-top: 14px;
  border-radius: 20px;
  overflow: hidden;
  box-shadow: 0 10px 20px rgba(63, 41, 26, 0.12);
}

.preview-art {
  width: 100%;
  height: 100%;
}

.preview-badge {
  position: absolute;
  left: 10px;
  top: 10px;
  z-index: 4;
  height: 24px;
  padding: 0 9px;
  border-radius: 12px;
  display: flex;
  flex-direction: row;
  align-items: center;
  gap: 5px;
  background: rgba(252, 246, 238, 0.82);
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 6.3px;
  color: #705540;
  backdrop-filter: blur(4px);
}

.preview-dot {
  width: 3.5px;
  height: 3.5px;
  border-radius: 50%;
  background: #ab7e50;
}

.result-meta {
  display: flex;
  flex-direction: row;
  align-items: center;
  justify-content: center;
  gap: 18px;
  margin-top: 13px;
}

.meta-item {
  display: flex;
  flex-direction: row;
  align-items: baseline;
  gap: 5px;
}

.meta-label {
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 6.5px;
  color: #ad947f;
}

.meta-value {
  font-family: 'Noto Serif SC', 'Songti SC', serif;
  font-size: 10px;
  color: #4e3a2b;
}

.meta-divider {
  width: 1px;
  height: 12px;
  background: rgba(111, 81, 57, 0.16);
}

.result-actions {
  display: flex;
  flex-direction: row;
  gap: 8px;
  margin-top: 15px;
}

.primary-action {
  flex: 1;
  height: 45px;
  padding: 0 15px;
  border-radius: 23px;
  background: #2b211b;
  color: #f8ecde;
  display: flex;
  flex-direction: row;
  align-items: center;
  justify-content: space-between;
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 9px;
}

.secondary-action {
  flex: 0 0 132px;
  height: 45px;
  padding: 0 13px;
  border-radius: 23px;
  background: rgba(241, 229, 216, 0.7);
  border: 1px solid rgba(110, 81, 57, 0.12);
  color: #624b39;
  display: flex;
  flex-direction: row;
  align-items: center;
  justify-content: space-between;
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 8px;
}

.action-arrow {
  font-family: Georgia, serif;
  color: #d3ae82;
  font-size: 14px;
}

.secondary-action .action-arrow {
  color: #a77d52;
}

.result-links {
  display: flex;
  flex-direction: row;
  align-items: center;
  justify-content: center;
  gap: 10px;
  margin-top: 13px;
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 7.2px;
  color: #9c8068;
}

.link-divider {
  width: 2px;
  height: 2px;
  border-radius: 50%;
  background: #b69a81;
}

.result-overlay {
  justify-content: center;
}

.result-sheet {
  max-width: 520px;
  max-height: 100%;
  overflow-y: auto;
}

.result-close {
  width: 44px;
  height: 44px;
}

.preview-badge,
.meta-label {
  font-size: 12px;
}

@media (max-height: 630px) {
  .result-preview {
    height: 155px;
  }
}

/* #ifdef H5 */
@media (min-width: 900px) {
  .result-overlay {
    align-items: center;
    padding: 18px;
  }

  .result-sheet {
    border-radius: 24px;
  }
}
/* #endif */
</style>

