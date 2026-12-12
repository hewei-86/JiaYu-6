<template>
  <view class="material-picker">
    <view class="material-grid">
      <button v-for="item in MATERIALS" :key="item.id" class="material-option"
        :class="{ active: selected === item.id }" :aria-pressed="selected === item.id" @tap="emit('select', item.id)">
        <view class="material-sample">
          <NailView :design="{ color: item.color, finish: item.color.finish, decor: 'none', material: item.id }"
            shape="squoval" variant="fill" />
        </view>
        <view class="material-text">
          <text class="material-name">{{ item.color.name }}</text>
          <text class="material-note">{{ item.note }}</text>
        </view>
      </button>
    </view>
    <button v-if="removable" class="material-remove" @tap="emit('remove')">清除材质纹理</button>
  </view>
</template>

<script setup lang="ts">
import NailView from '../NailView.vue'
import { MATERIALS } from '../../data/nailMaterials'
import type { NailMaterial } from '../../types'

defineProps<{ selected?: NailMaterial; removable?: boolean }>()
const emit = defineEmits<{
  (event: 'select', material: NailMaterial): void
  (event: 'remove'): void
}>()
</script>

<style scoped>
.material-picker { padding: 6px 0; }
.material-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 7px; }
.material-option {
  width: 100%;
  box-sizing: border-box;
  margin: 0;
  padding: 8px 6px 8px 8px;
  display: flex;
  align-items: center;
  gap: 7px;
  border: 1px solid #e6d5c6;
  border-radius: 14px;
  background: #f6ede4;
  color: #5b4233;
  text-align: left;
  line-height: 1.4;
}
.material-option.active { background: #f4e7d6; border-color: #a57750; }
.material-option::after, .material-remove::after { border: 0; }
.material-sample { flex: none; width: 26px; height: 42px; }
.material-text { min-width: 0; }
.material-name, .material-note { display: block; }
.material-name { font-size: 12px; font-weight: 650; }
.material-note { margin-top: 3px; color: #795d49; font-size: 10px; }
.material-remove {
  width: fit-content;
  margin: 8px 0 0;
  padding: 6px 10px;
  border: 1px solid #dfc8b4;
  border-radius: 12px;
  background: transparent;
  color: #6e4b34;
  font-size: 12px;
  line-height: 1.4;
}
</style>
