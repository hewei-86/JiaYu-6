import { ref, computed } from 'vue'
import { cloneLook } from '../data/looks'
import type { Look } from '../types'

export function useNailHistory(s: {currentLook:Look}, limit:number, restored?:()=>void) {
  const undoStack = ref<Look[]>([])
  const redoStack = ref<Look[]>([])
  const canUndo = computed(() => undoStack.value.length > 0)
  const canRedo = computed(() => redoStack.value.length > 0)

  function snapshot() {
    undoStack.value.push(cloneLook(s.currentLook))
    if (undoStack.value.length > limit) undoStack.value.shift()
    redoStack.value = []
  }

  function undo() {
    const previous = undoStack.value.pop()
    if (!previous) return
    redoStack.value.push(cloneLook(s.currentLook))
    s.currentLook = previous
    restored?.()
  }

  function redo() {
    const next = redoStack.value.pop()
    if (!next) return
    undoStack.value.push(cloneLook(s.currentLook))
    s.currentLook = next
    restored?.()
  }

  return {snapshot, undo, redo, canUndo, canRedo}
}
