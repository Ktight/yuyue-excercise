import type { AuthSession, MobileAppRole } from './auth.types';

const LEGACY_STORAGE_KEY = 'yuyuelian.mobile.auth';

function storageKey(role: MobileAppRole): string {
  return `yuyuelian.mobile.auth.${role}`;
}

function parseSession(value: string | null): AuthSession | null {
  if (!value) return null;

  try {
    const parsed = JSON.parse(value) as Partial<AuthSession>;
    if (
      typeof parsed.accessToken !== 'string' ||
      typeof parsed.refreshToken !== 'string' ||
      typeof parsed.user?.id !== 'number' ||
      (parsed.user.role !== 'student' && parsed.user.role !== 'trainer')
    ) {
      return null;
    }
    return parsed as AuthSession;
  } catch {
    return null;
  }
}

function readFromStorage(role: MobileAppRole): AuthSession | null {
  const key = storageKey(role);
  return (
    parseSession(localStorage.getItem(key)) ?? parseSession(sessionStorage.getItem(key)) ?? null
  );
}

function migrateLegacySession(role: MobileAppRole): AuthSession | null {
  const legacy =
    parseSession(localStorage.getItem(LEGACY_STORAGE_KEY)) ??
    parseSession(sessionStorage.getItem(LEGACY_STORAGE_KEY));
  if (!legacy || legacy.user.role !== role) return null;

  const remembered = localStorage.getItem(LEGACY_STORAGE_KEY) !== null;
  mobileAuthStorage.save(legacy, remembered);
  localStorage.removeItem(LEGACY_STORAGE_KEY);
  sessionStorage.removeItem(LEGACY_STORAGE_KEY);
  return legacy;
}

export const mobileAuthStorage = {
  load(role: MobileAppRole): AuthSession | null {
    return readFromStorage(role) ?? migrateLegacySession(role);
  },

  save(session: AuthSession, remember: boolean): void {
    this.clear(session.user.role);
    const storage = remember ? localStorage : sessionStorage;
    storage.setItem(storageKey(session.user.role), JSON.stringify(session));
  },

  clear(role?: MobileAppRole): void {
    if (!role) {
      (['student', 'trainer'] as const).forEach((entry) => this.clear(entry));
      localStorage.removeItem(LEGACY_STORAGE_KEY);
      sessionStorage.removeItem(LEGACY_STORAGE_KEY);
      return;
    }

    const key = storageKey(role);
    localStorage.removeItem(key);
    sessionStorage.removeItem(key);
  },

  isRemembered(role: MobileAppRole): boolean {
    return localStorage.getItem(storageKey(role)) !== null;
  },
};
