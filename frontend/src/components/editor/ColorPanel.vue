<template>
  <view class="finish-head">
    <text>质感</text>
    <text class="panel-section-note">{{ finishLabel }}</text>
  </view>
  <scroll-view scroll-x class="finish-scroll" :show-scrollbar="false">
    <view class="finish-row">
      <view v-for="finish in finishes" :key="finish.id" class="finish-chip"
        :class="{ active: nail.finish === finish.id }" @tap="chooseFinish(finish.id)">
        {{ finish.label }}
      </view>
    </view>
  </scroll-view>
  <view class="panel-section-head">
    <text>底胶</text>
    <text class="panel-section-note">{{ visibleColors.length }} 色 · 单甲</text>
  </view>
  <scroll-view scroll-x class="detail-families" :show-scrollbar="false">
    <view class="detail-family-row">
      <button v-for="family in COLOR_FAMILY_ORDER" :key="family" class="material-chip"
        :class="{ active: colorFamily === family }" @tap="colorFamily = family">{{ COLOR_FAMILY_LABEL[family] }}</button>
    </view>
  </scroll-view>
  <view class="color-grid">
    <view
      v-for="color in visibleColors"
      :key="color.id"
      class="color-cell"
      :class="{ active: nail.color.code === color.code }"
      @tap="chooseColor(color.id)"
    >
      <view class="color-swatch" :style="{ background: color.surface }">
        <view v-if="nail.color.code === color.code" class="color-check">✓</view>
      </view>
      <text class="color-code">{{ color.code }}</text>
    </view>
  </view>
</template>
<script setup lang="ts">
import { useEditorContext } from '../../composables/useNailEditor'
const { COLOR_FAMILY_LABEL, COLOR_FAMILY_ORDER, chooseColor, chooseFinish, colorFamily, finishLabel, finishes, nail, visibleColors } = useEditorContext()
</script>

<style scoped>
.charm-groups, .charm-presets, .detail-family-row { display:flex; align-items:center; gap:5px; margin:0 0 8px; }
.detail-family-row { display:inline-flex; white-space:nowrap; }
.detail-families { width:100%; white-space:nowrap; }
.material-chip { flex:none; margin:0; padding:5px 9px; color:#674a36; background:#f0e3d5; font-size:11px; line-height:1.5; border-radius:20px; }
.material-chip.active { color:#fff8e9; background:#68432e; }
.material-chip[disabled] { opacity:.46; }
.material-chip::after { border:0; }
.detail-topbar {
  flex: none;
  display: flex;
  align-items: center;
  gap: 10px;
  padding: calc(13px + env(safe-area-inset-top)) 16px 11px;
}
.detail-title {
  font-family: 'Noto Serif SC', 'Songti SC', Georgia, serif;
  font-size: 21px;
  font-weight: 700;
  line-height: 1.15;
}
.detail-history { flex: none; display: flex; gap: 6px; }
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

.detail-stage {
  --detail-nail-height: clamp(132px, 23.7vh, 212px);
  flex: 1;
  min-height: 0;
  margin: 0 16px 10px;
  padding: 10px 12px 11px;
  border: 1px solid #e8d9c8;
  border-radius: 22px;
  background: radial-gradient(ellipse at 49% 43%, #fff8ee 3%, #efe4d7 57%, #e9dbca 100%);
  box-shadow: inset 0 1px 0 #fffaef, 0 7px 16px #52361f0c;
  display: flex;
  flex-direction: column;
}
.detail-scope {
  flex: none;
  align-self: flex-end;
  display: flex;
  align-items: center;
  gap: 3px;
  padding: 3px;
  border: 1px solid #e5d4c2;
  border-radius: 19px;
  background: #fcf4e9a8;
}
.detail-scope-tab.active { background: #ead9c5; color: #4e3426; font-weight: 650; }
.detail-nail {
  position: relative;
  flex: none;
  height: var(--detail-nail-height);
  width: calc(var(--detail-nail-height) * .57);
}
.detail-nail::before {
  content: '';
  position: absolute;
  inset: 9% 9% 5% 10%;
  border-radius: 51% 46% 39% 40% / 50% 53% 26% 26%;
  box-shadow: 8px 12px 23px rgba(67, 42, 27, .25);
  pointer-events: none;
}

.detail-panel {
  flex: none;
  display: flex;
  flex-direction: column;
  min-height: 0;
  height: clamp(270px, 45.5vh, 425px);
  padding: 11px 16px calc(4px + env(safe-area-inset-bottom));
  border-radius: 24px 24px 0 0;
  border-top: 1px solid #e8dacb;
  background: #fdf8f1;
  box-shadow: 0 -7px 23px #5337200b;
}
.panel-tabs {
  flex: none;
  display: flex;
  gap: 4px;
  padding: 3px;
  background: #f4e9dd;
  border-radius: 15px;
}
.panel-tab {
  flex: 1;
  height: 38px;
  border-radius: 11px;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 5px;
  color: #6d5140;
  font-size: 12px;
  white-space: nowrap;
}
.panel-tab.active { background: #fffaf3; color: #4c3123; box-shadow: 0 1px 3px #5f3e231f; font-weight: 700; }
.panel-scroll { flex: 1; width: 100%; min-height: 0; height: 0; margin-top: 8px; }
.panel-section-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  margin-bottom: 6px;
  color: #4d3325;
  font-size: 13px;
  font-weight: 650;
}
.panel-section-note { color: #795c48; font-size: 11px; font-weight: 400; }

.shape-cell.active {
  border-color: #241b16;
  background: #fffaf2;
}

.color-grid {
  display: grid;
  grid-template-columns: repeat(6, 1fr);
  gap: 9px 4px;
  padding: 2px 0 8px;
}

.color-cell {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
}

.color-swatch {
  position: relative;
  width: 26px;
  height: 40px;
  border-radius: 54% 54% 41% 41% / 61% 61% 22% 22%;
  box-shadow:
    inset 0 2px 4px rgba(255, 255, 255, 0.4),
    inset 0 -3px 5px rgba(26, 17, 13, 0.18),
    0 2px 5px rgba(36, 27, 22, 0.08);
}

.color-cell.active .color-swatch {
  outline: 1.5px solid #241b16;
  outline-offset: 2px;
}

.color-swatch::before {
  content: '';
  position: absolute;
  inset: 9% 51% 38% 19%;
  background: radial-gradient(ellipse, rgba(255,255,255,.61) 8%, rgba(255,255,255,.27) 53%, transparent 76%);
  transform: rotate(10deg);
}

.color-check {
  position: absolute;
  right: -2px;
  bottom: -1px;
  width: 15px;
  height: 15px;
  border-radius: 50%;
  background: #241b16;
  color: #f8f1e7;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 7px;
}

.color-code {
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 9px;
  color: #735740;
}

.finish-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  margin: 0 0 5px;
  font-family: 'Noto Serif SC', 'Songti SC', Georgia, serif;
  font-size: 13px;
}

.finish-scroll { width: 100%; white-space: nowrap; margin-bottom: 6px; }
.finish-row {
  display: inline-flex;
  gap: 5px;
}

.finish-chip {
  flex: none;
  height: 28px;
  padding: 0 9px;
  border-radius: 12px;
  border: 1px solid rgba(36, 27, 22, 0.12);
  display: flex;
  align-items: center;
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 11px;
  color: #6d513d;
}

.finish-chip.active {
  background: #241b16;
  border-color: #241b16;
  color: #f8f1e7;
}

.line-cell.active {
  border-color: #241b16;
  background: #fffaf2;
}

.panel-footer {
  flex: none;
  display: flex;
  gap: 8px;
  align-items: stretch;
  padding: 8px 0 4px;
  border-top: 1px solid #ebded1;
}
.panel-footer button {
  flex: 1;
  min-width: 0;
  margin: 0;
  padding: 0 11px;
  border-radius: 13px;
  font-size: 13px;
  font-weight: 650;
  line-height: 42px;
}
.panel-done { background: #352319; color: #fff6e9; border: 1px solid #352319; }

@media (max-height: 720px) {
  .detail-stage { --detail-nail-height: clamp(95px, 19.5vh, 148px); }
  .detail-panel { height: 45vh; }
}
@media (max-height: 580px) {
  .detail-topbar { padding-top: calc(6px + env(safe-area-inset-top)); padding-bottom: 6px; }
  .detail-stage { --detail-nail-height: clamp(69px, 17vh, 101px); margin-bottom: 6px; padding-block: 5px; }
  .detail-panel { padding-top: 5px; }
}

/* #ifdef H5 */
@media (min-width: 900px) and (min-height: 640px) {
  .detail-topbar { grid-column: 1 / -1; padding-inline: 0; padding-bottom: 3px; }
  .detail-stage { --detail-nail-height: clamp(174px, 29vh, 255px); margin: 0; }
  .detail-panel { height: auto; border: 1px solid #ecdccd; border-radius: 22px; }
}
/* #endif */
.magnet-list .material-chip { padding:0 4px; width:100% }
</style>
