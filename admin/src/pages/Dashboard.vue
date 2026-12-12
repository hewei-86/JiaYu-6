<template>
  <section class="view overview-view">
    <section class="panel ops-inbox" aria-labelledby="ops-inbox-title">
      <div class="ops-inbox-heading">
        <h2 id="ops-inbox-title" class="serif">运营待办</h2>
        <time class="muted">{{ todayLabel }}</time>
      </div>
      <div class="ops-queues">
        <button type="button" class="ops-queue" @click="switchView('salon')">
          <span class="ops-queue-label">商家入驻待审核</span>
          <strong class="ops-count">{{ overview?.stats.pending_merchants ?? '—' }}</strong>
          <span class="ops-queue-link">打开审核队列 <span aria-hidden="true">›</span></span>
        </button>
        <button type="button" class="ops-queue" @click="openPendingReports">
          <span class="ops-queue-label">社区举报待处理</span>
          <strong class="ops-count">{{ overview?.stats.pending_reports ?? '—' }}</strong>
          <span class="ops-queue-link">打开举报队列 <span aria-hidden="true">›</span></span>
        </button>
      </div>
    </section>

    <div v-if="overview" class="stat-grid">
      <article v-for="stat in statCards" :key="stat.key" class="stat-card">
        <div class="stat-card-top">
          <span class="stat-icon">{{ stat.icon }}</span>
          <span class="stat-label">{{ stat.label }}</span>
        </div>
        <div class="stat-value serif">{{ stat.value }}</div>
        <div class="stat-foot">{{ stat.note }}</div>
      </article>
    </div>

    <div class="overview-columns">
      <KnowledgeBase />

      <article class="panel quick-panel">
        <div class="panel-head">
          <div>
            <div class="panel-kicker mono">QUICK ACTIONS</div>
            <h3 class="serif">日常维护</h3>
          </div>
        </div>
        <button class="quick-row" @click="switchView('colors')">
          <span class="quick-icon">◌</span>
          <span class="quick-copy">
            <strong>维护颜色库</strong>
            <small>编辑色号、色系与上下架状态</small>
          </span>
          <span class="quick-arrow">→</span>
        </button>
        <button class="quick-row" @click="switchView('logs')">
          <span class="quick-icon">✧</span>
          <span class="quick-copy">
            <strong>查看操作记录</strong>
            <small>登录、内容处理、颜色变更均有记录</small>
          </span>
          <span class="quick-arrow">→</span>
        </button>
      </article>
    </div>

    <article class="panel recent-panel">
      <div class="panel-head">
        <div>
          <div class="panel-kicker mono">RECENT ACTIVITY</div>
          <h3 class="serif">最近操作</h3>
        </div>
        <button class="text-button" @click="switchView('logs')">查看全部 →</button>
      </div>
      <div v-if="overview?.recent_audits?.length" class="activity-list">
        <div v-for="log in overview.recent_audits" :key="log.id" class="activity-row">
          <span class="activity-dot"></span>
          <span class="activity-action">{{ actionLabel(log.action) }}</span>
          <span class="activity-target mono">{{ log.target_type }} / {{ log.target_id || '—' }}</span>
          <span class="activity-time">{{ formatTime(log.created_at) }}</span>
        </div>
      </div>
      <div v-else class="empty-block">还没有操作记录。</div>
    </article>
  </section>
</template>
<script setup>
import KnowledgeBase from './KnowledgeBase.vue'
import { useAdminPage } from '../services/context'
const { actionLabel, colors, formatTime, logs, openPendingReports, overview, statCards, switchView, todayLabel } = useAdminPage()
</script>
