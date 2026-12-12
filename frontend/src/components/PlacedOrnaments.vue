<template>
  <view class="ornament-layer" :class="{ editable }">
    <view v-for="(item, index) in items" :key="index" class="ornament"
      :class="{ selected: editable && selected === index }" :style="placement(item)">
      <view class="ornament-piece" :data-ornament-index="index" @tap.stop
        @touchstart.stop="touchStart($event, index)" @touchmove.stop.prevent="touchMove"
        @touchend.stop="touchEnd" @touchcancel.stop="cancel">
        <OrnamentGlyph :kind="item.kind" :tone="item.tone" :flip="item.flip" :tilt="editable && selected === index" />
      </view>
    </view>
  </view>
</template>

<script setup lang="ts">
import { getCurrentInstance, onBeforeUnmount, onMounted, watch } from 'vue'
import { bound, ORNAMENT_EDGE } from '../data/ornaments'
import type { NailOrnament } from '../types'
import { setOrnamentDrag } from '../composables/useAppStore'
import OrnamentGlyph from './OrnamentGlyph.vue'

const props = defineProps<{ items: NailOrnament[]; editable?: boolean; selected?: number }>()
const emit = defineEmits<{
  (e: 'select', index: number): void
  (e: 'move', index: number, x: number, y: number): void
  (e: 'pinch', index:number, size:number, angle:number):void
  (e: 'drag-start'): void
}>()
const instance = getCurrentInstance()

type Point = { clientX: number; clientY: number; identifier?: number }
type TouchInput = { touches: ArrayLike<Point>; changedTouches: ArrayLike<Point> }
type PlateRect = { left: number; top: number; width: number; height: number }
interface Drag {
  index: number
  origin: NailOrnament
  start: Point
  latest: Point
  rect?: PlateRect
  started: boolean
  released: boolean
}
let gesture: Drag | null = null

function placement(item: NailOrnament) {
  return {
    left: item.x + '%',
    top: item.y + '%',
    width: item.size * (1 - .12 * Math.pow((item.x - 50) / 42, 2)) + '%',
    height: item.size + '%',
    transform: `translate(-50%, -50%) rotate(${item.angle}deg)`,
  }
}

function start(point: Point | undefined, index: number) {
  if (!props.editable || !point || !props.items[index]) return
  cancel()
  emit('select', index)
  const pointer = { clientX: point.clientX, clientY: point.clientY, identifier: point.identifier }
  const drag: Drag = { index, start: pointer, latest: pointer, origin: { ...props.items[index] }, started: false, released: false }
  gesture = drag

  // #ifdef H5
  const rect = (instance?.proxy?.$el as HTMLElement | undefined)?.closest('.nail-body')?.getBoundingClientRect()
  if (rect?.width && rect.height) {
    drag.rect = rect
    return
  }
  // #endif

  // The native component boundary prevents querying the parent. This layer fills the plate exactly.
  uni.createSelectorQuery().in(instance?.proxy).select('.ornament-layer').boundingClientRect(rect => {
    if (gesture !== drag) return
    if (Array.isArray(rect) || !rect?.width || !rect.height || rect.left == null || rect.top == null) {
      cancel()
      return
    }
    const { left, top, width, height } = rect
    drag.rect = { left, top, width, height }
    updatePosition(drag)
    if (drag.released) cancel()
  }).exec()
}

function updatePosition(drag: Drag) {
  if (!drag.rect || pinch) return
  const { left, top, width, height } = drag.rect
  const { latest, start, origin, index } = drag
  if (!drag.started && Math.hypot(latest.clientX - start.clientX, latest.clientY - start.clientY) < 3) return
  const grabX = start.clientX - (left + origin.x / 100 * width)
  const grabY = start.clientY - (top + origin.y / 100 * height)
  const x = bound((latest.clientX - grabX - left) / width * 100, ORNAMENT_EDGE, 100 - ORNAMENT_EDGE)
  const y = bound((latest.clientY - grabY - top) / height * 100, ORNAMENT_EDGE, 100 - ORNAMENT_EDGE)
  const item = props.items[index]
  if (!item || (item.x === x && item.y === y)) return
  if (!drag.started) {
    drag.started = true
    setOrnamentDrag(true)
    emit('drag-start')
  }
  emit('move', index, x, y)
}

function move(point?: Point) {
  if (!gesture || !point) return
  gesture.latest = { clientX: point.clientX, clientY: point.clientY }
  updatePosition(gesture)
}

function finish(point?: Point) {
  if (!gesture) return
  move(point)
  if (gesture.rect) cancel()
  else gesture.released = true
}

function cancel() {
  pinch = undefined
  if (gesture?.started) setOrnamentDrag(false)
  gesture = null
  // #ifdef H5
  window.removeEventListener('mousemove', move)
  window.removeEventListener('mouseup', finish)
  window.removeEventListener('blur', cancel)
  // #endif
}

function currentTouch(points: ArrayLike<Point>) {
  if (!gesture) return undefined
  const identifier = gesture.start.identifier
  return Array.from(points).find(point => point.identifier === identifier)
}

function touchStart(event: TouchInput, index: number) {
  if (!gesture || gesture.released) start(event.changedTouches[0] ?? event.touches[0], index)
}
let pinch: { distance:number; angle:number; item:NailOrnament } | undefined
function touchMove(event: TouchInput) {
  const drag = gesture
  if (!drag) return
  if (event.touches.length < 2) {
    if (!pinch) move(currentTouch(event.touches))
    return
  }
  const a = event.touches[0], b = event.touches[1]
  const dx = b.clientX-a.clientX, dy = b.clientY-a.clientY
  const distance = Math.hypot(dx,dy)
  const angle = Math.atan2(dy,dx)*180/Math.PI
  if (!pinch) {
    pinch = { distance:Math.max(1,distance), angle, item:{...props.items[drag.index]} }
    return
  }
  const size = bound(pinch.item.size*distance/pinch.distance,12,54)
  const rotation = Math.round((pinch.item.angle+angle-pinch.angle+900)%360-180)
  if (!drag.started) {
    drag.started = true
    setOrnamentDrag(true)
    emit('drag-start')
  }
  emit('pinch',drag.index,size,rotation)
}
function touchEnd(event: TouchInput) {
  if (pinch) return cancel()
  const point = currentTouch(event.changedTouches)
  if (point) finish(point)
}
// #ifdef H5
function mouseStart(event: MouseEvent) {
  if (event.button !== 0 || !props.editable) return
  const piece = (event.target as Element | null)?.closest<HTMLElement>('[data-ornament-index]')
  if (!piece) return
  event.preventDefault()
  event.stopPropagation()
  start(event, Number(piece.dataset.ornamentIndex))
  window.addEventListener('mousemove', move)
  window.addEventListener('mouseup', finish)
  window.addEventListener('blur', cancel)
}
// uni-app normalizes view events and omits MouseEvent.button.
onMounted(() => (instance?.proxy?.$el as HTMLElement).addEventListener('mousedown', mouseStart))
onBeforeUnmount(() => (instance?.proxy?.$el as HTMLElement).removeEventListener('mousedown', mouseStart))
// #endif

watch(() => props.editable, editable => { if (!editable) cancel() })
onBeforeUnmount(cancel)
</script>

<style scoped>
.ornament-layer {
  position: absolute;
  inset: 0;
  z-index: 5;
  pointer-events: none;
}
.ornament {
  position: absolute;
  display: flex;
  align-items: center;
  justify-content: center;
}
.ornament-piece { position: relative; width: 100%; }
.editable .ornament-piece { pointer-events: auto; cursor: grab; touch-action: none; }
.editable .ornament-piece:active { cursor: grabbing; }

.selected .ornament-piece::before,
.selected .ornament-piece::after {
  content: '';
  position: absolute;
  z-index: 2;
  pointer-events: none;
  box-sizing: border-box;
  border-radius: 50%;
}
.selected .ornament-piece::before {
  inset: -5%;
  border: 1px solid #fff8e3cf;
  box-shadow: 0 0 0 .5px #714d3770;
}
.selected .ornament-piece::after {
  top: -4%;
  right: -4%;
  width: 14%;
  height: 14%;
  min-width: 4px;
  min-height: 4px;
  background: #d3a367;
  border: 1px solid #fff9ec;
}
</style>
