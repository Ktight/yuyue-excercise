import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { refreshAccessToken } from '@/api/client'
import { authApi } from '@/api/modules/auth'
import { useAuthStore } from '@/stores/auth'

vi.mock('@/api/client', async (importOriginal) => {
  const actual = await importOriginal<typeof import('@/api/client')>()
  return { ...actual, refreshAccessToken: vi.fn() }
})

vi.mock('@/api/modules/auth', () => ({
  authApi: {
    login: vi.fn(),
    getProfile: vi.fn(),
  },
}))

describe('authenticated session', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    vi.clearAllMocks()
  })

  it('persists both tokens and the authenticated user after login', async () => {
    vi.mocked(authApi.login).mockResolvedValue({
      access: 'access-token',
      refresh: 'refresh-token',
      user: {
        id: 'u1', mobile: '13900000000', name: '超级管理员', avatar: '',
        role: 'super_admin', company_id: null, primary_store_id: null, status: 'active',
      },
    })

    const auth = useAuthStore()
    await auth.login('13900000000', 'correct-password')

    expect(auth.user?.role).toBe('super_admin')
    expect(localStorage.getItem('access_token')).toBe('access-token')
    expect(localStorage.getItem('refresh_token')).toBe('refresh-token')
  })

  it('restores the user profile when a persisted access token exists', async () => {
    localStorage.setItem('access_token', 'persisted-token')
    const profile = {
      id: 'u2', mobile: '13800000000', name: '训练师', avatar: '', role: 'trainer' as const,
      company_id: 'c1', primary_store_id: 's1', status: 'active' as const,
    }
    vi.mocked(authApi.getProfile).mockResolvedValue(profile)

    const auth = useAuthStore()
    await auth.fetchProfile()

    expect(auth.user).toEqual(profile)
    expect(auth.currentRole).toBe('trainer')
  })

  it('synchronizes rotated tokens after an expired access token is recovered during profile loading', async () => {
    localStorage.setItem('access_token', 'expired-access')
    localStorage.setItem('refresh_token', 'old-refresh')
    const profile = {
      id: 'u2', mobile: '13800000000', name: '训练师', avatar: '', role: 'trainer' as const,
      company_id: 'c1', primary_store_id: 's1', status: 'active' as const,
    }
    vi.mocked(authApi.getProfile).mockImplementation(async () => {
      localStorage.setItem('access_token', 'fresh-access')
      localStorage.setItem('refresh_token', 'rotated-refresh')
      return profile
    })

    const auth = useAuthStore()
    await expect(auth.restoreSession()).resolves.toEqual(profile)

    expect(refreshAccessToken).not.toHaveBeenCalled()
    expect(auth.token).toBe('fresh-access')
    expect(auth.refreshToken).toBe('rotated-refresh')
  })

  it('refreshes before loading the profile when only a refresh token remains', async () => {
    localStorage.setItem('refresh_token', 'refresh-only')
    const profile = {
      id: 'u3', mobile: '13700000000', name: '学员', avatar: '', role: 'student' as const,
      company_id: 'c1', primary_store_id: 's1', status: 'active' as const,
    }
    vi.mocked(refreshAccessToken).mockImplementation(async () => {
      localStorage.setItem('access_token', 'fresh-access')
      localStorage.setItem('refresh_token', 'rotated-refresh')
      return 'fresh-access'
    })
    vi.mocked(authApi.getProfile).mockResolvedValue(profile)

    const auth = useAuthStore()
    await expect(auth.restoreSession()).resolves.toEqual(profile)

    expect(refreshAccessToken).toHaveBeenCalledOnce()
    expect(auth.token).toBe('fresh-access')
    expect(auth.refreshToken).toBe('rotated-refresh')
    expect(auth.user).toEqual(profile)
    expect(vi.mocked(refreshAccessToken).mock.invocationCallOrder[0]).toBeLessThan(
      vi.mocked(authApi.getProfile).mock.invocationCallOrder[0],
    )
  })

  it('clears the complete session when refresh-only recovery fails', async () => {
    localStorage.setItem('refresh_token', 'expired-refresh')
    vi.mocked(refreshAccessToken).mockRejectedValue(new Error('refresh rejected'))
    const auth = useAuthStore()

    await expect(auth.restoreSession()).rejects.toThrow('refresh rejected')

    expect(auth.token).toBeNull()
    expect(auth.refreshToken).toBeNull()
    expect(auth.user).toBeNull()
    expect(localStorage.getItem('access_token')).toBeNull()
    expect(localStorage.getItem('refresh_token')).toBeNull()
    expect(authApi.getProfile).not.toHaveBeenCalled()
  })

  it('clears the complete local session on logout', () => {
    localStorage.setItem('access_token', 'access-token')
    localStorage.setItem('refresh_token', 'refresh-token')
    const auth = useAuthStore()

    auth.logout()

    expect(auth.isLoggedIn).toBe(false)
    expect(localStorage.getItem('access_token')).toBeNull()
    expect(localStorage.getItem('refresh_token')).toBeNull()
  })
})
