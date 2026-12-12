<template>
  <nav v-if="total > limit" class="list-pages" aria-label="分页">
    <span>第 {{ page }} / {{ lastPage }} 页 · 共 {{ total }} 条</span>
    <button type="button" class="ghost-button" :disabled="busy || page <= 1" @click="$emit('change', page - 1)">上一页</button>
    <button type="button" class="ghost-button" :disabled="busy || page >= lastPage" @click="$emit('change', page + 1)">下一页</button>
  </nav>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({ page: Number, total: Number, limit: Number, busy: Boolean })
defineEmits(['change'])
const lastPage = computed(() => Math.max(1, Math.ceil(props.total / props.limit)))
</script>

<style scoped>
.list-pages button {
  border: 1px solid var(--line);
  border-radius: 9px;
  padding: 8px 12px;
  background: var(--paper);
  color: var(--ink);
  cursor: pointer;
}
.list-pages button:disabled { opacity: .5; cursor: default; }
</style>
