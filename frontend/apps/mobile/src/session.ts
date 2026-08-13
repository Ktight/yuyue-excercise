import { defineStore } from 'pinia';
import { authApi, type Identity, type Role } from '@newyoga/api-client';

const sessionChannel = typeof BroadcastChannel === 'undefined' ? null : new BroadcastChannel('newyoga-session');

export function subscribeSessionChanges(listener: () => void): () => void {
  if (!sessionChannel) return () => undefined;
  sessionChannel.addEventListener('message', listener);
  return () => sessionChannel.removeEventListener('message', listener);
}

function announceSessionChange() { sessionChannel?.postMessage('changed'); }

export const useSessionStore = defineStore('session', {
  state: () => ({ identity: null as Identity | null, loading: false, initialized: false }),
  getters: { hasRole: (state) => (role: Role) => state.identity?.roles.includes(role) ?? false },
  actions: {
    async restore() { this.loading = true; try { this.identity = (await authApi.session()).data; } catch { this.identity = null; } finally { this.loading = false; this.initialized = true; } },
    async login(login: string, password: string) {
      this.identity = (await authApi.login(login, password)).data;
      announceSessionChange();
    },
    async logout() {
      await authApi.logout();
      this.identity = null;
      announceSessionChange();
    },
  },
});
