import { computed,ref,type Ref } from 'vue'
import type { NailDesign, OrnamentKind, NailOrnament } from '../types'
import { ORNAMENT_LIMIT,newOrnament } from '../data/ornaments'

export function useOrnamentEditor(nail:Readonly<Ref<NailDesign>>, snapshot:()=>void, recent:Ref<OrnamentKind[]>, saveKinds:()=>void, showToast:(text:string)=>void) {
  function pinchItem(i:number,size:number,angle:number) {
    const item = nail.value.ornaments?.[i]
    if (item) Object.assign(item,{size,angle})
  }
  const selectedOrnament = ref(-1)
  const charmTrayOpen = ref(false)
  const picked = computed(() => nail.value.ornaments?.[selectedOrnament.value])
  type SliderField = 'size' | 'angle'
  type SliderInput = { detail: { value: number } }
  const sliderPreview = ref<Partial<Record<SliderField, number>> | null>(null)
  function addOrnament(kind: OrnamentKind) {
    appendOrnaments([newOrnament(kind, nail.value.ornaments ?? [])])
  }

  function appendOrnaments(added: NailOrnament[]) {
    const items = nail.value.ornaments ?? []
    if (items.length + added.length > ORNAMENT_LIMIT) {
      showToast('每片甲最多可放 12 件饰品')
      return
    }
    snapshot()
    const group = added.length > 1 ? Date.now() : undefined
    nail.value.ornaments = [...items, ...added.map(item => ({ ...item, group }))]
    recent.value = [...new Set([...added.map(item=>item.kind), ...recent.value])].slice(0,12)
    saveKinds()
    selectedOrnament.value = items.length
  }

  function moveOrnament(index: number, x: number, y: number) {
    const item = nail.value.ornaments?.[index]
    if (!item) return
    const group = item.group ? nail.value.ornaments!.filter(other=>other.group === item.group) : [item]
    const limit = (axis:'x'|'y',delta:number) => {
      const values = group.map(part=>part[axis])
      return Math.min(92-Math.max(...values),Math.max(8-Math.min(...values),delta))
    }
    const dx = limit('x',x-item.x), dy = limit('y',y-item.y)
    for (const part of group) {
      part.x += dx
      part.y += dy
    }
  }
  function previewSlider(field: SliderField, event: SliderInput) {
    sliderPreview.value = { [field]: event.detail.value }
  }
  function commitSlider(field: SliderField, event: SliderInput) {
    sliderPreview.value = null
    const item = picked.value
    const value = event.detail.value
    if (!item || item[field] === value) return
    snapshot()
    item[field] = value
  }
  function removeOrnament() {
    if (!picked.value) return
    snapshot()
    const remaining = nail.value.ornaments!.filter((_, i) => i !== selectedOrnament.value)
    nail.value.ornaments = remaining.length ? remaining : undefined
    selectedOrnament.value = Math.min(selectedOrnament.value, remaining.length - 1)
    if (!remaining.length) charmTrayOpen.value = true
  }
  function removeLegacyDecor() {
    snapshot()
    nail.value.decor = 'none'
  }
  function syncSelectedOrnament() {
    const last = (nail.value.ornaments?.length ?? 0) - 1
    selectedOrnament.value = Math.min(Math.max(selectedOrnament.value, 0), last)
  }

  return {selectedOrnament,charmTrayOpen,picked,sliderPreview,pinchItem,addOrnament,appendOrnaments,moveOrnament,previewSlider,commitSlider,removeOrnament,removeLegacyDecor,syncSelectedOrnament}
}
