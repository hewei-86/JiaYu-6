<template>
  <section class="view">
    <section class="panel monitor">
      <div class="toolbar">
        <h2 class="toolbar-title serif">系统监控</h2>
        <button class="primary-button small" :disabled="busy" @click="refresh">{{ busy ? '读取中…' : '刷新指标' }}</button>
      </div>
      <p v-if="failure" role="alert">{{ failure }}</p>
      <template v-if="metrics">
        <div class="metrics">
          <div v-for="[label, value] in rows" :key="label"><span>{{ label }}</span><strong>{{ value }}</strong></div>
        </div>
        <small>请求、短信及模型调用从本进程 {{ new Date(metrics.since*1000).toLocaleString() }} 启动起统计。P95 取最近 2048 次请求，含流式响应。试戴成功率按库内已结束任务统计。费用按配置单价估算，实际以平台账单为准。</small>
      </template>
    </section>
    <div class="toolbar">
      <div>
        <div class="toolbar-title serif">操作记录</div>
        <div class="toolbar-sub">只读审计日志，所有高风险操作都记录操作人、时间与对象。</div>
      </div>
      <div class="toolbar-spacer"></div>
      <span class="table-caption">共 {{ pages.logs.total }} 条记录</span>
    </div>

    <div class="table-card">
      <table>
        <thead>
          <tr>
            <th>时间</th>
            <th>操作</th>
            <th>对象</th>
            <th>管理员</th>
            <th>IP</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="log in logs" :key="log.id">
            <td class="mono cell-muted">{{ formatDateTime(log.created_at) }}</td>
            <td><span class="audit-action">{{ actionLabel(log.action) }}</span></td>
            <td class="mono">{{ log.target_type || '—' }} / {{ log.target_id || '—' }}</td>
            <td>#{{ log.admin_id }}</td>
            <td class="mono cell-muted">{{ log.ip || '—' }}</td>
          </tr>
        </tbody>
      </table>
      <div v-if="!logs.length" class="empty-block">还没有操作记录。</div>
    </div>
    <PageControls v-bind="pages.logs" @change="goToPage('logs', $event)" />
  </section>
</template>
<script setup>
import PageControls from '../components/PageControls.vue'
import { useAdminPage } from '../services/context'
const { handleError, actionLabel, formatDateTime, goToPage, logs, pages } = useAdminPage()
import { computed, onMounted, ref } from 'vue'
import { request } from '../api'
const metrics = ref(null), busy = ref(false), failure = ref('')
async function refresh() {
  if (busy.value) return
  busy.value = true
  failure.value = ''
  try {
    metrics.value = await request('/admin/metrics/system')
  } catch (error) {
    failure.value = '监控读取失败，请刷新重试'
    handleError(error)
  } finally { busy.value = false }
}
const display = (value, suffix='') => value == null ? '暂无数据' : value + suffix
const rows = computed(() => {
  const m = metrics.value
  return [
    ['API 请求', m.requests],['服务错误率 · 5xx', display(m.error_rate,'%')],['P95 耗时',display(m.p95_ms,' ms')],
    ['顾问 / 试戴 / 向量调用',[m.advisor,m.tryon,m.embedding].join(' / ')],
    ['试戴成功率',display(m.tryon_success,'%')],['排队 / 处理中',m.queued+' / '+m.processing],
    ['模型费用估算',m.estimated_fen == null ? '未配置' : '¥'+(m.estimated_fen/100).toFixed(2)],
    ['索引待处理 / 失败',m.index_pending+' / '+m.index_failed],['短信提交成功率',display(m.sms_success,'%')],
    ['数据库占用 / 基础连接数',display(m.pool_busy)+' / '+display(m.pool_size)],['磁盘占用',display(m.disk_percent,'%')]
  ]
})
onMounted(refresh)
</script>
<style scoped>
.monitor { padding:20px; margin-bottom:22px }
.metrics { display:grid; grid-template-columns:repeat(auto-fit,minmax(150px,1fr)); gap:16px; margin:16px 0 }
.metrics strong { display:block; font-size:20px; margin-top:6px }
.metrics span, small { color:#79594c; font-size:12px }
</style>
