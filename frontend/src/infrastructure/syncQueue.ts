import type { PublishDraft } from '../types'

export const draftSyncs = new Map<string, Promise<PublishDraft>>()

export const lookWrites = new Map<string, Promise<number | undefined>>()

export const loadingPages = new Set<string>()
