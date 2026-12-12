import { inject } from 'vue'
export const pageKey = Symbol('admin')
export function useAdminPage() {
  const context = inject(pageKey)
  if (!context) throw new Error('Admin page must be mounted inside the console')
  return context
}
