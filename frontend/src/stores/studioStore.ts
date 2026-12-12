import { newSavedLookId } from './core'
import type { CommunityPost, Finish, Hand, Look, NailDesign, NailLine, NailMaterial, NailShape, StudioScope, TabKey, TryOnHistoryItem } from '../types'
import { cloneLook } from '../data/looks'
import { preset } from '../utils/magnet'
import { COLORS } from '../data/catalog'
import type { FixedNailStyleId } from '../data/fixedNailStyles'
import { applyNailMaterial } from '../data/nailMaterials'
import { state, showToast } from './core'

import { setTab } from './navigation'

export function selectNail(hand: Hand, index: number) {
  state.selectedHand = hand
  state.selectedNail = index
}

export function targetsFor(scope: 'single' | 'five' | 'ten'): Array<{ hand: Hand; index: number }> {
  const hands: Hand[] = scope === 'ten' ? ['left', 'right'] : [state.selectedHand]
  if (scope === 'single') return [{ hand: state.selectedHand, index: state.selectedNail }]
  return hands.flatMap((hand) => [0, 1, 2, 3, 4].map((index) => ({ hand, index })))
}

export function updateNail(
  mutate: (nail: NailDesign) => void,
  scope: 'single' | 'five' | 'ten' = 'single',
) {
  targetsFor(scope).forEach(({ hand, index }) => {
    const nail = state.currentLook.hands[hand][index]
    if (nail) mutate(nail)
  })
  state.lastStudioAction = `updated-${Date.now()}`
}

export function applyPolish(polishId: string, scope: 'single' | 'five' | 'ten' = 'single') {
  const polish =
    state.catalogColors.find((color) => color.id === polishId) ??
    COLORS.find((color) => color.id === polishId)
  if (!polish) return
  updateNail((nail) => {
    delete nail.fixedStyle
    nail.color = { ...polish }
    if (polish.family === 'magnet') {
      delete nail.material
      nail.magnet = preset(Math.floor(Number(polish.id.slice(4)) / 3))
    }
    if (!nail.material) nail.finish = polish.finish
  }, scope)
}

export function applyFinish(finish: Finish, scope: 'single' | 'five' | 'ten' = 'single') {
  updateNail((nail) => {
    if (finish === 'cat') {
      delete nail.fixedStyle
      delete nail.material
    }
    nail.finish = finish
  }, scope)
}

export function applyMaterial(id: NailMaterial | undefined, scope: StudioScope = 'single') {
  updateNail(nail => {
    if (id) delete nail.fixedStyle
    else if (nail.fixedStyle) return
    applyNailMaterial(nail, id)
  }, scope)
}

export function applyFixedNailStyle(id: FixedNailStyleId | undefined, scope: StudioScope = 'single') {
  updateNail(nail => {
    if (id) nail.fixedStyle = id
    else delete nail.fixedStyle
  }, scope)
}

export function applyLine(line: NailLine, scope: 'single' | 'five' | 'ten' = 'single') {
  updateNail((nail) => {
    nail.line = line
  }, scope)
}

export function setShape(shape: NailShape) {
  state.currentLook.shape = shape
}


export function setStudioScope(scope: StudioScope) {
  state.studioScope = scope
}

export function applyLook(look: Look, tab: TabKey = 'studio') {
  state.studioReference = null
  state.currentLook = cloneLook(look)
  state.selectedHand = 'right'
  state.selectedNail = 2
  state.postDetailId = null
  state.activeTab = tab
  showToast(`已换上「${look.name}」`)
}

export function createFromPost(post: CommunityPost) {
  const url = post.coverUrl || post.images?.[0]
  if (post.referenceOnly || post.external || post.look.source === 'ai-tryon') {
    if (!url) {
      showToast('这条帖子暂无配方或参考图')
      return
    }
    setTab('studio')
    showToast('已带入参考原图')
  } else {
    const look = cloneLook(post.look)
    look.id = newSavedLookId()
    look.source = 'user'
    delete look.coverUrl
    delete look.status
    delete look.publishedPostId
    applyLook(look)
  }
  state.studioReference = url ? { url, title: post.title } : null
}


export function openWorkbench() {
  state.workbenchOpen = true
  state.postDetailId = null
  state.publishOpen = false
  state.designResultOpen = false
}

export function closeWorkbench() {
  state.workbenchOpen = false
}


export function openDesignResult() {
  state.designResultOpen = true
}

export function closeDesignResult() {
  state.designResultOpen = false
}


export function addWorkbenchHistory(look: Look, image?: string) {
  const item: TryOnHistoryItem = {
    id: `job-${Date.now()}`,
    lookName: look.name,
    createdAt: '刚刚',
    status: 'success',
    look: cloneLook(look),
    image,
  }
  state.workbenchHistory = [item, ...state.workbenchHistory]
}
