<template>
  <view v-if="nail.ornaments?.length" class="charm-settings">
    <text class="panel-section-note">{{ picked?.group ? '拖动整组 · 拆分后可单独移动' : '拖动定位 · 双指缩放旋转' }}</text>
    <view class="charm-list">
      <button v-for="(item, i) in nail.ornaments" :key="i" :class="{ picked: selectedOrnament === i }"
        @tap="selectedOrnament = i">{{ i + 1 }} · {{ ORNAMENTS[item.kind] }}</button>
    </view>
    <template v-if="picked">
      <view class="charm-setting">
        <text>大小</text>
        <slider :value="picked.size" :min="12" :max="54" :block-size="16" activeColor="#996940"
          @changing="previewSlider('size', $event)" @change="commitSlider('size', $event)" />
        <text>{{ sliderPreview?.size ?? picked.size }}%</text>
      </view>
      <view class="charm-setting">
        <text>角度</text>
        <slider :value="picked.angle" :min="-180" :max="180" :block-size="16" activeColor="#996940"
          @changing="previewSlider('angle', $event)" @change="commitSlider('angle', $event)" />
        <text>{{ sliderPreview?.angle ?? picked.angle }}°</text>
      </view>
      <view class="charm-groups">
        <button v-for="tone in tones" :key="tone.name" class="material-chip" :class="{active:picked.tone === tone.value}" @tap="changeTone(tone.value)">{{ tone.name }}</button>
      </view>
      <view class="charm-groups">
        <button class="material-chip" @tap="duplicateItem">复制</button>
        <button class="material-chip" @tap="mirrorItem">镜像</button>
        <button class="material-chip" @tap="reorder(true)">置顶</button>
        <button class="material-chip" @tap="reorder(false)">置底</button>
        <button v-if="picked.group" class="material-chip" @tap="splitGroup">拆分组合</button>
        <button class="material-chip" @tap="toggleFavorite(picked.kind)">{{ favorites.includes(picked.kind) ? '取消收藏' : '收藏' }}</button>
        <button class="charm-delete" @tap="removeOrnament">删除所选</button>
        <button class="material-chip" @tap="clearItems">清空本甲</button>
      </view>
    </template>
  </view>
  <template v-if="charmTrayOpen">
    <view class="charm-groups">
      <button class="material-chip" :class="{active:charmGroup === -1}" @tap="charmGroup = -1">收藏</button>
      <button class="material-chip" :class="{active:charmGroup === -2}" @tap="charmGroup = -2">最近</button>
      <button class="material-chip" :class="{active:charmGroup === -3}" @tap="charmGroup = -3">组合</button>
      <button v-for="(group, index) in ORNAMENT_GROUPS"  :key="group.id" class="material-chip"
        :class="{ active: charmGroup === index }" @tap="charmGroup = index">{{ group.label }}</button>
    </view>
    <text v-if="charmGroup !== -3 && !shownKinds.length" class="panel-section-note">还没有饰品，选中甲面饰品后可收藏</text>
    <view v-if="charmGroup !== -3" class="charm-tray">
      <button v-for="kind in shownKinds" :key="kind" class="charm-choice"
        :disabled="(nail.ornaments?.length || 0) >= ORNAMENT_LIMIT" @tap="addOrnament(kind)">
        <view class="charm-sample"><OrnamentGlyph :kind="kind" /></view>
        <text>{{ ORNAMENTS[kind] }}</text>
      </button>
    </view>
    <view v-else class="charm-presets">
      <text>一键组合</text>
      <button v-for="preset in ORNAMENT_PRESETS" :key="preset.id" class="material-chip"
        :disabled="(nail.ornaments?.length || 0) + preset.items.length > ORNAMENT_LIMIT"
        @tap="appendOrnaments(preset.items)">
        <view class="set-preview">
          <view v-for="(part,i) in preset.items" :key="i" :style="{position:'absolute',left:part.x+'%',top:part.y+'%',width:part.size+'%',transform:'translate(-50%,-50%) rotate('+part.angle+'deg)'}">
            <OrnamentGlyph :kind="part.kind"/>
          </view>
        </view>{{ preset.label }}</button>
    </view>
  </template>
  <view v-if="nail.decor && nail.decor !== 'none'" class="legacy-decor">
    <text>旧版装饰 · {{ DECOR_META[nail.decor] }}</text>
    <button class="legacy-delete" @tap="removeLegacyDecor">清除旧版装饰</button>
  </view>
</template>
<script setup lang="ts">
import { useEditorContext } from '../../composables/useNailEditor'
const { DECOR_META, ORNAMENTS, ORNAMENT_GROUPS, ORNAMENT_LIMIT, ORNAMENT_PRESETS, addOrnament, appendOrnaments, changeTone, charmGroup, charmTrayOpen, clearItems, commitSlider, duplicateItem, favorites, mirrorItem, nail, picked, preview, previewSlider, removeLegacyDecor, removeOrnament, reorder, selectedOrnament, shownKinds, sliderPreview, splitGroup, toggleFavorite, tones } = useEditorContext()
import OrnamentGlyph from '../OrnamentGlyph.vue'
</script>

<style scoped>
.charm-toolbar { display:flex; flex:none; align-items:center; gap:8px; padding:8px 0 5px; }
.charm-toolbar button, .charm-delete, .legacy-delete { margin:0; padding:7px 10px; border-radius:9px; font-size:12px; line-height:1.5; }
.charm-toolbar .charm-add { background:#513829; color:#fff5e9; }
.charm-delete, .legacy-delete { background:#f4e5dc; color:#833f34; }
.charm-delete { align-self: flex-end; margin-top: 4px; }
.charm-count { margin-right:auto; color:#725745; font-size:11px; }
.charm-toolbar button::after, .charm-delete::after, .legacy-delete::after { border:0; }
.charm-choice[disabled] { opacity:.46; }
.charm-groups, .charm-presets, .detail-family-row { display:flex; align-items:center; gap:5px; margin:0 0 8px; }
.material-chip { flex:none; margin:0; padding:5px 9px; color:#674a36; background:#f0e3d5; font-size:11px; line-height:1.5; border-radius:20px; }
.material-chip.active { color:#fff8e9; background:#68432e; }
.material-chip[disabled] { opacity:.46; }
.material-chip::after { border:0; }
.charm-presets { flex-wrap:wrap; color:#674a36; font-size:11px; }
.charm-tray { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:6px; margin-bottom:8px; }
.charm-choice, .charm-list button { margin:0; padding:5px 2px; border-radius:9px; background:#f4e9dc; color:#513a2a; font-size:11px; line-height:1.5; }
.charm-choice::after, .charm-list button::after { border:0; }
.charm-sample { width:27px; height:27px; margin:0 auto 3px; }
.charm-settings { display:flex; flex-direction:column; background:#fcf3e9; border:1px solid #edddce; border-radius:13px; padding:9px; margin-bottom:9px; }
.charm-list, .charm-setting { display:flex; align-items:center; gap:5px; }
.charm-list { flex-wrap:wrap; margin-bottom:4px; }
.charm-list button { padding:4px 7px; }
.charm-list .picked { background:#68432e; color:#fff7e9; }
.charm-setting { font-size:12px; color:#674c38; }
.charm-setting slider { flex:1; min-width:0; margin:4px 9px; }
.charm-setting text:last-child { min-width:36px; text-align:right; }
.legacy-decor { display:flex; align-items:center; justify-content:space-between; gap:8px; margin:0 0 9px; color:#674c38; font-size:12px; }
.detail-close::after, .detail-history-btn::after, .copy-close::after,
.detail-scope-tab::after, .zoom-btn::after, .panel-footer button::after { border: 0; }
.detail-scope-tab.active { background: #ead9c5; color: #4e3426; font-weight: 650; }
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

.copy-finger.disabled {
  opacity: 0.38;
}

/* #ifdef H5 */
/* #endif */
.magnet-list .material-chip { padding:0 4px; width:100% }
.charm-groups { flex-wrap:wrap }
.charm-tray { grid-template-columns:repeat(4,minmax(0,1fr)) }
.charm-sample { width:38px; height:38px }
.charm-presets { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)) }
.charm-presets text { grid-column:1/-1 }
.set-preview { position:relative; width:54px; height:68px; margin:auto; background:#fff9f1; border-radius:40% }
</style>
