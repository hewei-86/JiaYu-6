<template>
  <view class="detail-stage">
    <view class="detail-scope">
      <button v-for="option in scopeOptions" :key="option.id" class="detail-scope-tab"
        :class="{ active: s.studioScope === option.id }" :aria-pressed="s.studioScope === option.id"
        @tap="switchScope(option.id)">{{ option.label }}</button>
    </view>
    <view class="stage-center">
      <view class="detail-nail" :class="{ 'detail-nail-fixed': fixedStyle }" :style="{ transform: `scale(${zoom})` }">
        <NailView :design="displayNail" :tilt="tilt" :shape="s.currentLook.shape" variant="design" fill
          :editable="panelTab === 'decor'" :selected-ornament="selectedOrnament"
          @select-ornament="selectedOrnament = $event" @drag-start="snapshot" @move-ornament="moveOrnament" @pinch="pinchItem" />
        <view v-if="magnetic" class="magnet-pad"
          @touchstart.stop.prevent="startBeam" @touchmove.stop.prevent="moveBeam" @touchend="stopBeam" @touchcancel="stopBeam"
          @mousedown.stop.prevent="startBeam" @mousemove="moveBeam" @mouseup="stopBeam" @mouseleave="stopBeam"/>
      </view>
    </view>
    <view class="stage-bottom">
      <view class="stage-caption">
        <text class="stage-caption-title">{{ fixedStyle?.name ?? nail.color.name }}</text>
        <text class="stage-caption-meta">{{ fixedStyle ? '固定款式' : `${nail.color.code} · ${finishLabel} · ${shapeLabel}` }}</text>
      </view>
      <view class="zoom-control">
        <button class="zoom-btn" aria-label="缩小甲片" @tap="zoomOut">−</button>
        <text>{{ Math.round(zoom * 100) }}%</text>
        <button class="zoom-btn" aria-label="放大甲片" @tap="zoomIn">+</button>
      </view>
    </view>
  </view>

</template>
<script setup lang="ts">
import { useEditorContext } from '../../composables/useNailEditor'
const { displayNail, finishLabel, fixedStyle, magnet, magnetic, moveOrnament, nail, panelTab, pinchItem, preview, s, scopeOptions, selectedOrnament, setMagnet, shapeLabel, snapshot, switchScope, tilt, zoom, zoomIn, zoomOut } = useEditorContext()
import NailView from '../NailView.vue'
import { useMagnetGesture } from '../../composables/useMagnetGesture'
const {startBeam,moveBeam,stopBeam}=useMagnetGesture(magnet,preview,tilt,magnetic,setMagnet)
</script>

<style scoped>
.detail-families { width:100%; white-space:nowrap; }
.material-chip.active { color:#fff8e9; background:#68432e; }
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
.detail-scope-tab {
  margin: 0;
  padding: 0 9px;
  min-width: 44px;
  border-radius: 16px;
  background: transparent;
  color: #6e513d;
  font-size: 11px;
  line-height: 27px;
}
.detail-scope-tab.active { background: #ead9c5; color: #4e3426; font-weight: 650; }
.stage-center { flex: 1; min-height: 0; display: flex; align-items: center; justify-content: center; }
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
.detail-nail-fixed::before {
  inset: 12% 23% 6%;
  box-shadow: 7px 11px 19px rgba(67, 42, 27, .22);
}
.stage-bottom { flex: none; display: flex; justify-content: space-between; align-items: flex-end; gap: 8px; }
.stage-caption { min-width: 0; display: flex; flex-direction: column; gap: 4px; }
.stage-caption-title {
  font-family: 'Noto Serif SC', 'Songti SC', Georgia, serif;
  font-size: 16px;
  font-weight: 700;
  line-height: 1.15;
}
.stage-caption-meta { color: #725640; font-size: 11px; line-height: 1.25; }
.zoom-control {
  flex: none;
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 1px 3px;
  border: 1px solid #e5d3bf;
  border-radius: 20px;
  background: #fcf6ed;
  color: #614533;
  font-size: 11px;
  font-variant-numeric: tabular-nums;
}
.zoom-control text { min-width: 32px; text-align: center; }
.zoom-btn {
  width: 31px;
  margin: 0;
  padding: 0;
  border-radius: 50%;
  background: transparent;
  color: #654631;
  font-size: 16px;
  line-height: 33px;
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
.panel-tab.active { background: #fffaf3; color: #4c3123; box-shadow: 0 1px 3px #5f3e231f; font-weight: 700; }

.shape-cell.active {
  border-color: #241b16;
  background: #fffaf2;
}

.color-cell.active .color-swatch {
  outline: 1.5px solid #241b16;
  outline-offset: 2px;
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
.magnet-pad { position:absolute; inset:0; z-index:12; touch-action:none; cursor:crosshair }
.magnet-controls { font-size:12px; color:#80593f; padding:4px 0 18px }
.magnet-list { display:grid; grid-template-columns:repeat(4,1fr); gap:5px; margin:8px 0 }
.magnet-list .material-chip { padding:0 4px; width:100% }
.magnet-slider,.magnet-actions { display:flex; align-items:center; justify-content:space-between; gap:6px }
.magnet-slider text { width:36px }
.magnet-actions { margin-top:10px }
</style>
