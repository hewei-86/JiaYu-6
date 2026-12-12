<template>
  <view v-if="visible" class="nail-detail">
    <view class="detail-topbar">
      <button class="detail-close ui-icon-button" aria-label="关闭单甲精修" hover-class="none" @tap="close">
        <text>✕</text>
      </button>
      <view class="detail-topbar-copy">
        <text class="detail-title">单甲精修</text>
        <text class="detail-finger-label">{{ handLabel }} · {{ fingerLabel }}</text>
      </view>
      <view class="detail-history">
        <button class="detail-history-btn ui-icon-button" aria-label="撤销" :disabled="!canUndo" @tap="undo">↶</button>
        <button class="detail-history-btn ui-icon-button" aria-label="重做" :disabled="!canRedo" @tap="redo">↷</button>
      </view>
    </view>

    <NailCanvas  />

    <view class="detail-panel">
      <view v-if="!fixedStyle" class="panel-tabs">
        <view
          v-for="tab in panelTabs"
          :key="tab.id"
          class="panel-tab"
          :class="{ active: panelTab === tab.id }"
          @tap="panelTab = tab.id"
        >
          <text class="panel-tab-icon">{{ tab.icon }}</text>
          <text>{{ tab.label }}</text>
        </view>
      </view>

      <OrnamentToolbar  />

      <scroll-view scroll-y class="panel-scroll" :show-scrollbar="false">
        <view v-if="fixedStyle" class="fixed-detail">
          <text class="fixed-detail-hint">移除款式后，可继续编辑原来的甲面。</text>
          <button class="material-chip fixed-detail-remove" @tap="removeFixedStyle">移除固定款式</button>
        </view>
        <template v-else-if="panelTab === 'shape'">
          <view class="panel-section-head">
            <text>甲型</text>
            <text class="panel-section-note">应用到整套十指</text>
          </view>
          <view class="shape-grid">
            <view
              v-for="shape in shapes"
              :key="shape.id"
              class="shape-cell"
              :class="{ active: s.currentLook.shape === shape.id }"
              @tap="chooseShape(shape.id)"
            >
              <view class="shape-figure">
                <view class="shape-shell" :class="`shell-${shape.id}`"></view>
              </view>
              <text class="shape-name">{{ shape.label }}</text>
              <text class="shape-note">{{ shape.note }}</text>
            </view>
          </view>
        </template>

        <template v-else-if="panelTab === 'color'">
          <view class="detail-color-tabs">
            <button class="material-chip" :class="{ active: colorPanel === 'polish' }" @tap="colorPanel = 'polish'">底胶与质感</button>
            <button class="material-chip" :class="{ active: colorPanel === 'material' }" @tap="colorPanel = 'material'">材质</button>
            <button class="material-chip" :class="{ active: colorPanel === 'magnet' }" @tap="openMagnet">磁吸</button>
          </view>
          <MagnetPanel v-if="colorPanel === 'magnet'" />
          <NailMaterialPicker v-else-if="colorPanel === 'material'" :selected="nail.material" :removable="Boolean(nail.material)"
            @select="chooseMaterial" @remove="chooseMaterial()" />
          <ColorPanel v-else />
        </template>

        <template v-else-if="panelTab === 'line'">
          <view class="panel-section-head">
            <text>线条</text>
            <text class="panel-section-note">甲面上的手绘线</text>
          </view>
          <view class="line-grid">
            <view
              v-for="line in lines"
              :key="line.id"
              class="line-cell"
              :class="{ active: (nail.line ?? 'none') === line.id }"
              @tap="chooseLine(line.id)"
            >
              <view class="line-figure">
                <view class="line-nail">
                  <view v-if="line.id !== 'none'" class="line-draw" :class="`draw-${line.id}`"></view>
                </view>
              </view>
              <text class="line-name">{{ line.label }}</text>
            </view>
          </view>
        </template>

        <OrnamentPanel v-else />
      </scroll-view>

      <view class="panel-footer">
        <button class="copy-entry" @tap="copyOpen = true">复制此指</button>
        <button class="panel-done" @tap="close">完成</button>
      </view>
    </view>

    <CopyNailPanel  />
  </view>
</template>

<script setup lang="ts">
import type { Hand, OrnamentKind } from '../types'
import { useNailEditor } from '../composables/useNailEditor'
import NailMaterialPicker from './editor/MaterialPanel.vue'
import NailCanvas from './editor/NailCanvas.vue'
import OrnamentToolbar from './editor/OrnamentToolbar.vue'
import MagnetPanel from './editor/MagnetPanel.vue'
import ColorPanel from './editor/ColorPanel.vue'
import OrnamentPanel from './editor/OrnamentPanel.vue'
import CopyNailPanel from './editor/CopyNailPanel.vue'
const props = defineProps<{
  visible: boolean
  hand: Hand
  index: number
  openDecor?: boolean
  initialOrnament?: OrnamentKind
}>()

const emit = defineEmits<{
  (event: 'update:visible', value: boolean): void
}>()

const { canRedo, canUndo, chooseLine, chooseMaterial, chooseShape, close, colorPanel, copyOpen, fingerLabel, fixedStyle, handLabel, lines, magnet, nail, openMagnet, panelTab, panelTabs, redo, removeFixedStyle, s, shapes, undo } = useNailEditor(props,emit)
</script>

<style scoped>
.fixed-detail { padding: 11px 12px; border: 1px solid #edddce; border-radius: 13px; background: #fcf3e9; }
.fixed-detail-hint { display: block; margin-bottom: 8px; color: #755741; font-size: 12px; }
.fixed-detail-remove { display: inline-flex; padding: 7px 11px; }
.detail-color-tabs { display: flex; gap: 6px; padding: 4px 0 8px; }
.detail-families { width:100%; white-space:nowrap; }
.material-chip { flex:none; margin:0; padding:5px 9px; color:#674a36; background:#f0e3d5; font-size:11px; line-height:1.5; border-radius:20px; }
.material-chip.active { color:#fff8e9; background:#68432e; }
.material-chip[disabled] { opacity:.46; }
.material-chip::after { border:0; }
.nail-detail {
  position: fixed;
  inset: 0;
  z-index: 130;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  background: #f6efe6;
  color: #4a3023;
}
.detail-topbar {
  flex: none;
  display: flex;
  align-items: center;
  gap: 10px;
  padding: calc(13px + env(safe-area-inset-top)) 16px 11px;
}
.detail-topbar-copy { min-width: 0; flex: 1; display: flex; flex-direction: column; gap: 3px; }
.detail-title {
  font-family: 'Noto Serif SC', 'Songti SC', Georgia, serif;
  font-size: 21px;
  font-weight: 700;
  line-height: 1.15;
}
.detail-finger-label { color: #795d49; font-size: 12px; line-height: 1.3; }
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
.detail-history-btn[disabled] { opacity: .48; }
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
.panel-tab-icon { color: #a4734d; font-size: 14px; line-height: 1; }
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

.shape-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 7px;
}

.shape-cell {
  padding: 9px 4px 8px;
  border-radius: 12px;
  border: 1px solid rgba(36, 27, 22, 0.08);
  background: rgba(255, 255, 255, 0.46);
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 2px;
}

.shape-cell.active {
  border-color: #241b16;
  background: #fffaf2;
}

.shape-figure {
  height: 38px;
  display: flex;
  align-items: flex-end;
  justify-content: center;
}

.shape-shell {
  width: 20px;
  height: 33px;
  border: 1px solid rgba(36, 27, 22, 0.7);
  background: linear-gradient(160deg, #ead6c0, #c8a98b);
}

.shell-almond { border-radius: 50% 50% 36% 36% / 64% 64% 36% 36%; }
.shell-squoval { border-radius: 7px 7px 5px 5px; }
.shell-square { border-radius: 3px 3px 2px 2px; }
.shell-coffin { border-radius: 4px 4px 5px 5px; transform: perspective(39px) rotateX(15deg) scale(.93, .97); }

.shape-name {
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 11px;
  color: #4c3224;
}

.shape-note {
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 9px;
  color: #785b46;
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

.finish-chip.active {
  background: #241b16;
  border-color: #241b16;
  color: #f8f1e7;
}

.line-grid {
  display: grid;
  grid-template-columns: repeat(5, 1fr);
  gap: 7px;
}

.line-cell {
  padding: 8px 3px;
  border-radius: 11px;
  border: 1px solid rgba(36, 27, 22, 0.08);
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 5px;
}

.line-cell.active {
  border-color: #241b16;
  background: #fffaf2;
}

.line-figure {
  height: 42px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.line-nail {
  position: relative;
  width: 22px;
  height: 34px;
  border-radius: 9px 9px 5px 5px;
  background: #ead6c0;
  overflow: hidden;
}

.line-draw {
  position: absolute;
  inset: 0;
}

.draw-french { top: 0; height: 9px; background: #fffaf2; border-bottom: 1px solid #b58269; }
.draw-sweep { background: linear-gradient(145deg, transparent 46%, #b58269 47%, #b58269 49%, transparent 50%); }
.draw-cross { background: linear-gradient(45deg, transparent 47%, #b58269 48%, #b58269 50%, transparent 51%), linear-gradient(-45deg, transparent 47%, #b58269 48%, #b58269 50%, transparent 51%); }
.draw-wave { background: radial-gradient(ellipse at 50% 60%, transparent 42%, #b58269 43%, #b58269 45%, transparent 46%); }

.line-name {
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 11px;
  color: #735640;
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
.copy-entry { background: #f6e9db; color: #654936; border: 1px solid #ead8c5; }
.panel-done { background: #352319; color: #fff6e9; border: 1px solid #352319; }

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
@media (min-width: 900px) {
  .nail-detail {
    left: max(0px, calc((100vw - 1050px) / 2));
    right: max(0px, calc((100vw - 1050px) / 2));
    border-inline: 1px solid #e6d6c5;
    box-shadow: 0 0 0 100vmax rgba(43, 32, 24, .48);
  }
  .copy-sheet { width: min(100%, 550px); margin-inline: auto; }
}
@media (min-width: 900px) and (min-height: 640px) {
  .nail-detail {
    display: grid;
    grid-template-columns: minmax(0, 1.1fr) minmax(0, .9fr);
    grid-template-rows: auto minmax(0, 1fr);
    gap: 10px 14px;
    padding: 0 16px 16px;
  }
  .detail-topbar { grid-column: 1 / -1; padding-inline: 0; padding-bottom: 3px; }
  .detail-stage { --detail-nail-height: clamp(174px, 29vh, 255px); margin: 0; }
  .detail-panel { height: auto; border: 1px solid #ecdccd; border-radius: 22px; }
}
/* #endif */
.magnet-list .material-chip { padding:0 4px; width:100% }
</style>
