<template>
  <dl class="review-balances">
    <div><dt>免费试戴余额</dt><dd>{{ reviewData.free_remaining }} 次</dd></div>
    <div><dt>会员试戴余额</dt><dd>{{ reviewData.member_remaining }} 次</dd></div>
    <div><dt>有效期至</dt><dd>{{ formatDateTime(reviewData.expires_at) }}</dd></div>
  </dl>
  <h4>最近 10 笔会员订单</h4>
  <ul v-if="reviewData.orders.length" class="review-orders">
    <li v-for="order in reviewData.orders" :key="order.id">
      <strong>{{ order.payment_method === 'alipay_sandbox' ? '支付宝沙箱' : '模拟支付' }} · {{ labels[order.lifecycle] }}</strong>
      <span>¥{{ (order.price_cents / 100).toFixed(2) }} · {{ formatDateTime(order.created_at) }}</span>
      <button v-if="order.payment_method==='alipay_sandbox' && order.status==='pending'" :disabled="busy" @click="reconcile(order.id)">查询并对账</button>
    </li>
  </ul>
  <p v-else class="cell-muted">暂无会员订单。</p>
  <p v-if="message" role="status">{{ message }}</p>
</template>
<script setup>
import { useAdminPage } from '../services/context'
const { formatDateTime, review, reviewData } = useAdminPage()
import { ref } from 'vue'
import { request } from '../api'
const labels = { awaiting_payment:'待支付', active:'已开通', expired:'已到期', closed:'已关闭' }
const busy = ref(false), message = ref('')
async function reconcile(id) {
  if (busy.value) return
  const target = review.value
  busy.value = true
  try {
    const result = await request('/admin/membership/orders/'+id+'/reconcile', {method:'POST'})
    const data = await request('/admin/users/'+target.item.id+'/membership')
    if (review.value === target) {
      reviewData.value = data
      message.value = '查单结果 · '+labels[result.lifecycle]
    }
  } catch (error) {
    message.value=error.message || '查询失败，请重试'
  } finally { busy.value=false }
}
</script>
