<template>
  <article class="panel index-panel">
    <div class="panel-head">
      <div>
        <div class="panel-kicker mono">RAG INDEX</div>
        <h3 class="serif">社区知识库</h3>
      </div>
      <span class="soft-pill">{{ overview?.stats.index_pending || 0 }} 待处理</span>
    </div>
    <div class="index-summary">
      <div class="index-number serif">{{ overview?.stats.index_done || 0 }}</div>
      <div class="index-copy">
        <span>条公开作品已进入检索索引</span>
        <span class="muted">文本检索演示模式 · Qdrant 接入位预留</span>
      </div>
    </div>
    <div class="index-progress">
      <div class="progress-track">
        <div class="progress-fill" :style="{ width: indexPercent + '%' }"></div>
      </div>
      <span class="mono">{{ indexPercent }}% HEALTHY</span>
    </div>
    <div class="panel-actions">
      <button class="primary-button small" :disabled="rebuilding" @click="rebuildIndex">
        {{ rebuilding ? '重建中…' : '重建社区索引' }}
      </button>
      <span class="panel-hint">只处理公开、已发布的帖子</span>
    </div>
  </article>
</template>
<script setup>
import { useAdminPage } from '../services/context'
const { indexPercent, overview, rebuildIndex, rebuilding } = useAdminPage()
</script>
