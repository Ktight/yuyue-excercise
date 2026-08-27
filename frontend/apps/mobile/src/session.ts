import { defineStore } from 'pinia';
import { authApi, type Identity, type Role } from '@newyoga/api-client';

const sessionChannel = typeof BroadcastChannel === 'undefined' ? null : new BroadcastChannel('newyoga-session');
let restoreInFlight: Promise<void> | null = null;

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
    restore() {
      if (restoreInFlight) return restoreInFlight;

      this.loading = true;
      const request = (async () => {
        try { this.identity = (await authApi.session()).data; }
        catch { this.identity = null; }
        finally { this.loading = false; this.initialized = true; }
      })();
      restoreInFlight = request;
      const clear = () => {
        if (restoreInFlight === request) restoreInFlight = null;
      };
      void request.then(clear, clear);
      return request;
    },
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
