<template>
  <view class="jewel" :class="{ tilted: tilt }">
    <image class="face" mode="aspectFit" :src="source" :style="{ transform: flip ? 'scaleX(-1)' : 'none' }"/>
  </view>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import type { NailOrnament } from '../types'
const props = defineProps<Pick<NailOrnament,'kind'|'tone'|'flip'> & { tilt?: boolean }>()
const source = computed(() => '/static/jewels/' + props.kind + (props.tone ? '-' + props.tone : '') + '.png')
</script>

<style scoped>
.jewel { position:relative; width:100%; height:0; padding-bottom:100%; box-sizing:content-box; pointer-events:none }
.face { position:absolute; top:0; left:0; width:100%; height:100% }
.jewel::before { content:''; position:absolute; inset:54% 8% 0; background:radial-gradient(ellipse,#37202148,transparent 68%) }
.tilted::after { content:''; position:absolute; left:27%; top:24%; width:23%; height:23%; background:radial-gradient(ellipse,#fff,transparent 68%); animation:glint 1.1s ease-out }
@keyframes glint { from { transform:translateX(-45%); opacity:0 } 50% { opacity:1 } to { transform:translateX(85%); opacity:0 } }
.tilted::after { animation-fill-mode:both }
</style>
