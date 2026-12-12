import { styles as magnetStyles, preset, readMagnet, type Magnet } from '../utils/magnet'
import { computed, ref, watch, getCurrentInstance } from 'vue'
import { ORNAMENT_GROUPS, ORNAMENT_LIMIT, ORNAMENT_PRESETS, ORNAMENTS, newOrnament } from '../data/ornaments'
import { useAppStore } from '../composables/useAppStore'
import {
  DECOR_META,
  COLOR_FAMILY_LABEL,
  COLOR_FAMILY_ORDER,
  FINISH_META,
  FINISH_ORDER,
  SHAPE_META,
  SHAPE_ORDER,
} from '../data/catalog'
import { cloneLook } from '../data/looks'
import { findFixedNailStyle } from '../data/fixedNailStyles'
import type { Finish, Hand, Look, NailLine, NailMaterial, NailOrnament, NailShape, StudioScope, OrnamentKind } from '../types'
import { nailSurface } from '../utils/color'

import { inject, provide, type InjectionKey } from 'vue'
import { useNailHistory } from './useNailHistory'
import { useOrnamentEditor } from './useOrnamentEditor'

type EditorProps = {
  visible: boolean
  hand: Hand
  index: number
  openDecor?: boolean
  initialOrnament?: OrnamentKind
}
const key:InjectionKey<ReturnType<typeof useNailEditor>> = Symbol('nail-editor')
export function useEditorContext() {
  const editor=inject(key)
  if (!editor) throw new Error('Missing NailDetailView')
  return editor
}

export function useNailEditor(props:EditorProps, emit:(event:'update:visible',value:boolean)=>void) {
  const app = useAppStore()
  const s = app.state

  const panelTab = ref<'shape' | 'color' | 'line' | 'decor'>('color')
  const colorPanel = ref<'polish' | 'material' | 'magnet'>('polish')
  const copyOpen = ref(false)
  const zoom = ref(1)

  const fingerLabels = ['拇指', '食指', '中指', '无名指', '小指']
  const handOptions: Array<{ id: Hand; label: string }> = [
    { id: 'left', label: '左手' },
    { id: 'right', label: '右手' },
  ]
  const scopeOptions: Array<{ id: StudioScope; label: string }> = [
    { id: 'single', label: '单甲' },
    { id: 'five', label: '五指' },
    { id: 'ten', label: '十指' },
  ]
  const panelTabs = [
    { id: 'shape' as const, label: '甲型', icon: '◇' },
    { id: 'color' as const, label: '底胶', icon: '◌' },
    { id: 'line' as const, label: '线条', icon: '／' },
    { id: 'decor' as const, label: '装饰', icon: '✦' },
  ]
  const shapes = SHAPE_ORDER.map((id) => ({ id, ...SHAPE_META[id] }))
  const finishes = FINISH_ORDER.map((id) => ({ id, ...FINISH_META[id] }))
  const lines: Array<{ id: NailLine; label: string }> = [
    { id: 'none', label: '无' },
    { id: 'french', label: '法式' },
    { id: 'sweep', label: '斜掠' },
    { id: 'cross', label: '十字' },
    { id: 'wave', label: '水波' },
  ]
  const colorFamily = ref('all')
  const visibleColors = computed(() => {
    const colors = colorFamily.value === 'all'
      ? s.catalogColors
      : s.catalogColors.filter(color => color.family === colorFamily.value)
    return colors.map(color => ({ ...color, surface: nailSurface(color.hex, color.finish).background }))
  })
  const nail = computed(() => s.currentLook.hands[props.hand][props.index])
  const fixedStyle = computed(() => findFixedNailStyle(nail.value.fixedStyle))
  const charmGroup = ref(0)
  const tones = [
    {name:'原色',value:undefined},{name:'金色',value:'gold'},
    {name:'银色',value:'silver'},{name:'玫瑰金',value:'rose'},
  ] as const
  const favorites = ref<OrnamentKind[]>([])
  const recent = ref<OrnamentKind[]>([])
  const shownKinds = computed(() => charmGroup.value === -1 ? favorites.value :
    charmGroup.value === -2 ? recent.value : ORNAMENT_GROUPS[charmGroup.value]?.kinds ?? [])
  const storageKey = computed(() => 'jiayu:jewels:' + (s.myUserId || 'guest'))
  function loadKinds(raw:unknown): OrnamentKind[] {
    return Array.isArray(raw) ? raw.filter(k => typeof k === 'string' && Object.prototype.hasOwnProperty.call(ORNAMENTS,k)) : []
  }
  watch([storageKey, () => props.visible], () => {
    try {
      const saved = uni.getStorageSync(storageKey.value)
      favorites.value = loadKinds(saved?.favorites)
      recent.value = loadKinds(saved?.recent)
    } catch {
      favorites.value = []
      recent.value = []
    }
  }, {immediate:true})
  function saveKinds() {
    try {
      uni.setStorageSync(storageKey.value, {favorites:[...favorites.value],recent:[...recent.value]})
    } catch { app.showToast('本机存储不足，饰品偏好未保存') }
  }
  function toggleFavorite(kind:OrnamentKind) {
    favorites.value = favorites.value.includes(kind) ? favorites.value.filter(k=>k!==kind) : [kind,...favorites.value]
    saveKinds()
  }
  function changeTone(tone:NailOrnament['tone']) {
    if (!picked.value || picked.value.tone === tone) return
    snapshot()
    picked.value.tone = tone
  }
  function duplicateItem() {
    const item = picked.value
    if (!item) return
    const { x,y } = newOrnament(item.kind,nail.value.ornaments ?? [])
    appendOrnaments([{ ...item,x,y,group:undefined }])
  }
  function mirrorItem() {
    if (!picked.value) return
    snapshot()
    picked.value.flip = !picked.value.flip
  }
  function reorder(top:boolean) {
    const list = nail.value.ornaments
    if (!list || !picked.value) return
    snapshot()
    const [item] = list.splice(selectedOrnament.value,1)
    if (top) list.push(item)
    else list.unshift(item)
    selectedOrnament.value = top ? list.length-1 : 0
  }
  function splitGroup() {
    const id = picked.value?.group
    if (!id) return
    snapshot()
    for (const item of nail.value.ornaments ?? []) if (item.group === id) delete item.group
  }
  function clearItems() {
    snapshot()
    delete nail.value.ornaments
    selectedOrnament.value = -1
    charmTrayOpen.value = true
  }

  const {snapshot,undo,redo,canUndo,canRedo} = useNailHistory(s,24,()=>{
    sliderPreview.value = null
    syncSelectedOrnament()
  })
  const {selectedOrnament,charmTrayOpen,picked,sliderPreview,pinchItem,addOrnament,appendOrnaments,moveOrnament,previewSlider,commitSlider,removeOrnament,removeLegacyDecor,syncSelectedOrnament} = useOrnamentEditor(nail,snapshot,recent,saveKinds,app.showToast)
  type SliderInput = {detail:{value:number}}
  const sliders = [
    { key:'angle', name:'角度' }, { key:'strength', name:'强度' },
    { key:'width', name:'宽度' }, { key:'density', name:'磁粉' },
  ] as const
  const magnetic = computed(() => panelTab.value === 'color' && colorPanel.value === 'magnet'
    && nail.value.finish === 'cat' && !fixedStyle.value && !nail.value.material)
  const preview = ref<Magnet>()
  const magnet = computed(() => preview.value ?? readMagnet(nail.value.magnet) ?? preset())
  const tilt = ref(0)
  function openMagnet() {
    colorPanel.value = 'magnet'
  }
  function setMagnet(value: Magnet) {
    preview.value = undefined
    snapshot()
    app.applyFinish('cat','single')
    nail.value.magnet = { ...value }
  }
  function spreadBeam(all:boolean) {
    snapshot()
    for (const hand of (all ? ['left','right'] as const : [props.hand])) {
      for (const target of s.currentLook.hands[hand]) {
        delete target.material
        delete target.fixedStyle
        target.finish = 'cat'
        target.color = { ...nail.value.color }
        target.magnet = { ...magnet.value }
      }
    }
    app.showToast(all ? '已应用到十指' : '已应用到本手')
  }
  function slideBeam(key:keyof Magnet, event:{ detail:{ value:number } }, commit:boolean) {
    const value = { ...magnet.value, [key]: event.detail.value }
    if (commit) setMagnet(value)
    else preview.value = value
  }
  const displayNail = computed(() => {
    if (magnetic.value && preview.value) return { ...nail.value, magnet:preview.value }
    if (!sliderPreview.value) return nail.value
    const ornaments = nail.value.ornaments?.map((item, index) =>
      index === selectedOrnament.value ? { ...item, ...sliderPreview.value } : item)
    return { ...nail.value, ornaments }
  })

  watch([selectedOrnament, panelTab, () => props.visible], () => { sliderPreview.value = null })

  watch(() => props.visible, visible => {
    copyOpen.value = false
    if (!visible) return
    zoom.value = 1
    panelTab.value = props.openDecor ? 'decor' : 'color'
    colorPanel.value = nail.value.material ? 'material' : 'polish'
    colorFamily.value = 'all'
    charmGroup.value = 0
    selectedOrnament.value = (nail.value.ornaments?.length ?? 0) - 1
    charmTrayOpen.value = !nail.value.ornaments?.length && !props.initialOrnament
    if (props.initialOrnament && !fixedStyle.value) addOrnament(props.initialOrnament)
  })

  const handLabel = computed(() => (props.hand === 'left' ? '左手' : '右手'))
  const fingerLabel = computed(() => fingerLabels[props.index] ?? '')
  const finishLabel = computed(() => FINISH_META[nail.value.finish].label)
  const shapeLabel = computed(() => SHAPE_META[s.currentLook.shape].label)
  function close() {
    emit('update:visible', false)
  }

  function switchScope(scope: StudioScope) {
    if (scope === 'single') return
    app.setStudioScope(scope)
    app.showToast(scope === 'five' ? '切换到五指范围' : '切换到十指范围')
    close()
  }

  function chooseColor(colorId: string) {
    snapshot()
    app.applyPolish(colorId, 'single')
  }

  function chooseMaterial(id?: NailMaterial) {
    snapshot()
    app.applyMaterial(id, 'single')
  }

  function removeFixedStyle() {
    snapshot()
    app.applyFixedNailStyle(undefined)
  }

  function chooseFinish(finish: Finish) {
    snapshot()
    app.applyFinish(finish, 'single')
    if (finish === 'cat') openMagnet()
  }

  function chooseShape(shape: NailShape) {
    if (shape === s.currentLook.shape) return
    snapshot()
    app.setShape(shape)
  }

  function chooseLine(line: NailLine) {
    snapshot()
    app.applyLine(line, 'single')
  }


  function zoomIn() {
    zoom.value = Math.min(1.35, Math.round((zoom.value + 0.1) * 10) / 10)
  }

  function zoomOut() {
    zoom.value = Math.max(0.75, Math.round((zoom.value - 0.1) * 10) / 10)
  }

  function copyTo(hand: Hand, index: number) {
    if (hand === props.hand && index === props.index) return
    snapshot()
    const source = s.currentLook.hands[props.hand][props.index]
    s.currentLook.hands[hand][index] = {
      ...source,
      magnet: source.magnet && { ...source.magnet },
      color: { ...source.color },
      ornaments: source.ornaments?.map(item => ({ ...item })),
    }
    copyOpen.value = false
    app.showToast(`已复制到${hand === 'left' ? '左手' : '右手'} · ${fingerLabels[index]}`)
  }

  function copyToAll() {
    snapshot()
    const source = s.currentLook.hands[props.hand][props.index]
    ;(['left', 'right'] as const).forEach((hand) => {
      s.currentLook.hands[hand].forEach((_, index) => {
        if (hand === props.hand && index === props.index) return
        s.currentLook.hands[hand][index] = {
          ...source,
      magnet: source.magnet && { ...source.magnet },
          color: { ...source.color },
          ornaments: source.ornaments?.map(item => ({ ...item })),
        }
      })
    })
    copyOpen.value = false
    app.showToast('已复制到其余九指')
  }

  const editor = { COLOR_FAMILY_LABEL, COLOR_FAMILY_ORDER, DECOR_META, ORNAMENTS, ORNAMENT_GROUPS, ORNAMENT_LIMIT, ORNAMENT_PRESETS, addOrnament, appendOrnaments, canRedo, canUndo, changeTone, charmGroup, charmTrayOpen, chooseColor, chooseFinish, chooseLine, chooseMaterial, chooseShape, clearItems, close, colorFamily, colorPanel, commitSlider, copyOpen, copyTo, copyToAll, displayNail, duplicateItem, favorites, fingerLabel, fingerLabels, finishLabel, finishes, fixedStyle, handLabel, handOptions, lines, magnet, magnetStyles, magnetic, mirrorItem, moveOrnament, nail, openMagnet, panelTab, panelTabs, picked, pinchItem, preview, previewSlider, props, redo, removeFixedStyle, removeLegacyDecor, removeOrnament, reorder, s, scopeOptions, selectedOrnament, setMagnet, shapeLabel, shapes, shownKinds, slideBeam, sliderPreview, sliders, snapshot, splitGroup, spreadBeam, switchScope, tilt, toggleFavorite, tones, undo, visibleColors, zoom, zoomIn, zoomOut }
  provide(key,editor)
  return editor
}
