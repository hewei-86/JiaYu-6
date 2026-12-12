<template>
  <view class="membership-overlay" @tap="close">
    <view class="membership-sheet" @tap.stop>
      <view class="membership-header">
        <text class="membership-heading">会员中心</text>
        <button class="member-close ui-icon-button" aria-label="关闭会员中心" :disabled="busy" @tap="close">关闭</button>
      </view>

      <scroll-view scroll-y class="membership-body">
        <view class="membership-content">
          <view v-if="summary" class="membership-plan">
            <view class="plan-heading">
              <text class="plan-name">甲语会员</text>
              <text v-if="summary.active" class="plan-status">已开通</text>
            </view>
            <view class="plan-price"><text>{{ price(summary.plan.price_cents) }}</text><text>/ {{ summary.plan.duration_days }} 天</text></view>
            <text class="plan-detail">含 {{ summary.plan.tryons }} 次 AI 试戴 · 到期手动续费</text>
            <text v-if="summary.expires_at" class="plan-detail membership-expiry">有效期至 {{ formatDate(summary.expires_at) }}</text>
          </view>

          <view v-if="summary" class="quota-grid">
            <view class="quota-item"><text>免费剩余</text><text class="quota-balance">{{ summary.free_remaining }} 次</text></view>
            <view class="quota-item"><text>会员剩余</text><text class="quota-balance">{{ summary.member_remaining }} 次</text></view>
          </view>

          <view v-if="summary" class="membership-notes">
            <text>试戴优先使用会员次数，生成失败会退回原来的次数。</text>
            <text>当期会员次数到期清零，已保存的作品可继续查看。</text>
          </view>

          <text v-if="error" class="member-error" role="alert">{{ error }}</text>
          <text v-else-if="!summary && busy" class="member-status" role="status">正在加载会员信息…</text>
          <view v-if="summary?.alipay_sandbox_enabled && webCheckout" class="simulation-box">
            <text class="simulation-note">支付宝沙箱 · 使用测试余额</text>
            <button v-if="!summary.active" class="member-primary" :disabled="busy" @tap="startSandbox">
              {{ busy ? '处理中…' : sandboxOrder ? '继续前往支付宝沙箱' : '前往支付宝沙箱' }}
            </button>
            <button v-if="sandboxOrder" class="member-retry" :disabled="busy" @tap="checkSandbox">查询支付结果</button>
            <text v-if="paymentStatus" class="member-status" role="status">{{ paymentStatus }}</text>
          </view>
          <text v-else-if="summary?.alipay_sandbox_enabled && !summary.active" class="member-status">请在电脑浏览器完成支付宝沙箱支付。</text>
          <view v-else-if="summary?.simulation_enabled" class="simulation-box">
            <text class="simulation-note">本地模拟支付 · 不会扣款</text>
            <button v-if="!summary.active" class="member-primary" :disabled="busy" @tap="checkout">
              {{ busy ? '处理中…' : pendingOrder ? '确认模拟支付' : '创建模拟订单' }}
            </button>
          </view>
          <text v-else-if="summary && !summary.active" class="member-status">会员购买暂未开放。</text>
          <button v-if="error" class="member-retry" :disabled="busy" @tap="refresh">重新加载</button>

          <view v-if="summary?.orders.length" class="membership-orders">
            <text class="orders-heading">订单记录</text>
            <view v-for="order in summary.orders" :key="order.id" class="order-row">
              <view class="order-copy">
                <text>{{ orderLabel(order) }}</text>
                <text class="order-time">{{ formatDate(order.paid_at || order.created_at) }}</text>
              </view>
              <text>{{ price(order.price_cents) }}</text>
            </view>
          </view>
        </view>
      </scroll-view>
    </view>
  </view>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import {
  checkAlipaySandboxPayment, createMembershipOrder, getMembership, simulateMembershipPayment, startAlipaySandboxPayment,
  type MembershipOrder, type MembershipSummary,
} from '../../services/api'

const emit = defineEmits<{ (event: 'close'): void }>()
const summary = ref<MembershipSummary | null>(null)
const busy = ref(false)
const error = ref('')
const paymentStatus = ref('')
const pendingOrder = computed(() => summary.value?.orders.find(order => order.status === 'pending' && order.payment_method === 'simulation'))
const sandboxOrder = computed(() => summary.value?.orders.find(order => order.status === 'pending' && order.payment_method === 'alipay_sandbox'))
let webCheckout = false
// #ifdef H5
webCheckout = true
// #endif

function orderLabel(order: MembershipOrder) {
  if (order.lifecycle === 'expired') return '已支付 · 会员已到期'
  if (order.payment_method === 'simulation' && order.status === 'closed') return '模拟订单已过期'
  if (order.payment_method === 'simulation') return order.status === 'paid' ? '模拟支付成功' : '待模拟支付'
  if (order.status === 'paid') return '支付宝沙箱已支付'
  return order.status === 'closed' ? '沙箱订单已关闭' : '支付宝沙箱待支付'
}

function price(cents: number) {
  return `¥${(cents / 100).toFixed(2)}`
}

function formatDate(value: string) {
  const date = new Date(value)
  const hours = String(date.getHours()).padStart(2, '0')
  const minutes = String(date.getMinutes()).padStart(2, '0')
  return `${date.getFullYear()}-${date.getMonth() + 1}-${date.getDate()} ${hours}:${minutes}`
}

async function run(action: () => Promise<void>) {
  if (busy.value) return
  busy.value = true
  error.value = ''
  try {
    await action()
    summary.value = await getMembership()
  } catch (failure) {
    error.value = failure instanceof Error ? failure.message : '会员信息暂时无法加载，请重试。'
  } finally {
    busy.value = false
  }
}

function refresh() {
  return run(async () => {})
}

function checkout() {
  if (!summary.value?.simulation_enabled || summary.value.active || busy.value) return
  const order = pendingOrder.value
  return run(async () => {
    if (order) await simulateMembershipPayment(order.id)
    else await createMembershipOrder()
  })
}

function startSandbox() {
  // #ifdef H5
  if (!summary.value?.alipay_sandbox_enabled || summary.value.active || busy.value) return
  void run(async () => {
    const order = sandboxOrder.value || await createMembershipOrder()
    const payment = await startAlipaySandboxPayment(order.id)
    const url = new URL(payment.checkout_url)
    if (url.origin !== 'https://openapi-sandbox.dl.alipaydev.com' || url.pathname !== '/gateway.do') {
      throw new Error('支付宝收银台地址无效')
    }
    window.location.assign(url.href)
  })
  // #endif
}

function checkSandbox() {
  const order = sandboxOrder.value
  if (!order) return
  paymentStatus.value = ''
  return run(async () => {
    const result = await checkAlipaySandboxPayment(order.id)
    paymentStatus.value = result.status === 'paid' ? '已确认到账，会员已开通。' :
      result.status === 'closed' ? '订单已关闭，可以重新下单。' : '暂未确认付款，可支付后再查询。'
  })
}

function close() {
  if (!busy.value) emit('close')
}

onMounted(async () => {
  await refresh()
  // #ifdef H5
  const url = new URL(window.location.href)
  if (url.searchParams.get('alipay_return') === '1') {
    for (const key of ['alipay_return', 'out_trade_no', 'trade_no', 'sign', 'sign_type', 'app_id', 'auth_app_id', 'total_amount',
      'charset', 'method', 'version', 'seller_id', 'timestamp']) url.searchParams.delete(key)
    window.history.replaceState(window.history.state, '', url)
    if (sandboxOrder.value) void checkSandbox()
  }
  // #endif
})
</script>

<style scoped>
.membership-overlay {
  --dialog-gap: 16px;
  --header-height: 60px;
  position: fixed;
  inset: 0;
  z-index: 120;
  display: flex;
  align-items: center;
  justify-content: center;
  box-sizing: border-box;
  padding: var(--dialog-gap);
  padding-top: calc(var(--dialog-gap) + env(safe-area-inset-top));
  padding-bottom: calc(var(--dialog-gap) + env(safe-area-inset-bottom));
  background: rgba(34, 23, 17, 0.45);
}

.membership-sheet {
  display: flex;
  flex-direction: column;
  width: 100%;
  max-width: 460px;
  max-height: 100%;
  overflow: hidden;
  border-radius: 24px;
  background: #fbf6ee;
  color: #2c211a;
}

.membership-header,
.plan-heading,
.plan-price,
.order-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}

.membership-header {
  flex: none;
  box-sizing: border-box;
  height: var(--header-height);
  padding: 16px 18px 10px;
}

.membership-heading {
  font-size: 21px;
  font-weight: 700;
}

.member-close {
  padding: 10px 0 10px 14px;
  font-size: 13px;
  color: #76462d;
}

.membership-body {
  flex: 0 1 auto;
  min-height: 0;
  height: auto;
  --reserved-space: calc(var(--header-height) + var(--dialog-gap) + var(--dialog-gap) + env(safe-area-inset-top) + env(safe-area-inset-bottom));
  max-height: calc(100vh - var(--reserved-space));
  max-height: calc(100dvh - var(--reserved-space));
}

.membership-content {
  display: flex;
  flex-direction: column;
  gap: 13px;
  padding: 0 18px 18px;
}

.membership-plan {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 17px;
  border-radius: 17px;
  background: linear-gradient(130deg, #edddc9, #fff7eb);
}

.plan-name, .orders-heading {
  font-size: 15px;
  font-weight: 700;
}

.plan-status, .simulation-note {
  font-size: 12px;
  font-weight: 600;
  color: #75452c;
}

.plan-price {
  justify-content: flex-start;
  align-items: baseline;
  color: #69412a;
  font-size: 13px;
}

.plan-price text:first-child {
  font-size: 31px;
  font-weight: 700;
}

.plan-detail, .membership-notes, .member-status, .order-time {
  color: #705640;
  font-size: 12px;
  line-height: 1.55;
}

.quota-grid {
  display: flex;
  gap: 8px;
}

.quota-item {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 5px;
  padding: 11px 13px;
  background: #fffaf4;
  border: 1px solid #eadbc9;
  border-radius: 12px;
  font-size: 12px;
}

.quota-balance {
  color: #69412a;
  font-weight: 700;
  font-size: 19px;
}

.membership-notes, .simulation-box, .order-copy {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.simulation-box {
  gap: 8px;
}

.member-primary, .member-retry {
  width: 100%;
  margin: 0;
  padding: 11px;
  border-radius: 12px;
  line-height: 1.5;
  font-size: 14px;
  font-weight: 600;
}

.member-primary {
  background: #75452c;
  color: #fff8ef;
}

.member-retry {
  background: #f0e2d3;
  color: #75452c;
}

.member-primary::after, .member-retry::after {
  border: 0;
}

.member-error {
  color: #8d3a2b;
  font-size: 13px;
}

.order-row {
  margin-top: 8px;
  padding: 9px 0;
  border-top: 1px solid #ebdccd;
  font-size: 13px;
}
</style>
