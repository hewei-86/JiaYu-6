<template>
  <view class="studio-screen">
    <view class="studio-topbar">
      <view class="studio-topbar-left">
        <text class="studio-workname">{{ s.currentLook.name || '未命名作品' }}</text>
        <text class="studio-title">设计你的十指</text>
      </view>
      <view class="studio-topbar-actions">
        <button v-if="s.studioReference" class="studio-reference" hover-class="none"
          :aria-label="`查看参考原图：${s.studioReference.title}`" @tap="previewReference">
          <image class="studio-reference-thumb" :src="s.studioReference.url" mode="aspectFill" />
          <text>参考原图</text>
        </button>
        <button class="history-button ui-icon-button" :disabled="!canUndo" aria-label="撤销" hover-class="none" @tap="undo">
          <text>↶</text>
        </button>
        <button class="history-button ui-icon-button" :disabled="!canRedo" aria-label="重做" hover-class="none" @tap="redo">
          <text>↷</text>
        </button>
      </view>
    </view>

    <view class="studio-heading">
      <text class="studio-subtitle">{{ canvasHint }}</text>
      <view class="autosave-status">
        <view class="autosave-dot"></view>
        <text>已自动保存</text>
      </view>
    </view>

    <view class="ai-wear-entry" @tap="app.openAiTryOn">
      <view class="ai-wear-mark">✦</view>
      <view class="ai-wear-copy">
        <text class="ai-wear-title">AI 一键穿戴</text>
        <text class="ai-wear-sub">上传手照和参考款</text>
      </view>
      <text class="ai-wear-arrow">↗</text>
    </view>

    <view class="canvas-shell" :class="{ 'layout-enabled': drawerTab === 'layout' }">
      <view class="canvas-grain"></view>
      <text class="canvas-label left-label">LEFT HAND</text>
      <text class="canvas-label right-label">RIGHT HAND</text>

      <view v-for="hand in hands" :key="hand" class="fan-hand" :class="`${hand}-hand`">
        <view
          v-for="(nail, index) in s.currentLook.hands[hand]"
          :key="index"
          class="studio-nail"
          :class="{ 'current-nail': s.selectedHand === hand && s.selectedNail === index }"
          :data-layout-hand="hand"
          :data-layout-index="index"
          :style="nailStyle(hand, index)"
          @tap="tapNail(hand, index)"
          @touchstart="touchStart($event, hand, index)"
          @touchmove.stop="touchMove"
          @touchend="touchEnd"
          @touchcancel="cancelDrag"
        >
          <NailView
            :design="nail"
            :shape="s.currentLook.shape"
            variant="fill"
            :active="s.selectedHand === hand && s.selectedNail === index"
          />
        </view>
      </view>

      <view class="canvas-center-mark">
        <view class="center-dot"></view>
        <view class="center-line"></view>
        <view class="center-dot"></view>
      </view>
    </view>

    <view class="canvas-toolbar">
      <view class="scope-tabs">
        <view
          v-for="option in scopeOptions"
          :key="option.id"
          class="scope-tab"
          :class="{ active: s.studioScope === option.id }"
          @tap="app.setStudioScope(option.id)"
        >
          {{ option.label }}
        </view>
      </view>
      <view class="scope-hint">
        <text>{{ scopeHint }}</text>
      </view>
      <view class="clear-button" @tap="clearDesign">
        <view class="clear-icon">⌫</view>
        <text>清空</text>
      </view>
    </view>

    <view class="design-drawer">
      <view class="drawer-handle"></view>
      <view class="drawer-tabs">
        <view
          v-for="tab in drawerTabs"
          :key="tab.id"
          class="drawer-tab"
          :class="{ active: drawerTab === tab.id }"
          @tap="drawerTab = tab.id"
        >
          <text class="drawer-tab-icon">{{ tab.icon }}</text>
          <text>{{ tab.label }}</text>
        </view>
        <view class="drawer-tab-spacer"></view>
        <text v-if="drawerTab === 'color'" class="drawer-color-count">
          {{ drawerCount }}
        </text>
      </view>

      <template v-if="drawerTab === 'color'">
        <scroll-view scroll-x class="category-scroll" :show-scrollbar="false">
          <view class="category-row">
            <view
              v-for="family in colorFamilies"
              :key="family.id"
              class="category-chip"
              :class="{ active: colorFamily === family.id }"
              @tap="colorFamily = family.id"
            >
              {{ family.label }}
            </view>
          </view>
        </scroll-view>

        <scroll-view v-if="colorFamily === 'fixed'" scroll-y class="palette-scroll" :show-scrollbar="false">
          <FixedNailGallery :removable="Boolean(selectedFixedStyle)" @preview="fixedPreview = $event" @remove="removeFixedStyle" />
        </scroll-view>
        <scroll-view v-else-if="colorFamily === 'material'" scroll-y class="palette-scroll" :show-scrollbar="false">
          <NailMaterialPicker :selected="selectedColor.material" :removable="scopeHasMaterial"
            @select="chooseMaterial" @remove="chooseMaterial()" />
        </scroll-view>
        <scroll-view v-else scroll-y class="palette-scroll" :show-scrollbar="false">
          <view class="palette-grid">
            <view
              v-for="color in visibleColors"
              :key="color.id"
              class="palette-cell"
              :class="{ active: selectedColor.color.code === color.code }"
              @tap="chooseColor(color.id)"
            >
              <view class="palette-swatch-shell">
                <view v-if="colorFamily === 'sample'" class="palette-sample-plate">
                  <NailView :design="{ color, finish: color.finish, decor: 'none' }" shape="almond" variant="fill" />
                </view>
                <view v-else class="palette-swatch" :style="paletteStyle(color.hex)">
                  <view class="palette-swatch-shine"></view>
                  <view class="palette-swatch-glow"></view>
                </view>
                <view v-if="selectedColor.color.code === color.code" class="swatch-check">✓</view>
              </view>
              <text v-if="colorFamily === 'sample'" class="palette-sample-name">{{ color.name }}</text>
              <text class="palette-code">{{ color.code }}</text>
            </view>
          </view>
        </scroll-view>
      </template>

      <scroll-view v-else-if="drawerTab === 'shape'" scroll-y class="option-scroll" :show-scrollbar="false">
        <view class="shape-options">
          <view
            v-for="shape in shapes"
            :key="shape.id"
            class="shape-card"
            :class="{ active: s.currentLook.shape === shape.id }"
            @tap="chooseShape(shape.id)"
          >
            <view class="shape-card-figure">
              <view class="shape-outline" :class="`outline-${shape.id}`"></view>
            </view>
            <text class="shape-card-name">{{ shape.label }}</text>
            <text class="shape-card-note">{{ shape.note }}</text>
          </view>
        </view>
        <view class="option-note">
          <text class="option-note-label">ABOUT THE SHAPE</text>
          <text class="option-note-copy">甲型会应用到整套十指，保持所有甲片的比例统一。</text>
        </view>
      </scroll-view>

      <scroll-view v-else-if="drawerTab === 'decor'" scroll-y class="option-scroll" :show-scrollbar="false">
        <button class="place-charms" @tap="openNailDetail(s.selectedHand, s.selectedNail, true)">在当前甲片摆放饰品 ↗</button>
        <view class="decor-options">
          <button
            v-for="kind in quickOrnaments"
            :key="kind"
            class="decor-card"
            @tap="openNailDetail(s.selectedHand, s.selectedNail, true, kind)"
          >
            <view class="decor-figure"><OrnamentGlyph :kind="kind" /></view>
            <text class="decor-name">{{ ORNAMENTS[kind] }}</text>
          </button>
        </view>
        <view class="option-note">
          <text class="option-note-copy">点选饰品即可加到当前甲片，并在单甲精修里拖动、缩放或旋转。</text>
        </view>
      </scroll-view>

      <scroll-view v-else scroll-y class="option-scroll" :show-scrollbar="false">
        <view class="layout-controls">
          <view class="layout-heading">
            <text>当前甲片 · {{ s.selectedHand === 'left' ? '左手' : '右手' }}{{ fingers[s.selectedNail] }}</text>
            <button class="layout-reset" :disabled="!s.currentLook.studioLayout?.[s.selectedHand]?.[s.selectedNail]"
              @tap="resetNail">恢复这片</button>
          </view>
          <view v-for="control in placementControls" :key="control.field" class="layout-size">
            <text>{{ control.label }}</text>
            <slider :value="selectedPlacement[control.field]" :min="control.min" :max="control.max"
              :step="control.step" :block-size="18" activeColor="#8f6046"
              @changing="adjustNail(control.field, $event, false)" @change="adjustNail(control.field, $event, true)" />
            <text>{{ selectedPlacement[control.field] }}{{ control.unit }}</text>
          </view>
          <view class="layout-heading layout-group"><text>整手大小</text></view>
          <view class="layout-hands">
            <button v-for="hand in hands" :key="hand" class="layout-hand" :class="{ active: layoutHand === hand }"
              :aria-pressed="layoutHand === hand" @tap="layoutHand = hand">
              {{ hand === 'left' ? '左手' : '右手' }} {{ s.studioHandScale[hand] }}%
            </button>
          </view>
          <view class="layout-size">
            <text>比例</text>
            <slider :value="s.studioHandScale[layoutHand]" :min="STUDIO_HAND_SCALE.min" :max="STUDIO_HAND_SCALE.max"
              :step="STUDIO_HAND_SCALE.step" :block-size="18" activeColor="#8f6046"
              @changing="setLayoutSize" @change="setLayoutSize" />
            <text>{{ s.studioHandScale[layoutHand] }}%</text>
          </view>
          <button class="layout-reset" @tap="s.studioHandScale[layoutHand] = STUDIO_HAND_SCALE.initial">恢复本手默认大小</button>
        </view>
      </scroll-view>

      <view class="drawer-footer">
        <view class="current-color">
          <view class="current-color-dot" :style="{ background: selectedFixedStyle?.hex ?? selectedColor.color.hex }"></view>
          <view class="current-color-copy">
            <text class="current-color-name">{{ selectedFixedStyle?.name ?? selectedColor.color.name }}</text>
            <text class="current-color-meta">{{ selectedFixedStyle ? '固定款式' : `${selectedColor.color.code} · ${finishLabel}` }}</text>
          </view>
        </view>
        <view class="complete-button" @tap="completeDesign">
          <text>完成我的设计</text>
          <text class="complete-arrow">↗</text>
        </view>
      </view>
    </view>

    <FixedNailPreview v-if="fixedPreview !== null" :start-at="fixedPreview" @close="fixedPreview = null" @apply="placeFixedStyle" />
    <NailDetailView
      v-model:visible="detailOpen"
      :open-decor="openDecor"
      :initial-ornament="initialOrnament"
      :hand="detailHand"
      :index="detailIndex"
    />
  </view>
</template>

<script setup lang="ts">
import { useNailHistory } from '../../composables/useNailHistory'
import { computed, getCurrentInstance, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { styles as magnetStyles, readMagnet } from '../../utils/magnet'
import NailView from '../NailView.vue'
import NailDetailView from '../NailDetailView.vue'
import NailMaterialPicker from '../editor/MaterialPanel.vue'
import FixedNailGallery from '../FixedNailGallery.vue'
import FixedNailPreview from '../FixedNailPreview.vue'
import OrnamentGlyph from '../OrnamentGlyph.vue'
import { ORNAMENTS } from '../../data/ornaments'
import { MATERIALS } from '../../data/nailMaterials'
import { FIXED_NAIL_STYLES, findFixedNailStyle } from '../../data/fixedNailStyles'
import type { FixedNailStyleId } from '../../data/fixedNailStyles'
import { useAppStore } from '../../composables/useAppStore'
import {
  COLOR_FAMILY_LABEL,
  COLOR_FAMILY_ORDER,
  ATELIER_COLORS,
  VIDEO_SAMPLE_COLORS,
  NEW_COLORS,
  FINISH_META,
  SHAPE_META,
  SHAPE_ORDER,
} from '../../data/catalog'
import { cloneLook } from '../../data/looks'
import type { Hand, Look, NailMaterial, NailShape, OrnamentKind, StudioNailPlacement, StudioScope } from '../../types'
import { lighten } from '../../utils/color'
import {
  defaultStudioPlacement,
  moveStudioPlacement,
  STUDIO_HAND_SCALE,
  STUDIO_NAIL_ANGLE,
  STUDIO_NAIL_SIZE,
  studioHandScale,
  studioNailStyle,
} from '../../utils/studioLayout'

const app = useAppStore()
const s = app.state

const drawerTab = ref<'color' | 'shape' | 'decor' | 'layout'>('color')
const hands = ['left', 'right'] as const
const layoutHand = ref<Hand>(s.selectedHand)
const colorFamily = ref('all')
const fixedPreview = ref<number | null>(null)
const {snapshot,undo,redo,canUndo,canRedo} = useNailHistory(s,20)
const detailOpen = ref(false)
const openDecor = ref(false)
const initialOrnament = ref<OrnamentKind>()
const detailHand = ref<'left' | 'right'>('right')
const detailIndex = ref(2)

const scopeOptions: Array<{ id: StudioScope; label: string }> = [
  { id: 'single', label: '单甲' },
  { id: 'five', label: '五指' },
  { id: 'ten', label: '十指' },
]
const drawerTabs = [
  { id: 'color' as const, label: '底胶与颜色', icon: '◌' },
  { id: 'shape' as const, label: '甲型', icon: '◇' },
  { id: 'decor' as const, label: '装饰', icon: '✦' },
  { id: 'layout' as const, label: '排版', icon: '⊞' },
]
const colors = computed(() => s.catalogColors)
const colorFamilies = COLOR_FAMILY_ORDER.map((id) => ({ id, label: COLOR_FAMILY_LABEL[id] }))
colorFamilies.splice(1, 0,
  { id: 'fixed', label: '固定款式' },
  { id: 'material', label: '材质' },
  { id: 'sample', label: '灵感样板' },
  { id: 'new', label: '本期新色' },
)
const newColorCodes = new Set(NEW_COLORS.map(color => color.code))
const atelierColorCodes = new Set(ATELIER_COLORS.map(color => color.code))
const shapes = SHAPE_ORDER.map((id) => ({ id, ...SHAPE_META[id] }))
const quickOrnaments: OrnamentKind[] = ['bead', 'crystal', 'chain', 'butterfly', 'flower', 'rays', 'bow', 'emerald']
const visibleColors = computed(() => {
  if (colorFamily.value === 'all') return colors.value
  if (colorFamily.value === 'sample') {
    const byCode = new Map(colors.value.map(color => [color.code, color]))
    return VIDEO_SAMPLE_COLORS.flatMap(({ code }) => byCode.get(code) ?? [])
  }
  if (colorFamily.value === 'new') return colors.value.filter(color => color.isNew ?? newColorCodes.has(color.code))
    .sort((a, b) => Number(atelierColorCodes.has(b.code)) - Number(atelierColorCodes.has(a.code)))
  return colors.value.filter(color => color.family === colorFamily.value)
})
const drawerCount = computed(() => {
  if (colorFamily.value === 'fixed') return `${FIXED_NAIL_STYLES.length} 款`
  if (colorFamily.value === 'material') return `${Object.keys(MATERIALS).length} 款`
  return `${visibleColors.value.length} 色`
})
const selectedColor = computed(() => s.currentLook.hands[s.selectedHand][s.selectedNail])
const selectedFixedStyle = computed(() => findFixedNailStyle(selectedColor.value.fixedStyle))
const fixedGalleryActive = computed(() => drawerTab.value === 'color' && colorFamily.value === 'fixed')
const canvasHint = computed(() => {
  if (fixedGalleryActive.value) return '轻触甲片，选择放置位置'
  if (drawerTab.value === 'layout') return '按住甲片拖动，调整十指排版'
  return '轻触甲片，进入精细编辑'
})
const finishLabel = computed(() => {
  if (selectedColor.value.finish === 'cat') return magnetStyles[readMagnet(selectedColor.value.magnet)?.kind ?? 0] + '猫眼'
  const { material, finish, color } = selectedColor.value
  const name = material ? MATERIALS[material]?.color.name : undefined
  return name && name !== color.name ? name : FINISH_META[finish].label
})
const scopeHasMaterial = computed(() => {
  if (s.studioScope === 'single') return Boolean(selectedColor.value.material && !selectedFixedStyle.value)
  const targetHands = s.studioScope === 'five' ? [s.selectedHand] : hands
  return targetHands.some(hand => s.currentLook.hands[hand].some(nail => nail.material && !nail.fixedStyle))
})
const scopeHint = computed(() => {
  if (s.studioScope === 'single') return '当前甲片'
  if (s.studioScope === 'five') return s.selectedHand === 'right' ? '右手五指' : '左手五指'
  return '左右手十指'
})

const fingers = ['拇指', '食指', '中指', '无名指', '小指']
const placementControls = [
  { field: 'size', label: '大小', unit: '%', ...STUDIO_NAIL_SIZE },
  { field: 'angle', label: '角度', unit: '°', ...STUDIO_NAIL_ANGLE },
] as const
const sliderPreview = ref<StudioNailPlacement>()
const dragPreview = ref<{ hand: Hand; index: number; placement: StudioNailPlacement }>()
const selectedPlacement = computed(() => sliderPreview.value ?? savedPlacement(s.selectedHand, s.selectedNail))

function savedPlacement(hand: Hand, index: number) {
  return s.currentLook.studioLayout?.[hand]?.[index] ?? defaultStudioPlacement(index, hand)
}

function nailStyle(hand: Hand, index: number) {
  const drag = dragPreview.value
  const placement = drag?.hand === hand && drag.index === index ? drag.placement
    : s.selectedHand === hand && s.selectedNail === index ? selectedPlacement.value
      : savedPlacement(hand, index)
  return studioNailStyle(index, hand, s.studioHandScale[hand], placement)
}

function writePlacement(hand: Hand, index: number, next?: StudioNailPlacement) {
  const current = savedPlacement(hand, index)
  if (next && current.x === next.x && current.y === next.y && current.size === next.size && current.angle === next.angle) return
  if (!next && !s.currentLook.studioLayout?.[hand]?.[index]) return
  snapshot()
  const layout = s.currentLook.studioLayout ?? { left: {}, right: {} }
  if (next) layout[hand][index] = next
  else delete layout[hand][index]
  if (Object.keys(layout.left).length || Object.keys(layout.right).length) s.currentLook.studioLayout = layout
  else delete s.currentLook.studioLayout
}

function adjustNail(field: 'size' | 'angle', event: { detail: { value: number } }, commit: boolean) {
  const { selectedHand: hand, selectedNail: index } = s
  const next = { ...savedPlacement(hand, index), [field]: event.detail.value }
  if (commit) {
    writePlacement(hand, index, next)
    sliderPreview.value = undefined
  } else {
    sliderPreview.value = next
  }
}

function resetNail() {
  sliderPreview.value = undefined
  writePlacement(s.selectedHand, s.selectedNail)
}

function setLayoutSize(event: { detail: { value: number } }) {
  s.studioHandScale[layoutHand.value] = studioHandScale(event.detail.value)
}

type Point = { clientX: number; clientY: number; identifier?: number }
type TouchInput = { touches: ArrayLike<Point>; changedTouches: ArrayLike<Point>; preventDefault?: () => void }
interface Drag {
  hand: Hand
  index: number
  origin: StudioNailPlacement
  start: Point
  latest: Point
  rect?: { width: number; height: number }
  released: boolean
}
const instance = getCurrentInstance()
let drag: Drag | undefined

function startDrag(point: Point | undefined, hand: Hand, index: number) {
  if (drawerTab.value !== 'layout' || !point || (drag && !drag.released)) return
  cancelDrag()
  app.selectNail(hand, index)
  const current: Drag = { hand, index, origin: { ...savedPlacement(hand, index) }, start: point, latest: point, released: false }
  drag = current

  // #ifdef H5
  const bounds = (instance?.proxy?.$el as HTMLElement | undefined)?.querySelector('.fan-hand')?.getBoundingClientRect()
  if (bounds?.width && bounds.height) {
    current.rect = bounds
    return
  }
  // #endif
  uni.createSelectorQuery().in(instance?.proxy).select('.fan-hand').boundingClientRect(bounds => {
    if (drag !== current) return
    if (!bounds || Array.isArray(bounds) || !bounds.width || !bounds.height) return cancelDrag()
    current.rect = { width: bounds.width, height: bounds.height }
    updateDrag(current)
    if (current.released) finishDrag()
  }).exec()
}

function updateDrag(current: Drag) {
  if (!current.rect) return
  const dx = current.latest.clientX - current.start.clientX
  const dy = current.latest.clientY - current.start.clientY
  if (!dragPreview.value && Math.hypot(dx, dy) < 3) return
  dragPreview.value = {
    hand: current.hand,
    index: current.index,
    placement: moveStudioPlacement(current.origin, dx / current.rect.width * 100, dy / current.rect.height * 100),
  }
}

function moveDrag(point?: Point) {
  if (!drag || !point) return
  drag.latest = point
  updateDrag(drag)
}

function finishDrag(point?: Point) {
  if (!drag) return
  moveDrag(point)
  if (!drag.rect) {
    drag.released = true
    return
  }
  const pending = dragPreview.value
  if (pending) writePlacement(pending.hand, pending.index, pending.placement)
  cancelDrag()
}

function cancelDrag() {
  drag = undefined
  dragPreview.value = undefined
  // #ifdef H5
  window.removeEventListener('mousemove', moveDrag)
  window.removeEventListener('mouseup', finishDrag)
  window.removeEventListener('blur', cancelDrag)
  // #endif
}

function trackedTouch(points: ArrayLike<Point>) {
  return drag ? Array.from(points).find(point => point.identifier === drag?.start.identifier) : undefined
}

function touchStart(event: TouchInput, hand: Hand, index: number) {
  startDrag(event.changedTouches[0] ?? event.touches[0], hand, index)
}

function touchMove(event: TouchInput) {
  if (!drag) return
  event.preventDefault?.()
  moveDrag(trackedTouch(event.touches))
}

function touchEnd(event: TouchInput) {
  const point = trackedTouch(event.changedTouches)
  if (point) finishDrag(point)
}

// #ifdef H5
function mouseStart(event: MouseEvent) {
  if (drawerTab.value !== 'layout' || event.button !== 0) return
  const piece = (event.target as Element | null)?.closest<HTMLElement>('[data-layout-hand]')
  const hand = piece?.dataset.layoutHand
  if (!piece || (hand !== 'left' && hand !== 'right')) return
  event.preventDefault()
  startDrag(event, hand, Number(piece.dataset.layoutIndex))
  window.addEventListener('mousemove', moveDrag)
  window.addEventListener('mouseup', finishDrag)
  window.addEventListener('blur', cancelDrag)
}

onMounted(() => (instance?.proxy?.$el as HTMLElement).addEventListener('mousedown', mouseStart))
onBeforeUnmount(() => (instance?.proxy?.$el as HTMLElement).removeEventListener('mousedown', mouseStart))
// #endif

watch([drawerTab, () => s.currentLook], cancelDrag)
watch([drawerTab, () => s.currentLook, () => s.selectedHand, () => s.selectedNail], () => { sliderPreview.value = undefined })
onBeforeUnmount(cancelDrag)

function paletteStyle(hex: string) {
  return {
    background: `radial-gradient(circle at 31% 21%, ${lighten(hex, 0.5)} 0%, ${hex} 41%, ${hex} 67%, ${lighten(hex, 0.1)} 100%)`,
  }
}

function tapNail(hand: Hand, index: number) {
  if (drawerTab.value === 'layout' || fixedGalleryActive.value) app.selectNail(hand, index)
  else openNailDetail(hand, index)
}

function openNailDetail(hand: 'left' | 'right', index: number, decor = false, kind?: OrnamentKind) {
  openDecor.value = decor
  initialOrnament.value = kind
  app.selectNail(hand, index)
  app.setStudioScope('single')
  detailHand.value = hand
  detailIndex.value = index
  detailOpen.value = true
}

function chooseColor(colorId: string) {
  snapshot()
  app.applyPolish(colorId, s.studioScope)
}

function chooseMaterial(id?: NailMaterial) {
  snapshot()
  app.applyMaterial(id, s.studioScope)
}

function placeFixedStyle(id: FixedNailStyleId, scope: StudioScope) {
  snapshot()
  app.applyFixedNailStyle(id, scope)
  app.setStudioScope(scope)
  fixedPreview.value = null
  app.showToast('已放到工作台')
}

function removeFixedStyle() {
  snapshot()
  app.applyFixedNailStyle(undefined)
}

function chooseShape(shape: NailShape) {
  if (shape === s.currentLook.shape) return
  snapshot()
  app.setShape(shape)
}

function previewReference() {
  const url = s.studioReference?.url
  if (!url) return
  uni.previewImage({
    current: url,
    urls: [url],
    fail: () => app.showToast('参考原图暂时无法打开'),
  })
}

function clearDesign() {
  snapshot()
  const base = s.catalogColors.find((color) => color.code === 'AY-N02') ?? s.catalogColors[0]
  ;(['left', 'right'] as const).forEach((hand) => {
    s.currentLook.hands[hand].forEach((nail) => {
      if (base) nail.color = { ...base }
      nail.finish = 'gloss'
      delete nail.material
      delete nail.fixedStyle
      nail.decor = 'none'
      delete nail.ornaments
      nail.line = 'none'
    })
  })
  app.showToast('已清空设计，可撤销')
}

function completeDesign() {
  if (app.saveDesignToWorks()) app.openDesignResult()
}
</script>

<style scoped>
.place-charms { width:100%; background:#f0dfcd; border-radius:12px; margin:0 0 9px; font-size:14px; color:#66412b; }
.palette-sample-plate { width: 23px; height: 36px; margin: auto; }
.palette-sample-name { display: block; margin: 4px 0 0; font-size: 10px; color: #674831; }
.layout-controls { padding: 10px 1px; }
.layout-heading { display: flex; align-items: center; justify-content: space-between; color: #674831; font-size: 13px; font-weight: 700; }
.layout-group { margin: 7px 0 5px; }
.layout-hands { display: flex; gap: 7px; }
.layout-hand, .layout-reset {
  margin: 0;
  padding: 0 12px;
  border: 1px solid #e2cdb9;
  border-radius: 18px;
  background: #f7e9dc;
  color: #6d4b35;
  line-height: 34px;
  font-size: 12px;
}
.layout-hand.active { background: #694732; border-color: #694732; color: #fff5e6; }
.layout-hand::after, .layout-reset::after { border: 0; }
.layout-reset[disabled] { opacity: 0.5; }
.layout-size { display: flex; align-items: center; gap: 7px; color: #624d3c; font-size: 12px; font-variant-numeric: tabular-nums; }
.layout-size slider { flex: 1; min-width: 0; margin: 0 6px; }
.layout-size text { flex: none; }
.layout-size text:last-child { width: 36px; text-align: right; }
.studio-screen {
  height: 100%;
  min-height: 0;
  display: flex;
  flex-direction: column;
  padding: 16px 18px 0;
  background:
    radial-gradient(circle at 96% 2%, rgba(234, 215, 196, 0.6), transparent 23%),
    #f8f1e7;
}

.studio-topbar {
  flex: none;
  display: flex;
  flex-direction: row;
  align-items: flex-start;
  justify-content: space-between;
  gap: 8px;
}

.studio-topbar-left {
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.studio-workname {
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 12px;
  color: #6d4b34;
  letter-spacing: 0.4px;
}

.studio-topbar-actions {
  flex: none;
  display: flex;
  flex-direction: row;
  gap: 6px;
}

.studio-reference {
  display: flex;
  align-items: center;
  gap: 5px;
  margin: 0;
  padding: 3px 7px 3px 3px;
  border: 1px solid rgba(101, 73, 50, .18);
  border-radius: 10px;
  background: #fbf2e7;
  color: #684b36;
  font-size: 10px;
  line-height: 1;
  white-space: nowrap;
}

.studio-reference::after { border: 0; }
.studio-reference-thumb {
  width: 26px;
  height: 26px;
  border-radius: 6px;
  background: #eadac9;
}

.history-button {
  width: 30px;
  height: 30px;
  border-radius: 50%;
  border: 1px solid rgba(101, 73, 50, 0.16);
  background: rgba(255, 250, 243, 0.55);
  display: flex;
  align-items: center;
  justify-content: center;
  color: #6b523e;
  font-family: Georgia, serif;
  font-size: 18px;
  line-height: 1;
}

.history-button:disabled {
  opacity: 0.3;
}

.studio-heading {
  flex: none;
  display: flex;
  flex-direction: row;
  align-items: flex-end;
  justify-content: space-between;
  margin-top: 8px;
  padding-bottom: 12px;
}

.studio-title {
  font-family: 'Noto Serif SC', 'Songti SC', 'SimSun', serif;
  font-size: 27px;
  font-weight: 500;
  line-height: 1.28;
  letter-spacing: 0.8px;
  color: #2a2019;
}

.studio-subtitle {
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 11.5px;
  letter-spacing: 0.3px;
  color: #9a7c62;
}

.autosave-status {
  display: flex;
  flex-direction: row;
  align-items: center;
  gap: 5px;
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 10px;
  color: #a68a70;
}

.autosave-dot {
  width: 5px;
  height: 5px;
  border-radius: 50%;
  background: #b38a60;
}

.ai-wear-entry {
  flex: none;
  display: flex;
  flex-direction: row;
  align-items: center;
  gap: 12px;
  margin: 2px 0 12px;
  padding: 11px 14px;
  border-radius: 18px;
  background: linear-gradient(115deg, #241b16 0%, #3a2a20 100%);
  color: #fffaf1;
  box-shadow: 0 6px 18px rgba(45, 31, 23, 0.12);
}

.ai-wear-mark {
  flex: none;
  width: 36px;
  height: 36px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 16px;
  color: #e0c19a;
  background: rgba(255, 250, 241, 0.08);
  border: 1px solid rgba(224, 193, 154, 0.28);
}

.ai-wear-copy {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 3px;
}

.ai-wear-title {
  font-family: 'Noto Serif SC', 'Songti SC', serif;
  font-size: 17px;
  letter-spacing: 0.6px;
  color: #fffaf1;
}

.ai-wear-sub {
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 10.5px;
  letter-spacing: 0.2px;
  color: rgba(255, 250, 241, 0.68);
}

.ai-wear-arrow {
  flex: none;
  font-family: Georgia, serif;
  font-size: 17px;
  color: #d8b88e;
}

.canvas-shell {
  --nail-gloss-angle: 128deg;
  position: relative;
  flex: none;
  height: 184px;
  border-radius: 22px;
  overflow: hidden;
  background:
    radial-gradient(circle at 50% 28%, rgba(255, 252, 245, 0.72), transparent 58%),
    linear-gradient(150deg, #f0e4d5 0%, #eadbc9 52%, #decab7 100%);
  box-shadow:
    inset 0 0 0 1px rgba(255, 250, 241, 0.4),
    0 11px 24px rgba(73, 48, 31, 0.07);
}

.canvas-grain {
  position: absolute;
  inset: 0;
  opacity: 0.18;
  background-image:
    radial-gradient(circle at 20% 30%, rgba(255, 255, 255, 0.55) 0 0.6px, transparent 0.9px),
    radial-gradient(circle at 70% 60%, rgba(88, 55, 34, 0.16) 0 0.5px, transparent 0.8px);
  background-size: 8px 8px, 13px 13px;
  pointer-events: none;
}

.canvas-label {
  position: absolute;
  top: 13px;
  z-index: 6;
  pointer-events: none;
  font-family: 'Manrope', sans-serif;
  font-size: 8.5px;
  letter-spacing: 1.2px;
  color: rgba(122, 91, 64, 0.52);
}

.left-label {
  left: 16px;
}

.right-label {
  right: 16px;
}

.fan-hand {
  position: absolute;
  top: 0;
  width: 100%;
  height: 100%;
  pointer-events: none;
}

.left-hand {
  left: 0;
}

.right-hand {
  right: 0;
}

.studio-nail {
  position: absolute;
  pointer-events: auto;
  transform-origin: center center;
  transform: translate(-50%, -50%) rotate(var(--nail-rotation)) scale(var(--nail-scale)) scale(var(--nail-stage-fit, 1));
}

.layout-enabled .studio-nail { cursor: grab; touch-action: none; }
.layout-enabled .studio-nail:active { cursor: grabbing; opacity: 1; }
.layout-enabled .current-nail { z-index: 4; }

.studio-nail:active {
  opacity: 0.9;
}

.canvas-center-mark {
  position: absolute;
  z-index: 5;
  left: 50%;
  top: 26px;
  bottom: 16px;
  width: 1px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: space-between;
  transform: translateX(-0.5px);
  opacity: 0.16;
  pointer-events: none;
}

.center-dot {
  width: 3px;
  height: 3px;
  border-radius: 50%;
  background: #9f7b5b;
}

.center-line {
  width: 1px;
  flex: 1;
  background: linear-gradient(to bottom, transparent, #9f7b5b 35%, #9f7b5b 65%, transparent);
}

.canvas-toolbar {
  flex: none;
  display: flex;
  flex-direction: row;
  align-items: center;
  gap: 9px;
  margin-top: 9px;
  min-height: 32px;
}

.scope-tabs {
  display: flex;
  flex-direction: row;
  padding: 3px;
  border-radius: 15px;
  background: rgba(232, 218, 203, 0.66);
}

.scope-tab {
  min-width: 48px;
  height: 28px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 12px;
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 12px;
  color: #8a6d55;
  transition: background 160ms ease, color 160ms ease;
}

.scope-tab.active {
  background: #2f241d;
  color: #f8ecde;
  box-shadow: 0 2px 7px rgba(57, 38, 24, 0.14);
}

.scope-hint {
  flex: 1;
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 11px;
  color: #9d8168;
  letter-spacing: 0.2px;
}

.clear-button {
  display: flex;
  flex-direction: row;
  align-items: center;
  gap: 5px;
  height: 30px;
  padding: 0 11px;
  border: 1px solid rgba(119, 88, 62, 0.18);
  border-radius: 15px;
  background: rgba(255, 250, 243, 0.42);
  color: #806651;
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 11px;
}

.clear-icon {
  font-family: Arial, sans-serif;
  font-size: 13px;
  opacity: 0.7;
}

.design-drawer {
  flex: 1;
  min-height: 0;
  position: relative;
  display: flex;
  flex-direction: column;
  margin: 8px -18px 0;
  padding: 0 18px;
  border-radius: 26px 26px 0 0;
  background: #fbf5ec;
  box-shadow: 0 -8px 28px rgba(70, 45, 28, 0.055);
  border-top: 1px solid rgba(112, 82, 58, 0.1);
}

.drawer-handle {
  width: 36px;
  height: 3px;
  margin: 9px auto 6px;
  border-radius: 3px;
  background: rgba(106, 77, 54, 0.18);
}

.drawer-tabs {
  flex: none;
  height: 40px;
  display: flex;
  flex-direction: row;
  align-items: center;
  gap: 6px;
  border-bottom: 1px solid rgba(105, 78, 55, 0.09);
}

.drawer-tab {
  flex: none;
  height: 32px;
  padding: 0 8px;
  border-radius: 16px;
  display: flex;
  flex-direction: row;
  align-items: center;
  gap: 5px;
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 12px;
  color: #8f745e;
}

.drawer-tab.active {
  background: rgba(235, 223, 209, 0.7);
  color: #4e3929;
}

.drawer-tab-icon {
  font-family: Georgia, serif;
  font-size: 14px;
  color: #b08357;
}

.drawer-tab-spacer {
  flex: 1;
}

.drawer-color-count {
  flex: none;
  white-space: nowrap;
  font-family: 'Manrope', sans-serif;
  font-size: 9px;
  letter-spacing: 1px;
  color: #b29479;
}

.category-scroll {
  flex: none;
  width: 100%;
  margin-top: 6px;
  white-space: nowrap;
}

.category-row {
  display: inline-flex;
  flex-direction: row;
  gap: 6px;
  padding: 1px 1px 3px;
}

.category-chip {
  height: 27px;
  padding: 0 13px;
  border-radius: 15px;
  display: flex;
  align-items: center;
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 12px;
  color: #8d725b;
  border: 1px solid transparent;
}

.category-chip.active {
  border-color: rgba(128, 92, 61, 0.27);
  background: rgba(255, 250, 242, 0.55);
  color: #5e4634;
}

.palette-scroll {
  flex: 1;
  min-height: 0;
  width: 100%;
  margin-top: 5px;
}

.palette-grid {
  display: flex;
  flex-direction: row;
  flex-wrap: wrap;
  padding: 3px 0 6px;
}

.palette-cell {
  width: 20%;
  padding: 4px 2px 5px;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
}

.palette-swatch-shell {
  position: relative;
  width: 44px;
  height: 44px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.palette-swatch {
  width: 38px;
  height: 41px;
  border-radius: 46% 46% 41% 41% / 37% 37% 50% 50%;
  position: relative;
  border: 1px solid rgba(76, 47, 29, 0.15);
  box-shadow:
    inset 0 2px 2px rgba(255, 255, 255, 0.35),
    0 3px 6px rgba(84, 53, 34, 0.1);
}

.palette-cell.active .palette-swatch {
  box-shadow:
    0 0 0 2px #fbf5ec,
    0 0 0 3px #b7875b,
    0 4px 8px rgba(84, 53, 34, 0.12);
}

.palette-swatch-shine {
  position: absolute;
  left: 10px;
  top: 6px;
  width: 7px;
  height: 14px;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.36);
  transform: rotate(-20deg);
}

.palette-swatch-glow {
  position: absolute;
  right: 8px;
  bottom: 6px;
  width: 10px;
  height: 5px;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.15);
}

.swatch-check {
  position: absolute;
  right: 1px;
  bottom: 2px;
  width: 16px;
  height: 16px;
  border-radius: 50%;
  background: #2f241d;
  color: #f8edde;
  display: flex;
  align-items: center;
  justify-content: center;
  font-family: Arial, sans-serif;
  font-size: 9px;
  border: 1px solid rgba(255, 249, 239, 0.4);
}

.palette-code {
  font-family: 'Manrope', sans-serif;
  font-size: 9px;
  letter-spacing: 0.3px;
  color: #9a7f66;
}

.option-scroll {
  flex: 1;
  min-height: 0;
  width: 100%;
}

.shape-options {
  display: flex;
  flex-direction: row;
  gap: 8px;
  padding-top: 16px;
}

.shape-card {
  flex: 1;
  padding: 12px 3px 10px;
  border-radius: 16px;
  border: 1px solid transparent;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 5px;
  background: rgba(242, 231, 218, 0.5);
}

.shape-card.active {
  background: rgba(255, 250, 242, 0.8);
  border-color: rgba(151, 112, 77, 0.4);
}

.shape-card-figure {
  width: 44px;
  height: 60px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.shape-outline {
  width: 26px;
  height: 47px;
  border: 1px solid #9e7a5b;
  opacity: 0.7;
}

.outline-almond {
  border-radius: 50% 50% 34% 34% / 58% 58% 42% 42%;
}

.outline-squoval {
  border-radius: 36% 36% 24% 24% / 25% 25% 18% 18%;
}

.outline-square {
  border-radius: 18% 18% 12% 12% / 10% 10% 8% 8%;
}

.outline-coffin {
  border-radius: 47% 47% 22% 22% / 48% 48% 12% 12%;
}

.shape-card-name {
  font-family: 'Noto Serif SC', 'Songti SC', serif;
  font-size: 13px;
  color: #4f392a;
}

.shape-card-note {
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 10px;
  color: #a08870;
}

.decor-options {
  display: flex;
  flex-direction: row;
  gap: 7px;
  padding-top: 16px;
}

.decor-card {
  margin: 0;
  flex: 1;
  min-width: 0;
  padding: 10px 2px 9px;
  border-radius: 16px;
  border: 1px solid transparent;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  background: rgba(242, 231, 218, 0.5);
}

.decor-card::after { border: 0; }

.decor-figure {
  width: 32px;
}

.decor-name {
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 11px;
  color: #816956;
}

.option-note {
  margin: 18px 2px 14px;
  padding-top: 12px;
  border-top: 1px solid rgba(109, 80, 56, 0.1);
  display: flex;
  flex-direction: column;
  gap: 5px;
}

.option-note-label {
  font-family: 'Manrope', sans-serif;
  font-size: 9px;
  letter-spacing: 1.2px;
  color: #b59679;
}

.option-note-copy {
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 11px;
  line-height: 1.7;
  color: #9c826b;
}

.drawer-footer {
  position: relative;
  flex: none;
  display: flex;
  flex-direction: row;
  align-items: center;
  gap: 10px;
  padding: 7px 0 8px;
}

.drawer-footer::before {
  content: '';
  position: absolute;
  left: -18px;
  right: -18px;
  top: -11px;
  height: 11px;
  background: linear-gradient(to bottom, rgba(251, 245, 236, 0), #fbf5ec);
  pointer-events: none;
}

.current-color {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: row;
  align-items: center;
  gap: 8px;
}

.current-color-dot {
  width: 30px;
  height: 30px;
  flex: none;
  border-radius: 50%;
  border: 1px solid rgba(255, 249, 240, 0.7);
  box-shadow:
    inset 0 1px 3px rgba(255, 255, 255, 0.36),
    0 2px 4px rgba(74, 46, 28, 0.12);
}

.current-color-copy {
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.current-color-name {
  font-family: 'Noto Serif SC', 'Songti SC', serif;
  font-size: 13px;
  color: #523d2d;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.current-color-meta {
  font-family: 'Manrope', 'Noto Sans SC', sans-serif;
  font-size: 9.5px;
  color: #9c8067;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.complete-button {
  flex: none;
  width: 46%;
  height: 44px;
  border-radius: 22px;
  padding: 0 16px;
  background: #2b211b;
  color: #f8ecde;
  display: flex;
  flex-direction: row;
  align-items: center;
  justify-content: space-between;
  font-family: 'Noto Sans SC', 'PingFang SC', sans-serif;
  font-size: 13px;
  letter-spacing: 0.4px;
  box-shadow: 0 7px 16px rgba(46, 32, 22, 0.14);
}

.complete-arrow {
  font-family: Georgia, serif;
  color: #d6b488;
  font-size: 16px;
}

.studio-screen {
  padding: calc(14px + env(safe-area-inset-top)) var(--app-gutter, 18px) 0;
}

.studio-workname {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.studio-subtitle,
.autosave-status,
.scope-hint,
.current-color-meta {
  color: var(--app-muted, #735b48);
}

.autosave-status {
  flex: none;
  white-space: nowrap;
}

.history-button {
  width: 40px;
  height: 40px;
}

.ai-wear-sub {
  font-size: 12px;
  color: #e1cdbb;
}

.scope-tab,
.clear-button,
.drawer-tab {
  min-height: 36px;
}

.category-chip {
  min-height: 31px;
}

.complete-button {
  width: auto;
  min-width: 144px;
  gap: 10px;
  white-space: nowrap;
}

.drawer-tab {
  white-space: nowrap;
}

.palette-scroll,
.option-scroll {
  height: 0;
}

@media (max-width: 360px) {
  .scope-hint {
    visibility: hidden;
  }

  .studio-title {
    font-size: 24px;
  }

  .drawer-tab {
    padding: 0 8px;
    gap: 4px;
  }

  .drawer-color-count {
    display: none;
  }
}

@media (max-height: 720px) {
  .canvas-shell {
    height: 126px;
  }

  .fan-hand { --nail-stage-fit: .76; }

  .studio-heading {
    margin-top: 3px;
    padding-bottom: 8px;
  }

  .drawer-handle {
    display: none;
  }

  .palette-swatch-shell {
    width: 36px;
    height: 36px;
  }

  .palette-swatch {
    width: 30px;
    height: 34px;
  }

  .ai-wear-entry {
    margin-bottom: 8px;
    padding-top: 8px;
    padding-bottom: 8px;
  }
}

@media (max-height: 590px) {
  .studio-screen {
    overflow-y: auto;
  }

  .design-drawer {
    flex: none;
    height: 260px;
  }
}

/* #ifdef H5 */
@media (min-width: 900px) and (min-height: 590px) {
  .studio-screen {
    display: grid;
    grid-template-columns: minmax(0, 1.2fr) minmax(260px, 0.9fr);
    grid-template-rows: auto auto auto minmax(0, 1fr) auto;
    align-content: start;
    column-gap: 18px;
    padding: 22px var(--app-gutter, 28px);
  }

  .studio-topbar,
  .studio-heading,
  .ai-wear-entry,
  .canvas-shell,
  .canvas-toolbar {
    grid-column: 1;
  }

  .studio-heading {
    align-items: flex-start;
    gap: 8px;
  }

  .studio-title {
    font-size: clamp(25px, 3vw, 42px);
  }

  .canvas-shell {
    height: auto;
    min-height: 160px;
  }

  .fan-hand {
    top: max(13%, calc(50% - 145px));
    height: min(74%, 290px);
  }

  .design-drawer {
    grid-column: 2;
    grid-row: 1 / 6;
    margin: 0;
    padding: 12px 14px 4px;
    border: 1px solid var(--app-line, #e6d8ca);
    border-radius: 20px;
  }

  .drawer-handle {
    display: none;
  }

  .drawer-tab {
    padding: 0 7px;
  }

  .drawer-color-count {
    display: none;
  }

  .drawer-footer::before {
    left: -14px;
    right: -14px;
  }

  .shape-options,
  .decor-options {
    flex-wrap: wrap;
  }

  .shape-card,
  .decor-card {
    flex: 1 1 60px;
  }

  .complete-button {
    min-width: 126px;
    padding: 0 12px;
  }
}

@media (min-width: 1180px) {
  .studio-screen {
    column-gap: 24px;
  }

  .design-drawer {
    padding-inline: 18px;
  }

  .drawer-tab {
    padding-inline: 11px;
  }

  .drawer-color-count {
    display: block;
  }
}
/* #endif */
</style>
