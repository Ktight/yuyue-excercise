import { computed, type ComputedRef } from 'vue'
import { useRoute } from 'vue-router'

export const ROUTE_MOTION = {
  durationMs: 210,
  reducedDurationMs: 1,
  mobileOffsetPx: 18,
  desktopOffsetPx: 8,
  forwardClass: 'route-forward',
  backClass: 'route-back',
  fadeClass: 'route-fade',
} as const

export type RouteTransitionName = typeof ROUTE_MOTION.forwardClass | typeof ROUTE_MOTION.backClass | typeof ROUTE_MOTION.fadeClass

export function routeTransitionName(toDepth: number, fromDepth: number): RouteTransitionName {
  if (toDepth > fromDepth) return ROUTE_MOTION.forwardClass
  if (toDepth < fromDepth) return ROUTE_MOTION.backClass
  return ROUTE_MOTION.fadeClass
}

export function useRouteMotion(): { transitionName: ComputedRef<RouteTransitionName> } {
  const route = useRoute()
  return {
    transitionName: computed(() => (route.meta.transitionName as RouteTransitionName | undefined) ?? ROUTE_MOTION.fadeClass),
  }
}
