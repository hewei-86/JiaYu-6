import { getCurrentInstance, onBeforeUnmount, watch, type Ref } from 'vue'
import type { Magnet } from '../utils/magnet'

export function useMagnetGesture(magnet:Readonly<Ref<Magnet>>, preview:Ref<Magnet|undefined>, tilt:Ref<number>, magnetic:Readonly<Ref<boolean>>, setMagnet:(v:Magnet)=>void) {
  const instance = getCurrentInstance()
  type PointEvent = { clientX?:number; clientY?:number; touches?:ArrayLike<{clientX:number;clientY:number}> }
  let gesture = 0
  let dragging = false
  let bounds: { left:number; top:number; width:number; height:number } | undefined

  function startBeam(event:PointEvent) {
    const id = ++gesture
    dragging = true
    const point = event.touches?.[0] ?? event
    const first = { clientX:point.clientX, clientY:point.clientY }
    uni.createSelectorQuery().in(instance!.proxy).select('.magnet-pad').boundingClientRect(rect => {
      if (id !== gesture || !rect || Array.isArray(rect) || !rect.width || !rect.height) return
      bounds = { left:rect.left!, top:rect.top!, width:rect.width, height:rect.height }
      moveBeam(first)
    }).exec()
  }
  function moveBeam(event:PointEvent) {
    const point = event.touches?.[0] ?? event
    if (!bounds || !dragging || point.clientX == null || point.clientY == null) return
    const percent = (n:number) => Math.max(0,Math.min(100,Math.round(n*100)))
    const x = percent((point.clientX-bounds.left)/bounds.width)
    const y = percent((point.clientY-bounds.top)/bounds.height)
    tilt.value = x/50-1
    preview.value = { ...magnet.value,x,y }
  }
  function stopBeam() {
    if (dragging && preview.value) setMagnet(preview.value)
    clearBeam()
  }
  function clearBeam() {
    gesture++
    dragging = false
    bounds = undefined
    preview.value = undefined
    tilt.value = 0
  }
  watch(magnetic, clearBeam)
  onBeforeUnmount(clearBeam)
  return {startBeam,moveBeam,stopBeam}
}
