<template>
  <view v-if="!fixedStyle && panelTab === 'decor'" class="charm-toolbar">
    <button class="charm-add" :aria-expanded="charmTrayOpen" @tap="charmTrayOpen = !charmTrayOpen">
      {{ charmTrayOpen ? '收起素材' : '＋ 添加饰品' }}
    </button>
    <text class="charm-count">{{ nail.ornaments?.length || 0 }} / {{ ORNAMENT_LIMIT }}</text>
  </view>

</template>
<script setup lang="ts">
import { useEditorContext } from '../../composables/useNailEditor'
const { ORNAMENT_LIMIT, charmTrayOpen, fixedStyle, nail, panelTab } = useEditorContext()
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

/* #ifdef H5 */
/* #endif */
.charm-groups { flex-wrap:wrap }
.charm-tray { grid-template-columns:repeat(4,minmax(0,1fr)) }
.charm-sample { width:38px; height:38px }
.charm-presets { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)) }
.charm-presets text { grid-column:1/-1 }
</style>
