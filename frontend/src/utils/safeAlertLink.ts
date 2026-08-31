import type { Router } from 'vue-router'

const unsafeCharacters = /[\\\u0000-\u001f\u007f]/

export function safeAlertLink(router: Router, candidate: unknown): string | null {
  if (typeof candidate !== 'string' || !candidate.startsWith('/') || candidate.startsWith('//')) return null
  if (unsafeCharacters.test(candidate)) return null
  const resolved = router.resolve(candidate)
  if (!resolved.matched.length || resolved.matched.some(record => record.path === '/:pathMatch(.*)*')) return null
  return resolved.fullPath
}
