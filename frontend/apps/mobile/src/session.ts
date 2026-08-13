import { defineStore } from 'pinia';
import { authApi, type Identity, type Role } from '@newyoga/api-client';
export const useSessionStore = defineStore('session', {
  state: () => ({ identity: null as Identity | null, loading: false, initialized: false }),
  getters: { hasRole: (state) => (role: Role) => state.identity?.roles.includes(role) ?? false },
  actions: {
    async restore() { this.loading = true; try { this.identity = (await authApi.session()).data; } catch { this.identity = null; } finally { this.loading = false; this.initialized = true; } },
    async login(login: string, password: string) { this.identity = (await authApi.login(login, password)).data; },
    async logout() { await authApi.logout(); this.identity = null; },
  },
});
