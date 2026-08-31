import type { Pinia } from 'pinia'
import type { Router } from 'vue-router'

import { configureUnauthorizedHandler } from '@/api/client'
import { redirectCurrentRouteToLogin } from '@/router'
import { useAuthStore } from '@/stores/auth'

export function installAuthenticationFailureHandler(pinia: Pinia, router: Router) {
  configureUnauthorizedHandler(() => {
    useAuthStore(pinia).logout()
    void redirectCurrentRouteToLogin(router)
  })
}
