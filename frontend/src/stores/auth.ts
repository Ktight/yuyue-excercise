import { defineStore } from 'pinia'

import { ACCESS_TOKEN_KEY, refreshAccessToken } from '@/api/client'
import { authApi, type AuthenticatedUser } from '@/api/modules/auth'
import { useAlertsStore } from '@/stores/alerts'

export const REFRESH_TOKEN_KEY = 'refresh_token'

export const useAuthStore = defineStore('auth', {
  state: () => ({
    token: localStorage.getItem(ACCESS_TOKEN_KEY),
    refreshToken: localStorage.getItem(REFRESH_TOKEN_KEY),
    user: null as AuthenticatedUser | null,
  }),
  getters: {
    isLoggedIn: (state) => Boolean(state.token),
    currentRole: (state) => state.user?.role ?? null,
  },
  actions: {
    async login(mobile: string, password: string) {
      const session = await authApi.login(mobile, password)
      useAlertsStore().reset()
      localStorage.setItem(ACCESS_TOKEN_KEY, session.access)
      localStorage.setItem(REFRESH_TOKEN_KEY, session.refresh)
      this.token = session.access
      this.refreshToken = session.refresh
      this.user = session.user
    },
    async fetchProfile() {
      if (!this.token) return null
      this.user = await authApi.getProfile()
      return this.user
    },
    async restoreSession() {
      this.token = localStorage.getItem(ACCESS_TOKEN_KEY)
      this.refreshToken = localStorage.getItem(REFRESH_TOKEN_KEY)
      if (!this.token && !this.refreshToken) return null
      try {
        if (!this.token) {
          await refreshAccessToken()
          this.token = localStorage.getItem(ACCESS_TOKEN_KEY)
          this.refreshToken = localStorage.getItem(REFRESH_TOKEN_KEY)
        }
        const user = await this.fetchProfile()
        this.token = localStorage.getItem(ACCESS_TOKEN_KEY)
        this.refreshToken = localStorage.getItem(REFRESH_TOKEN_KEY)
        return user
      } catch (error) {
        this.logout()
        throw error
      }
    },
    logout() {
      useAlertsStore().reset()
      localStorage.removeItem(ACCESS_TOKEN_KEY)
      localStorage.removeItem(REFRESH_TOKEN_KEY)
      this.token = null
      this.refreshToken = null
      this.user = null
    },
  },
})
