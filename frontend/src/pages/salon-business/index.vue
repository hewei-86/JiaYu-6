<template>
  <scroll-view scroll-y class="salon-scroll">
    <view class="salon-page">
      <view class="page-head">
        <text class="page-title">{{ heading }}</text>
        <button class="quiet" :disabled="busy" @tap="load">刷新</button>
      </view>
      <text v-if="error" class="error" role="alert">{{ error }}</text>
      <text v-if="loading" class="muted">正在加载…</text>

      <template v-else-if="mode === 'request'">
        <view v-if="post" class="panel reference">
          <image v-if="postPhoto" :src="postPhoto" mode="aspectFill" />
          <text>{{ post.title }}</text>
        </view>
        <view class="panel">
          <text class="section-title">选择商家</text>
          <picker v-if="merchants.length" :range="merchants" range-key="name" @change="chooseMerchant">
            <view class="field">{{ selectedMerchant?.name || '请选择门店或美甲师' }} ›</view>
          </picker>
          <text v-else class="muted">暂无可咨询的商家</text>
          <template v-if="selectedMerchant">
            <text class="muted">{{ [selectedMerchant.area, selectedMerchant.specialties, selectedMerchant.price_note].filter(Boolean).join(' · ') }}</text>
            <button v-if="selectedMerchant.portfolio_url" class="quiet" @tap="previewPortfolio(selectedMerchant.portfolio_url)">看商家作品</button>
          </template>
        </view>
        <view v-if="selectedMerchant" class="panel">
          <label>期望日期（选填）
            <picker mode="date" :start="today" :value="request.preferred" @change="request.preferred = String($event.detail.value)">
              <view class="field">{{ request.preferred || '请选择日期' }} ›</view>
            </picker>
          </label>
          <label>预算（元，选填）<input v-model="request.budget" class="field" type="number" placeholder="例如 180" /></label>
          <view class="line"><text>需要卸甲</text><switch :checked="request.removal" @change="changeRemoval" /></view>
          <label>想做的款式或备注<textarea v-model="request.notes" class="field textarea" maxlength="500" placeholder="例如：想做短甲，希望保留贝母和金线" /></label>
          <button class="primary" :disabled="busy || Boolean(postId && !post)" @tap="sendRequest">发给商家</button>
        </view>
      </template>

      <template v-else-if="mode === 'merchant' && application?.status !== 'approved'">
        <view v-if="application" class="panel">
          <text class="section-title">{{ application.name }} · {{ applicationLabel }}</text>
          <text v-if="application.review_note" class="muted">{{ application.review_note }}</text>
        </view>
        <view v-if="!application || application.status === 'rejected'" class="panel">
          <view class="line role-picker">
            <button :class="{ selected: profile.kind === 'independent' }" @tap="profile.kind = 'independent'">独立美甲师</button>
            <button :class="{ selected: profile.kind === 'store' }" @tap="profile.kind = 'store'">美甲门店</button>
          </view>
          <label>展示名称<input v-model="profile.name" class="field" maxlength="80" /></label>
          <label>服务区域或门店地址<input v-model="profile.area" class="field" maxlength="100" placeholder="例如：杭州市西湖区 · 黄龙附近" /></label>
          <label>擅长风格<input v-model="profile.specialties" class="field" maxlength="200" placeholder="例如：短甲、法式、贝母" /></label>
          <label>参考价<input v-model="profile.price_note" class="field" maxlength="80" placeholder="例如：基础款 128 元起" /></label>
          <view class="line">
            <text>实拍作品（发布后公开展示）</text>
            <button class="quiet" :disabled="busy" @tap="pickPortfolio">{{ profile.portfolio_url ? '更换照片' : '上传照片' }}</button>
          </view>
          <image v-if="profile.portfolio_url" class="detail-image" :src="profile.portfolio_url" mode="aspectFit"
            @tap="previewPortfolio(profile.portfolio_url)" />
          <label v-if="profile.kind === 'store'">高德地点 ID（选填）<input v-model="profile.poi_id" class="field" maxlength="64" placeholder="用于审核后关联附近的门店" /></label>
          <button class="primary" :disabled="busy" @tap="sendApplication">提交申请</button>
        </view>
        <button v-if="application?.status === 'disabled'" class="quiet" @tap="loadMerchantArchive">查看历史咨询</button>
        <view v-if="archive" class="panel">
          <text v-for="item in items" :key="item.id" class="muted">{{ item.reference_title || item.notes }} · {{ statuses[item.status] }}</text>
          <text v-if="!items.length" class="muted">暂无历史咨询</text>
        </view>
      </template>

      <template v-else>
        <view v-if="!selected" class="panel">
          <text v-if="mode === 'merchant' && application" class="section-title">{{ application.name }} · {{ pendingCount }} 条待回复</text>
          <text v-if="!items.length" class="muted">{{ mode === 'merchant' ? '收到新咨询后会显示在这里' : '从社区或附近发起咨询后，会显示在这里' }}</text>
          <button v-if="items.length && items.length % 20 === 0 && !endOfList" @tap="moreItems">加载更多咨询</button>
          <button v-for="item in items" :key="item.id" class="list-row" @tap="selectItem(item)">
            <view><text class="row-title">{{ mode === 'merchant' ? (item.reference_title || item.notes) : item.merchant.name }}</text><text class="muted">{{ timeLabel(item.created_at) }}</text></view>
            <text class="status">{{ statuses[item.status] }} ›</text>
          </button>
        </view>
        <template v-else>
          <button class="quiet" @tap="selectedId = null">‹ 返回咨询列表</button>
          <view class="panel">
            <view class="line"><text class="section-title">{{ selected.reference_title || selected.merchant.name }}</text><text class="status">{{ statuses[selected.status] }}</text></view>
            <image v-if="selected.reference_image" class="detail-image" :src="selected.reference_image" mode="aspectFit"
              @tap="previewPortfolio(selected.reference_image)" />
            <text v-if="selected.notes">{{ selected.notes }}</text>
            <text v-if="selected.budget || selected.preferred_date" class="muted">{{ [selected.preferred_date, selected.budget && ('预算 ¥' + selected.budget)].filter(Boolean).join(' · ') }}</text>
            <text class="muted">{{ selected.removal ? '需要卸甲' : '无需卸甲' }}</text>
            <text v-if="selected.close_reason">{{ selected.close_reason }}</text>
          </view>
          <view v-if="selected.quote" class="panel">
            <text class="section-title">报价 ¥{{ selected.quote.price_min }}–{{ selected.quote.price_max }}</text>
            <text>{{ timeLabel(selected.quote.start_at) }} · {{ selected.quote.duration }} 分钟（北京时间）</text>
            <text v-if="selected.quote.note" class="muted">{{ selected.quote.note }}</text>
            <text v-if="selected.quote.expired && selected.status === 'quoted'" class="muted">预约时间已过，等待商家更新报价</text>
            <button v-if="!selected.as_merchant && selected.status === 'quoted' && !selected.quote.expired && selected.merchant_active"
              class="primary" :disabled="busy" @tap="confirm">确认到店</button>
          </view>
          <view v-if="selected.as_merchant && selected.merchant_active && isOpen" class="panel">
            <text class="section-title">{{ selected.quote ? '更新报价' : '填写报价' }}</text>
            <view class="columns">
              <label>最低价（元）<input v-model="offer.min" class="field" type="number" /></label>
              <label>最高价（元）<input v-model="offer.max" class="field" type="number" /></label>
            </view>
            <view class="columns">
              <label>到店日期<picker mode="date" :start="today" :value="offer.date" @change="offer.date = String($event.detail.value)"><view class="field">{{ offer.date || '选日期' }}</view></picker></label>
              <label>北京时间<picker mode="time" :value="offer.time" @change="offer.time = String($event.detail.value)"><view class="field">{{ offer.time || '选时间' }}</view></picker></label>
            </view>
            <label>时长（分钟，15 的倍数）<input v-model="offer.duration" class="field" type="number" /></label>
            <label>款式调整或报价说明<textarea v-model="offer.note" class="field textarea" maxlength="240" /></label>
            <button class="primary" :disabled="busy" @tap="sendQuote">发送报价</button>
          </view>
          <view v-if="selected.quote && ['confirmed','waiting','servicing'].includes(selected.status)" class="panel">
            <template v-if="selected.as_merchant">
              <button v-if="selected.status === 'confirmed'" class="primary" :disabled="busy" @tap="transition('wait','等待到店')">等待到店</button>
              <button v-if="selected.status === 'waiting'" class="primary" :disabled="busy" @tap="transition('start','开始服务')">开始服务</button>
              <button v-if="selected.status === 'waiting' && selected.quote.expired" class="quiet" :disabled="busy" @tap="transition('no_show','标记未到店')">标记未到店</button>
              <button v-if="selected.status === 'servicing'" class="primary" :disabled="busy" @tap="transition('finish','完成服务')">完成服务</button>
            </template>
            <template v-else-if="selected.status !== 'servicing' && !selected.quote.expired">
              <text>改期 · 北京时间，按 15 分钟选择</text>
              <picker mode="date" :start="today" :value="offer.date" @change="offer.date = String($event.detail.value)"><view class="field">{{ offer.date }}</view></picker>
              <picker mode="time" :value="offer.time" @change="offer.time = String($event.detail.value)"><view class="field">{{ offer.time }}</view></picker>
              <button class="primary" :disabled="busy" @tap="transition('reschedule','改期')">确认改期</button>
            </template>
            <button v-if="selected.status !== 'servicing'" class="quiet" :disabled="busy" @tap="transition('cancel','取消预约')">取消预约</button>
          </view>
          <view v-if="isOpen" class="panel">
            <label>关闭原因（选填）<input v-model="closeReason" class="field" maxlength="200" /></label>
            <button class="quiet" :disabled="busy" @tap="closeRequest">{{ selected.as_merchant ? '暂无法接单，关闭咨询' : '撤回咨询' }}</button>
          </view>
        </template>
      </template>
    </view>
  </scroll-view>
</template>

<script setup lang="ts">
import { computed, reactive, ref } from 'vue'
import { onLoad } from '@dcloudio/uni-app'
import { fetchRemotePost, uploadImageData, type RemotePost } from '../../services/api'
import { salonApi, type SalonApplication, type SalonConsultation, type SalonMerchant } from '../../services/salonBusiness'
import { imageToDataUrl } from '../../utils/image'

const mode = ref<'merchant' | 'customer' | 'request'>('customer')
const postId = ref(0)
const post = ref<RemotePost>()
const postPhoto = computed(() => post.value?.cover_url || post.value?.images?.[0])
const merchants = ref<SalonMerchant[]>([])
const merchantId = ref(0)
const selectedMerchant = computed(() => merchants.value.find(item => item.id === merchantId.value))
const application = ref<SalonApplication | null>(null)
const archive = ref(false)
const items = ref<SalonConsultation[]>([])
const selectedId = ref<number | null>(null)
const selected = computed(() => items.value.find(item => item.id === selectedId.value))
const isOpen = computed(() => selected.value?.status === 'pending' || selected.value?.status === 'quoted')
const pendingCount = computed(() => items.value.filter(item => item.status === 'pending').length)
const applicationLabel = computed(() => application.value ? { pending: '审核中', approved: '已入驻', rejected: '待修改', disabled: '已停用' }[application.value.status] : '')
const heading = computed(() => mode.value === 'request' ? '带款咨询' : mode.value === 'customer' ? '我的咨询' :
  application.value?.status === 'approved' ? '商家工作台' : '美甲师／门店入驻')
const statuses = { pending: '待回复', quoted: '已报价', confirmed: '已确认', closed: '已关闭', waiting:'等待到店', servicing:'服务中', completed:'已完成', customer_cancelled:'顾客已取消', merchant_cancelled:'商家已取消', no_show:'未到店' }
const profile = reactive({ name: '', kind: 'independent' as SalonMerchant['kind'], area: '', specialties: '', price_note: '', portfolio_url: '', poi_id: '' })
const request = reactive({ preferred: '', budget: '', removal: false, notes: '' })
const offer = reactive({ min: '', max: '', date: '', time: '', duration: '60', note: '' })
const closeReason = ref('')
const busy = ref(false)
const loading = ref(true)
const error = ref('')
const today = new Date(Date.now() + 8 * 3600000).toISOString().slice(0, 10)
const requestKey = `salon-${Date.now()}-${Math.random().toString(36).slice(2)}`

onLoad(query => {
  if (query?.mode === 'merchant' || query?.mode === 'request') mode.value = query.mode
  postId.value = Number(query?.post_id) || 0
  merchantId.value = Number(query?.merchant_id) || 0
  void load()
})

function timeLabel(value: string) {
  return value.replace('T', ' ').slice(0, 16)
}

async function run(action: () => Promise<void>) {
  if (busy.value) return
  busy.value = true
  error.value = ''
  try {
    await action()
  } catch (err) {
    error.value = err instanceof Error ? err.message : '操作失败，请重试'
    uni.showToast({ title: error.value, icon: 'none' })
  } finally {
    busy.value = false
  }
}

const endOfList=ref(false)
function moreItems() {
  return run(async()=>{
    const rows=await salonApi.consultations(mode.value==='merchant'?'merchant':'customer',items.value.length)
    endOfList.value=rows.length<20
    items.value.push(...rows)
  })
}
async function load() {
  endOfList.value=false
  await run(async () => {
    try {
      if (mode.value === 'request') {
        const [options, source] = await Promise.all([
          salonApi.merchants(), postId.value ? fetchRemotePost(postId.value) : Promise.resolve(undefined),
        ])
        merchants.value = options
        post.value = source
      } else if (mode.value === 'merchant') {
        application.value = await salonApi.application()
        if (application.value?.status === 'approved' || archive.value) items.value = await salonApi.consultations('merchant')
        else if (application.value) {
          const { name, kind, area, specialties, price_note, portfolio_url, poi_id } = application.value
          Object.assign(profile, { name, kind, area, specialties, price_note, portfolio_url, poi_id: poi_id || '' })
        }
      } else items.value = await salonApi.consultations('customer')
    } finally {
      loading.value = false
    }
  })
}

function previewPortfolio(url: string) {
  uni.previewImage({ urls: [url], fail: () => uni.showToast({ title: '无法打开这张作品照片', icon: 'none' }) })
}

function pickPortfolio() {
  uni.chooseImage({
    count: 1,
    sizeType: ['compressed'],
    success: ({ tempFilePaths }) => {
      const path = tempFilePaths[0]
      if (path) void run(async () => { profile.portfolio_url = await uploadImageData(await imageToDataUrl(path)) })
    },
  })
}

function chooseMerchant(event: { detail: { value: string | number } }) {
  merchantId.value = merchants.value[Number(event.detail.value)]?.id || 0
}

function changeRemoval(event: Event) {
  request.removal = (event as CustomEvent<{ value: boolean }>).detail.value
}

function sendApplication() {
  return run(async () => {
    application.value = await salonApi.apply({
      ...profile, poi_id: profile.kind === 'store' ? profile.poi_id.trim() || null : null,
    })
    uni.showToast({ title: '已提交审核' })
  })
}

function loadMerchantArchive() {
  archive.value = true
  return load()
}

function update(item: SalonConsultation) {
  items.value = [item, ...items.value.filter(existing => existing.id !== item.id)]
}

function sendRequest() {
  return run(async () => {
    if (!merchantId.value || (postId.value && !post.value)) return
    const item = await salonApi.create({
      request_key: requestKey, merchant_id: merchantId.value, post_id: postId.value || null,
      preferred_date: request.preferred || null, budget: request.budget ? Number(request.budget) : null,
      removal: request.removal, notes: request.notes,
    })
    mode.value = 'customer'
    uni.setNavigationBarTitle({ title: '我的咨询' })
    update(item)
    selectItem(item)
    try {
      items.value = await salonApi.consultations('customer')
    } catch {
      // The newly submitted consultation stays visible and can be refreshed later.
    }
  })
}

function selectItem(item: SalonConsultation) {
  selectedId.value = item.id
  const quote = item.quote
  Object.assign(offer, {
    min: quote ? String(quote.price_min) : '', max: quote ? String(quote.price_max) : '',
    date: quote?.start_at.slice(0, 10) || '', time: quote?.start_at.slice(11, 16) || '',
    duration: quote ? String(quote.duration) : '60', note: quote?.note || '',
  })
  closeReason.value = ''
}

function sendQuote() {
  return run(async () => {
    if (!selected.value) return
    if (offer.min === '' || offer.max === '' || !offer.date || !offer.time) throw new Error('请填完报价和到店时间')
    update(await salonApi.action(selected.value.id, 'quote', {
      price_min: Number(offer.min), price_max: Number(offer.max), duration: Number(offer.duration),
      start_at: `${offer.date}T${offer.time}:00`, note: offer.note,
    }))
  })
}

function confirm() {
  const item = selected.value
  if (!item?.quote || busy.value) return
  const quoteId = item.quote.id
  uni.showModal({
    title: '确认到店',
    content: `确认预约 ${timeLabel(item.quote.start_at)}（北京时间）？`,
    success: ({ confirm: accepted }) => {
      if (accepted) void run(async () => update(await salonApi.action(item.id, 'confirm', { quote_id: quoteId })))
    },
  })
}

function transition(action:string, title:string) {
  const item = selected.value
  if (!item?.quote || busy.value) return
  const data:Record<string, unknown> = {action, quote_id:item.quote.id}
  if (action === 'reschedule') data.start_at = offer.date+'T'+offer.time+':00'
  uni.showModal({ title, content:action==='reschedule' ? '改至 '+offer.date+' '+offer.time+'，确认后释放原时段。' : '确认'+title+'？',
    success: result => {
      if (result.confirm) void run(async () => {
        const updated=await salonApi.action(item.id,'transition',data)
        update(updated)
        if (selectedId.value===updated.id) selectItem(updated)
      })
    }
  })
}

function closeRequest() {
  const item = selected.value
  if (!item) return
  uni.showModal({
    title: '关闭这条咨询？',
    success: ({ confirm: accepted }) => {
      if (accepted) void run(async () => update(await salonApi.action(item.id, 'close', { reason: closeReason.value })))
    },
  })
}
</script>

<style scoped>
.salon-scroll { height: 100vh; background: #f8f1e7; color: #392820; }
.salon-page { max-width: 620px; margin: auto; padding: 20px 16px calc(58px + env(safe-area-inset-bottom)); }
.page-head, .line, .list-row { display: flex; align-items: center; justify-content: space-between; gap: 12px; }
.page-head { margin-bottom: 14px; }
.page-title { font-size: 24px; font-weight: 700; }
.panel { display: flex; flex-direction: column; gap: 12px; margin: 12px 0; padding: 15px; border: 1px solid #e8d7c7; border-radius: 16px; background: #fffaf4; }
.section-title, .row-title { display: block; font-size: 16px; font-weight: 700; overflow-wrap: anywhere; }
.muted, .error { display: block; font-size: 13px; color: #745746; }
.error { color: #a33434; }
.field { box-sizing: border-box; padding: 10px 12px; margin-top: 5px; width: 100%; min-height: 42px; border: 1px solid #dcc8b6; border-radius: 9px; background: #fff; font-size: 14px; }
.textarea { height: 86px; }
label { font-size: 13px; }
.columns { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
button { margin: 0; font-size: 14px; }
button::after { border: 0; }
.primary { background: #51352a; color: #fff8ef; border-radius: 10px; }
.quiet, .role-picker button { background: #f1e3d5; color: #533a2d; border-radius: 10px; }
.role-picker button { flex: 1; }
.role-picker .selected { background: #76503e; color: #fff; }
.list-row { width: 100%; padding: 10px; background: #f9efe4; text-align: left; line-height: 1.45; }
.status { flex: none; color: #73462e; font-weight: 600; font-size: 12px; }
.reference { flex-direction: row; align-items: center; }
.reference image { flex: none; width: 72px; height: 72px; border-radius: 9px; }
.detail-image { width: 100%; height: 190px; border-radius: 12px; background: #f1e5d8; }
</style>
