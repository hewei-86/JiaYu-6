<template>
  <view v-if="copyOpen" class="copy-backdrop" @tap="copyOpen = false">
    <view class="copy-sheet" @tap.stop>
      <view class="copy-handle"></view>
      <view class="copy-head">
        <view>
          <text class="copy-title">复制此指到</text>
          <text class="copy-source">{{ handLabel }} · {{ fingerLabel }}</text>
        </view>
        <button class="copy-close ui-icon-button" aria-label="关闭复制面板" @tap="copyOpen = false">✕</button>
      </view>
      <view class="copy-hands">
        <view v-for="hand in handOptions" :key="hand.id" class="copy-hand">
          <text class="copy-hand-label">{{ hand.label }}</text>
          <view
            v-for="(label, fingerIndex) in fingerLabels"
            :key="fingerIndex"
            class="copy-finger"
            :class="{ disabled: props.hand === hand.id && props.index === fingerIndex }"
            @tap="copyTo(hand.id, fingerIndex)"
          >
            <text>{{ label }}</text>
            <text class="copy-finger-mark">{{ props.hand === hand.id && props.index === fingerIndex ? '当前' : '↗' }}</text>
          </view>
        </view>
      </view>
      <view class="copy-all" @tap="copyToAll">
        <text>复制到其余九指</text>
        <text>↗</text>
      </view>
    </view>
  </view>

</template>
<script setup lang="ts">
import { useEditorContext } from '../../composables/useNailEditor'
const { close, copyOpen, copyTo, copyToAll, fingerLabel, fingerLabels, handLabel, handOptions, props } = useEditorContext()
</script>

<style scoped>
.detail-close, .detail-history-btn, .copy-close {
  margin: 0;
  padding: 0;
  width: 42px;
  height: 42px;
  border: 1px solid #e4d1bf;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #fdf8f0;
  color: #604533;
  font-size: 17px;
}
.detail-close, .copy-close { font-size: 13px; }
.detail-close::after, .detail-history-btn::after, .copy-close::after,
.detail-scope-tab::after, .zoom-btn::after, .panel-footer button::after { border: 0; }
.copy-entry { background: #f6e9db; color: #654936; border: 1px solid #ead8c5; }

.copy-backdrop {
  position: absolute;
  inset: 0;
  z-index: 20;
  background: rgba(18, 14, 11, 0.55);
  display: flex;
  align-items: flex-end;
}

.copy-sheet {
  width: 100%;
  padding: 10px 18px calc(16px + env(safe-area-inset-bottom));
  border-radius: 28px 28px 0 0;
  background: #fdf8f1;
  color: #241b16;
}

.copy-handle {
  width: 34px;
  height: 3px;
  margin: 0 auto 15px;
  border-radius: 2px;
  background: rgba(36, 27, 22, 0.16);
}

.copy-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  margin-bottom: 12px;
}

.copy-head > view:first-child {
  display: flex;
  flex-direction: column;
  gap: 3px;
}

.copy-source { color: #795c48; font-size: 12px; }

.copy-title {
  font-family: 'Noto Serif SC', 'Songti SC', Georgia, serif;
  font-size: 18px;
}

.copy-hands {
  display: flex;
  gap: 16px;
}

.copy-hand {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 5px;
}

.copy-hand-label {
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 12px;
  color: #795c48;
  margin-bottom: 2px;
}

.copy-finger {
  height: 39px;
  padding: 0 10px;
  border-radius: 10px;
  background: rgba(255, 255, 255, 0.5);
  border: 1px solid rgba(36, 27, 22, 0.07);
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 12px;
}

.copy-finger.disabled {
  opacity: 0.38;
}

.copy-finger-mark {
  font-size: 11px;
  color: #795c48;
}

.copy-all {
  height: 42px;
  margin-top: 12px;
  border-radius: 14px;
  background: #241b16;
  color: #f8f1e7;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 14px;
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 13px;
}

/* #ifdef H5 */
@media (min-width: 900px) {
  .copy-sheet { width: min(100%, 550px); margin-inline: auto; }
}
/* #endif */
</style>
