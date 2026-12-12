<template>
  <section class="view">
    <div class="toolbar">
      <div>
        <div class="toolbar-title serif">甲油胶颜色库</div>
        <div class="toolbar-sub">颜色会出现在用户的创作台，色号会进入作品配方。</div>
      </div>
      <div class="toolbar-spacer"></div>
      <span class="table-caption">显示 {{ filteredColors.length }} / {{ colors.length }} 个色号</span>
      <button class="primary-button small" @click="openColorModal()">＋ 新增颜色</button>
    </div>
    <div class="list-filters">
      <input v-model="colorQuery" aria-label="搜索色号或名称" placeholder="搜索色号或名称" />
      <label>色系 <select v-model="colorFamily"><option value="">全部</option><option v-for="(label, value) in colorFamilies" :key="value" :value="value">{{ label }}</option></select></label>
      <label>材质 <select v-model="colorFinish"><option value="">全部</option><option v-for="(label, value) in finishes" :key="value" :value="value">{{ label }}</option></select></label>
      <label>状态 <select v-model="colorStatus"><option value="">全部</option><option value="active">上架</option><option value="hidden">下架</option></select></label>
    </div>

    <div class="color-grid-card">
      <div v-for="color in filteredColors" :key="color.id" class="color-admin-card">
        <ColorSwatch :hex="color.hex" :finish="color.finish" />
        <div class="color-admin-copy">
          <div class="color-code mono">{{ color.code }}</div>
          <div class="cell-title">{{ color.name }}</div>
          <div class="color-family">{{ familyLabel(color.color_family) }} · {{ finishLabel(color.finish) }}</div>
          <div v-if="color.is_new" class="color-new">本期新色</div>
        </div>
        <div class="color-admin-actions">
          <span class="status-badge" :class="`status-${color.status}`">{{ color.status === 'active' ? '上架' : '下架' }}</span>
          <div class="color-buttons">
            <button class="table-button" @click="openColorModal(color)">编辑</button>
            <button class="table-button" @click="toggleColorStatus(color)">
              {{ color.status === 'active' ? '下架' : '上架' }}
            </button>
          </div>
        </div>
      </div>
    </div>
    <div v-if="!filteredColors.length" class="empty-block">没有符合条件的色号。</div>
  </section>
</template>
<script setup>
import ColorSwatch from '../components/ColorSwatch.vue'
import { useAdminPage } from '../services/context'
const { admin, colorFamilies, colorFamily, colorFinish, colorQuery, colorStatus, colors, familyLabel, filteredColors, finishLabel, finishes, openColorModal, toggleColorStatus } = useAdminPage()
</script>
