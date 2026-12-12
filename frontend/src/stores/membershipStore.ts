import { state } from './core'

export function openMembership() {
  state.membershipOpen = true
}

export function closeMembership() {
  state.membershipOpen = false
}
