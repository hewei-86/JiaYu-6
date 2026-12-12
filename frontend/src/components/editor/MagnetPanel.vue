<template>
  <view  class="magnet-controls">
    <text>{{ magnetic ? '拖动甲面定位磁光 · 松手保留位置' : '选择光效替换当前材质' }}</text>
    <view class="magnet-list">
      <button v-for="(name,i) in magnetStyles" :key="name" class="material-chip"
        :class="{ active: magnetic && magnet.kind === i }" @tap="setMagnet(preset(i))">{{ name }}</button>
    </view>
    <template v-if="magnetic">
      <view v-for="field in sliders" :key="field.key" class="magnet-slider">
        <text>{{ field.name }}</text>
        <slider style="flex:1" activeColor="#976745" backgroundColor="#e3d8cc" :block-size="16"
          :min="field.key === 'width' ? 10 : 0" :max="field.key === 'angle' ? 360 : 100"
          :value="magnet[field.key]" @changing="slideBeam(field.key,$event,false)" @change="slideBeam(field.key,$event,true)"/>
        <text>{{ magnet[field.key] }}{{ field.key === 'angle' ? '°' : '%' }}</text>
      </view>
      <view class="magnet-actions">
        <button class="material-chip" @tap="setMagnet(preset(magnet.kind))">恢复默认</button>
        <button class="material-chip" @tap="spreadBeam(false)">应用本手</button>
        <button class="material-chip" @tap="spreadBeam(true)">应用十指</button>
      </view>
    </template>
  </view>

</template>
<script setup lang="ts">
import { preset } from '../../utils/magnet'
import { useEditorContext } from '../../composables/useNailEditor'
const { magnet, magnetStyles, magnetic, setMagnet, slideBeam, sliders, spreadBeam } = useEditorContext()
</script>

<style scoped>
.material-chip { flex:none; margin:0; padding:5px 9px; color:#674a36; background:#f0e3d5; font-size:11px; line-height:1.5; border-radius:20px; }
.material-chip.active { color:#fff8e9; background:#68432e; }
.material-chip[disabled] { opacity:.46; }
.material-chip::after { border:0; }
.detail-scope-tab.active { background: #ead9c5; color: #4e3426; font-weight: 650; }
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

/* #ifdef H5 */
/* #endif */
.magnet-pad { position:absolute; inset:0; z-index:12; touch-action:none; cursor:crosshair }
.magnet-controls { font-size:12px; color:#80593f; padding:4px 0 18px }
.magnet-list { display:grid; grid-template-columns:repeat(4,1fr); gap:5px; margin:8px 0 }
.magnet-list .material-chip { padding:0 4px; width:100% }
.magnet-slider,.magnet-actions { display:flex; align-items:center; justify-content:space-between; gap:6px }
.magnet-slider text { width:36px }
.magnet-actions { margin-top:10px }
</style>
