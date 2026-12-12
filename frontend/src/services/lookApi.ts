import type { Look } from '../types'
import { apiRequest } from '../infrastructure/request'
import type { RemoteLook } from './contracts'

export interface RemoteLookWrite {
  version?: number
  name: string
  subtitle: string
  shape: Look['shape']
  nails: Look['hands'] & { theme?: string; studio_layout?: Look['studioLayout'] }
  client_key?: string
}

export function remoteLookNails(look: Look): RemoteLookWrite['nails'] {
  return { ...look.hands, theme: look.theme, studio_layout: look.studioLayout }
}

export async function fetchSavedLooks(offset=0): Promise<RemoteLook[]> {
  const result = await apiRequest<{ looks: RemoteLook[] }>(`/looks?summary=true&offset=${offset}`)
  return result.looks
}

export async function createRemoteLook(payload: RemoteLookWrite): Promise<{ id: number; version: number; reused?: boolean }> {
  return apiRequest('/looks', { method: 'POST', data: payload })
}

export async function updateRemoteLook(
  lookId: number,
  payload: RemoteLookWrite,
): Promise<RemoteLook> {
  return apiRequest<RemoteLook>(`/looks/${lookId}`, { method: 'PUT', data: payload })
}

export function fetchCloudLook(id:number) { return apiRequest<RemoteLook>(`/looks/${id}`) }

export async function deleteRemoteLook(lookId: number): Promise<{ ok: boolean }> {
  return apiRequest<{ ok: boolean }>(`/looks/${lookId}`, { method: 'DELETE' })
}
