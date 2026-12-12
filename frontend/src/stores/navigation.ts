import type { TabKey } from '../types'
import { state } from './core'

import { loadConversations } from './chatStore'

export function setTab(tab: TabKey) {
  state.activeTab = tab
  state.postDetailId = null
  state.publishOpen = false
  state.publishTargetId = null
  state.editingDraftId = null
  state.designResultOpen = false
  state.workbenchOpen = false
  closeAiTryOn()
  state.messagesOpen = false
  state.membershipOpen = false
  state.authorProfile = null
  if (tab === 'profile') {
    state.profileSection = 'works'
    void loadConversations()
  }
}

export function closeAiTryOn() {
  state.aiTryOnOpen = false
  state.aiTryOnJobId = null
  state.aiTryOnLook = null
  state.aiTryOnPost = null
}
