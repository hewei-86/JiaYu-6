<template>
  <scroll-view scroll-y class="nearby-scroll" :show-scrollbar="false">
    <view class="nearby-page">
      <view class="nearby-header">
        <view>
          <text class="header-title">附近</text>
          <text class="location-label">{{ result?.center.label || (mode === 'device' && mapCenter ? '当前位置' : '选择位置，查找附近美甲店') }}</text>
        </view>
        <view class="locate-pill" :class="{ busy: locating }" @tap="locateFromPage">
          <view class="locate-dot"></view>
          <text>{{ locating ? '定位中…' : mode === 'device' ? '重新定位' : '开启定位' }}</text>
        </view>
      </view>

      <view class="nearby-tools">
        <view class="tools-row">
          <text v-if="mode === 'device' && live" class="live-label">前台定位中</text>
          <text v-else-if="mode === 'device' && mapCenter && !locationError" class="live-label">已定位</text>
          <text v-else-if="mode === 'area'" class="live-label">按区域搜索</text>
          <view class="region-toggle" @tap="showArea = !showArea">{{ showArea ? '收起区域搜索' : '手动选择区域' }}</view>
        </view>
        <view v-if="showArea" class="region-form">
          <input
            v-model="areaInput"
            class="region-input"
            maxlength="40"
            placeholder="例如 深圳市南山区"
            confirm-type="search"
            aria-label="城市和区县"
            @confirm="submitArea"
          />
          <view class="action solid" @tap="submitArea">查找</view>
        </view>
        <text v-if="areaError" class="inline-error">{{ areaError }}</text>
        <view v-if="locationError" class="location-error">
          <text>{{ locationError }}</text>
          <!-- #ifdef MP-WEIXIN -->
          <view v-if="denied" class="text-action" @tap="openLocationSettings">打开设置</view>
          <!-- #endif -->
        </view>
      </view>

      <view v-if="mapCenter" class="map-card">
        <!-- #ifdef H5 -->
        <view id="nearby-map" class="amap-box"></view>
        <view v-if="mapMessage" class="map-message">
          <text>{{ mapMessage }}</text>
          <view v-if="mapFailed" class="text-action" @tap="ensureMap">重试地图</view>
        </view>
        <!-- #endif -->
        <!-- #ifndef H5 -->
        <map
          v-if="pageVisible"
          id="nearby-map"
          class="amap-box"
          :latitude="mapCenter.lat"
          :longitude="mapCenter.lng"
          :scale="selectedId ? 17 : 14"
          :markers="nativeMarkers"
          :show-location="mode === 'device' && !denied && !locationError"
          @markertap="selectNativeMarker"
        />
        <!-- #endif -->
      </view>

      <view v-if="result || searching" class="result-heading">
        <text>{{ searching ? '正在查询门店…' : `查看范围 ${radius / 1000} 公里` }}</text>
        <text v-if="result && result.salons.length">{{ result.salons.length }} 家 · 距离从近到远</text>
      </view>

      <view v-if="result?.salons.length" class="salon-list">
        <view
          v-for="salon in result.salons"
          :key="salon.id"
          class="salon-card"
          :class="{ selected: selectedId === salon.id }"
          @tap="selectSalon(salon)"
        >
          <view class="salon-main">
            <view class="salon-meta">
              <text v-if="salon.area">{{ salon.area }}</text>
              <text class="salon-distance">{{ formatDistance(salon.distance) }}</text>
            </view>
            <text class="salon-name">{{ salon.name }}</text>
            <text v-if="salon.address" class="salon-address">{{ salon.address }}</text>
            <view class="salon-bottom">
              <view class="salon-score">
                <text v-if="salon.rating">★ {{ salon.rating.toFixed(1) }}</text>
                <text v-if="salon.price">¥{{ salon.price }}/人</text>
              </view>
              <view class="salon-actions">
                <view v-if="merchantByPoi[salon.id]" class="action ghost" @tap.stop="consultAt(merchantByPoi[salon.id])">咨询</view>
                <!-- #ifdef H5 -->
                <button
                  v-if="getSalonDialNumber(salon.tel)"
                  type="button"
                  class="action ghost phone-button"
                  :aria-expanded="contactSalonId === salon.id"
                  @click.stop="toggleSalonContact(salon.id)"
                >电话</button>
                <!-- #endif -->
                <!-- #ifndef H5 -->
                <view v-if="getSalonDialNumber(salon.tel)" class="action ghost" @tap.stop="callSalon(salon)">电话</view>
                <!-- #endif -->
                <view class="action solid" @tap.stop="navigateTo(salon)">导航 ↗</view>
              </view>
            </view>
            <!-- #ifdef H5 -->
            <view v-if="contactSalonId === salon.id && getSalonDialNumber(salon.tel)" class="salon-contact" @click.stop>
              <text class="salon-phone-number">{{ salon.tel }}</text>
              <button type="button" class="action ghost phone-button" @click="copySalonPhone(salon)">复制号码</button>
              <a class="action solid phone-link" :href="`tel:${getSalonDialNumber(salon.tel)}`">拨打</a>
            </view>
            <!-- #endif -->
          </view>
        </view>
      </view>

      <view v-else-if="searchError" class="empty-salons">
        <text class="empty-title">{{ searchError }}</text>
        <view class="text-action" @tap="refresh()">重试查询</view>
      </view>
      <view v-else-if="result && !searching" class="empty-salons">
        <text class="empty-title">{{ radius / 1000 }} 公里内暂未找到美甲店</text>
        <view v-if="radius === 5000" class="text-action" @tap="refresh(true)">扩大到 10 公里</view>
        <view v-else class="text-action" @tap="showArea = true">换个区域</view>
      </view>
      <view v-else-if="!searching && !locating && !locationError && mode === 'idle'" class="empty-salons">
        <text class="empty-title">从当前位置开始找店</text>
        <text class="empty-copy">开启定位，或输入想查看的城市和区县。</text>
      </view>

      <text v-if="result" class="nearby-footnote">门店信息来自高德地图，距离为直线距离。</text>
    </view>
  </scroll-view>
</template>

<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, ref, watch } from 'vue'
import { useAppStore } from '../../composables/useAppStore'
import { useNearbySearch } from '../../composables/useNearbySearch'
import type { DevicePoint, NearbySalon } from '../../services/nearby'
import { salonApi } from '../../services/salonBusiness'
import { distanceMeters, getSalonDialNumber, type GeoPoint } from '../../utils/nearbyLocation'
// #ifdef H5
import { convertBrowserPoint, loadAmapSdk } from '../../services/amap'
// #endif

const props = defineProps<{ pageVisible: boolean }>()
const app = useAppStore()
const showArea = ref(false)
const areaInput = ref('')
const areaError = ref('')
const mapCenter = ref<GeoPoint | null>(null)
const devicePoint = ref<GeoPoint | null>(null)
const selectedId = ref('')
const merchantByPoi = ref<Record<string, number>>({})

async function refreshConsultableSalons() {
  try {
    const merchants = await salonApi.merchants()
    merchantByPoi.value = Object.fromEntries(merchants.flatMap(item => item.poi_id ? [[item.poi_id, item.id]] : []))
  } catch {
    merchantByPoi.value = {}
  }
}

function consultAt(merchantId: number) {
  uni.navigateTo({ url: `/pages/salon-business/index?mode=request&merchant_id=${merchantId}` })
}

watch(() => props.pageVisible, visible => { if (visible) void refreshConsultableSalons() }, { immediate: true })

// #ifdef H5
const mapMessage = ref('地图加载中…')
const mapFailed = ref(false)
const contactSalonId = ref('')
let AMap: any
let map: any
let deviceMarker: any
let shopMarkers: any[] = []
let mapLoading = false
let stillMounted = true
let lastConversion: (GeoPoint & { requestedAt: number }) | null = null
let deviceVersion = 0
// #endif

const { result, mode, radius, locating, searching, locationError, denied, searchError, live, locate, selectArea, refresh } =
  useNearbySearch(() => props.pageVisible, updateDevicePoint)

function resetMapSelection() {
  mapCenter.value = null
  devicePoint.value = null
  selectedId.value = ''
  // #ifdef H5
  contactSalonId.value = ''
  deviceVersion++
  lastConversion = null
  destroyMap()
  // #endif
}

function locateFromPage() {
  if (locating.value) return
  showArea.value = false
  areaError.value = ''
  resetMapSelection()
  void locate()
}

function submitArea() {
  const area = areaInput.value.trim()
  if (area.length < 2) {
    areaError.value = '请输入城市或区县名称。'
    return
  }
  areaError.value = ''
  resetMapSelection()
  selectArea(area)
}

function updateDevicePoint(point: DevicePoint) {
  if (point.coord_type === 'gcj02') {
    devicePoint.value = point
    if (!mapCenter.value) mapCenter.value = point
    return
  }
  // #ifdef H5
  if (!map || !AMap) return
  const now = Date.now()
  if (lastConversion && (now - lastConversion.requestedAt < 5000 || distanceMeters(lastConversion, point) < 20)) return
  lastConversion = { lng: point.lng, lat: point.lat, requestedAt: now }
  const version = ++deviceVersion
  void convertBrowserPoint(AMap, point).then((converted) => {
    if (converted && stillMounted && version === deviceVersion && mode.value === 'device' && props.pageVisible && document.visibilityState !== 'hidden') {
      devicePoint.value = converted
    }
  }).catch(() => {})
  // #endif
}

watch(result, (reply) => {
  if (reply) {
    const selected = reply.salons.find((salon) => salon.id === selectedId.value)
    if (!selected) selectedId.value = ''
    mapCenter.value = selected || reply.center
    if (mode.value === 'device') devicePoint.value = reply.center
  }
})

watch(denied, (isDenied) => { if (isDenied && mode.value === 'device') resetMapSelection() })

function selectSalon(salon: NearbySalon) {
  // #ifdef H5
  if (contactSalonId.value !== salon.id) contactSalonId.value = ''
  // #endif
  selectedId.value = salon.id
  mapCenter.value = { lng: salon.lng, lat: salon.lat }
}

function formatDistance(meters: number): string {
  if (meters < 1000) return `${meters} 米`
  return `${(meters / 1000).toFixed(1)} 公里`
}

// #ifdef H5
function toggleSalonContact(id: string) {
  contactSalonId.value = contactSalonId.value === id ? '' : id
}

function copySalonPhone(salon: NearbySalon) {
  const phoneNumber = getSalonDialNumber(salon.tel)
  if (!phoneNumber) return
  uni.setClipboardData({
    data: phoneNumber,
    success: () => app.showToast('已复制门店电话'),
    fail: () => app.showToast('自动复制失败，可手动选中号码复制'),
  })
}
// #endif

// #ifndef H5
function callSalon(salon: NearbySalon) {
  const phoneNumber = getSalonDialNumber(salon.tel)
  if (!phoneNumber) return
  uni.makePhoneCall({ phoneNumber, fail: () => app.showToast('拨号未完成') })
}
// #endif

function navigateTo(salon: NearbySalon) {
  // #ifdef H5
  const params = new URLSearchParams({
    to: `${salon.lng},${salon.lat},${salon.name}`, mode: 'walk', src: 'nailtale', coordinate: 'gaode', callnative: '1',
  })
  window.open(`https://uri.amap.com/navigation?${params}`, '_blank', 'noopener')
  // #endif
  // #ifndef H5
  uni.openLocation({
    latitude: salon.lat, longitude: salon.lng, name: salon.name, address: salon.address,
    fail: () => app.showToast('暂时无法打开地图'),
  })
  // #endif
}

// #ifdef MP-WEIXIN
function openLocationSettings() {
  uni.openSetting({
    success: ({ authSetting }) => {
      if (authSetting['scope.userLocation']) locateFromPage()
    },
  })
}
// #endif

// #ifndef H5
const nativeMarkers = computed(() => (result.value?.salons || []).map((salon, index) => ({
  id: index + 1,
  latitude: salon.lat,
  longitude: salon.lng,
  iconPath: '/static/salon-pin.png',
  width: selectedId.value === salon.id ? 27 : 21,
  height: selectedId.value === salon.id ? 35 : 28,
})))

function selectNativeMarker(event: { detail: { markerId: number } }) {
  const shop = result.value?.salons[event.detail.markerId - 1]
  if (shop) selectSalon(shop)
}
// #endif

// #ifdef H5
async function ensureMap() {
  if (map || mapLoading || !mapCenter.value || !props.pageVisible) return
  mapLoading = true
  mapFailed.value = false
  mapMessage.value = '地图加载中…'
  try {
    AMap = await loadAmapSdk()
    await nextTick()
    const center = mapCenter.value
    if (!stillMounted || !center || !props.pageVisible) return
    map = new AMap.Map('nearby-map', {
      center: [center.lng, center.lat], zoom: 14, mapStyle: 'amap://styles/whitesmoke', resizeEnable: true,
    })
    mapMessage.value = ''
    renderShopMarkers()
    renderDeviceMarker()
  } catch {
    if (stillMounted) {
      mapFailed.value = true
      mapMessage.value = '地图暂时无法加载，可以查看下方门店。'
    }
  } finally {
    mapLoading = false
  }
}

function destroyMap() {
  map?.destroy()
  map = undefined
  deviceMarker = undefined
  shopMarkers = []
}

function renderShopMarkers() {
  if (!map) return
  if (shopMarkers.length) map.remove(shopMarkers)
  shopMarkers = (result.value?.salons || []).map((salon) => {
    const picked = salon.id === selectedId.value
    const marker = new AMap.Marker({
      position: [salon.lng, salon.lat], title: salon.name, anchor: 'center',
      content: `<div style="width:${picked ? 20 : 13}px;height:${picked ? 20 : 13}px;background:${picked ? '#a35f3f' : '#5d3c2c'};border:2px solid white;border-radius:50%;box-shadow:0 2px 6px #35231855"></div>`,
    })
    marker.on('click', () => selectSalon(salon))
    return marker
  })
  if (shopMarkers.length) map.add(shopMarkers)
}

function renderDeviceMarker() {
  if (!map) return
  if (deviceMarker) map.remove(deviceMarker)
  deviceMarker = undefined
  const point = devicePoint.value
  if (!point || mode.value !== 'device' || denied.value) return
  deviceMarker = new AMap.Marker({
    title: '当前位置',
    position: [point.lng, point.lat],
    anchor: 'center',
    zIndex: 200,
    content: '<div style="width:16px;height:16px;background:#2c74cb;border:2px solid white;border-radius:50%;box-shadow:0 0 0 5px #2c74cb44"></div>',
  })
  map.add(deviceMarker)
}

watch(mapCenter, (point) => {
  if (!point) return
  if (map) map.setZoomAndCenter(selectedId.value ? 17 : 14, [point.lng, point.lat])
  else void ensureMap()
}, { flush: 'post' })
watch([result, selectedId], renderShopMarkers)
watch([devicePoint, mode, denied], renderDeviceMarker)
onBeforeUnmount(() => {
  stillMounted = false
  destroyMap()
})
// #endif
</script>

<style scoped>
.nearby-scroll {
  flex: 1;
  height: 100%;
  background: #fbf6ee;
}

.nearby-page {
  width: 100%;
  max-width: 960px;
  margin: 0 auto;
  padding: 24px var(--app-gutter, 18px) 28px;
  display: flex;
  flex-direction: column;
  gap: 16px;
  color: #2c211a;
}

.nearby-header,
.tools-row,
.region-form,
.result-heading,
.salon-meta,
.salon-bottom,
.salon-actions {
  display: flex;
  align-items: center;
  gap: 10px;
}

.nearby-header,
.result-heading,
.salon-meta,
.salon-bottom {
  justify-content: space-between;
}

.nearby-header > view:first-child {
  min-width: 0;
}

.header-title,
.location-label,
.salon-name,
.salon-address {
  display: block;
}

.header-title {
  font-size: 30px;
  font-weight: 700;
  line-height: 1.15;
}

.location-label {
  margin-top: 6px;
  color: #735b48;
  font-size: 13px;
  line-height: 1.4;
  overflow-wrap: anywhere;
}

.locate-pill,
.action {
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  min-height: 40px;
  padding: 0 13px;
  border-radius: 20px;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
}

.locate-pill,
.action.ghost {
  gap: 6px;
  background: #fffaf5;
  border: 1px solid #e2d1bf;
  color: #633f2a;
}

.locate-pill.busy {
  opacity: 0.6;
}

.locate-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #a35f3f;
}

.tools-row {
  flex-wrap: wrap;
}

.region-toggle,
.text-action {
  padding: 8px 0;
  color: #844a2e;
  font-size: 13px;
  font-weight: 700;
  cursor: pointer;
}

.live-label,
.result-heading,
.salon-meta,
.salon-address,
.salon-score,
.nearby-footnote {
  color: #735b48;
  font-size: 12px;
  line-height: 1.45;
}

.live-label {
  background: #f2e6d8;
  padding: 5px 9px;
  border-radius: 12px;
}

.region-form {
  margin-top: 6px;
}

.region-input {
  flex: 1;
  min-width: 0;
  min-height: 42px;
  padding: 0 13px;
  border: 1px solid #e2d1bf;
  border-radius: 12px;
  background: #fffaf5;
  font-size: 15px;
}

.inline-error,
.location-error {
  display: block;
  margin-top: 7px;
  font-size: 13px;
  line-height: 1.5;
  color: #8b3f2d;
}

.map-card {
  position: relative;
  overflow: hidden;
  height: 240px;
  border: 1px solid #e2d1bf;
  border-radius: 18px;
  background: #f4eadd;
}

.amap-box {
  height: 100%;
  width: 100%;
}

.map-message {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 6px;
  background: #f4eadd;
  color: #735b48;
  padding: 16px;
  font-size: 13px;
}

.salon-list {
  display: grid;
  gap: 10px;
}

.salon-card,
.empty-salons {
  padding: 14px;
  background: #fffaf5;
  border: 1px solid #e8d9ca;
  border-radius: 16px;
}

.salon-card.selected {
  border-color: #a35f3f;
}

.salon-main {
  min-width: 0;
}

.salon-meta {
  justify-content: flex-end;
}

.salon-meta > text:first-child:not(.salon-distance) {
  margin-right: auto;
}

.salon-distance {
  flex-shrink: 0;
  font-weight: 700;
  color: #844a2e;
}

.salon-name {
  margin: 5px 0 4px;
  font-size: 17px;
  font-weight: 700;
  line-height: 1.4;
}

.salon-bottom {
  margin-top: 10px;
}

.salon-score {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.action.solid {
  background: #75442d;
  color: #fff9f3;
}

.empty-salons {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 6px;
  min-height: 96px;
  justify-content: center;
}

.empty-title {
  font-size: 15px;
  font-weight: 700;
}

.empty-copy {
  font-size: 13px;
  line-height: 1.4;
  color: #735b48;
}

/* #ifdef H5 */
.salon-contact {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  margin-top: 10px;
  padding-top: 10px;
  border-top: 1px solid #e8d9ca;
}

.salon-phone-number {
  flex: 1 0 auto;
  font-size: 14px;
  font-weight: 650;
  user-select: text;
}

.phone-button {
  margin: 0;
  font-family: inherit;
  line-height: normal;
}

.phone-button::after {
  border: 0;
}

.phone-link {
  text-decoration: none;
}

@media (min-width: 900px) {
  .nearby-page {
    padding-top: 30px;
  }

  .map-card {
    height: 300px;
  }

  .salon-list {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
/* #endif */
</style>
