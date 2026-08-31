import { AxiosError, type AxiosResponse } from 'axios'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { apiClient, configureServerErrorHandler, configureTokenRefreshRequest, configureUnauthorizedHandler, refreshAccessToken } from '@/api/client'

describe('API client authentication boundary', () => {
  afterEach(() => {
    configureUnauthorizedHandler(null)
    configureServerErrorHandler(null)
    configureTokenRefreshRequest(null)
  })

  it('adds the persisted access token to outgoing requests', async () => {
    localStorage.setItem('access_token', 'access-token')

    const response = await apiClient.get('probe/', {
      adapter: async (config) => ({ data: null, status: 200, statusText: 'OK', headers: {}, config }),
    })

    expect(response.config.headers.Authorization).toBe('Bearer access-token')
  })

  it('clears tokens and invokes the application handler after a 401 response', async () => {
    localStorage.setItem('access_token', 'expired')
    const unauthorized = vi.fn()
    configureUnauthorizedHandler(unauthorized)

    const response = { data: {}, status: 401, statusText: 'Unauthorized', headers: {}, config: { headers: {} } } as AxiosResponse
    await expect(apiClient.get('probe/', {
      adapter: async () => { throw new AxiosError('Unauthorized', 'ERR_BAD_REQUEST', undefined, undefined, response) },
    })).rejects.toBeInstanceOf(AxiosError)

    expect(localStorage.getItem('access_token')).toBeNull()
    expect(localStorage.getItem('refresh_token')).toBeNull()
    expect(unauthorized).toHaveBeenCalledOnce()
  })

  it('shares one refresh request across concurrent 401 responses and replays both requests', async () => {
    localStorage.setItem('access_token', 'expired')
    localStorage.setItem('refresh_token', 'rotating-refresh')
    const refresh = vi.fn(async () => ({ access: 'fresh', refresh: 'rotated' }))
    configureTokenRefreshRequest(refresh)
    let attempts = 0
    const adapter = async (config: AxiosResponse['config']) => {
      attempts += 1
      if (config.headers.Authorization !== 'Bearer fresh') {
        const response = { data: {}, status: 401, statusText: 'Unauthorized', headers: {}, config } as AxiosResponse
        throw new AxiosError('Unauthorized', 'ERR_BAD_REQUEST', config, undefined, response)
      }
      return { data: { ok: true }, status: 200, statusText: 'OK', headers: {}, config }
    }
    const [first, second] = await Promise.all([
      apiClient.get('one/', { adapter }), apiClient.get('two/', { adapter }),
    ])
    expect(first.data).toEqual({ ok: true })
    expect(second.data).toEqual({ ok: true })
    expect(refresh).toHaveBeenCalledOnce()
    expect(attempts).toBe(4)
    expect(localStorage.getItem('refresh_token')).toBe('rotated')
  })

  it('shares the same rotating refresh request with startup recovery', async () => {
    localStorage.setItem('refresh_token', 'rotating-refresh')
    let releaseRefresh!: (tokens: { access: string; refresh: string }) => void
    const refresh = vi.fn(() => new Promise<{ access: string; refresh: string }>((resolve) => { releaseRefresh = resolve }))
    configureTokenRefreshRequest(refresh)

    const startupRefresh = refreshAccessToken()
    const concurrentRefresh = refreshAccessToken()
    releaseRefresh({ access: 'fresh', refresh: 'rotated' })

    await expect(startupRefresh).resolves.toBe('fresh')
    await expect(concurrentRefresh).resolves.toBe('fresh')
    expect(refresh).toHaveBeenCalledOnce()
    expect(localStorage.getItem('refresh_token')).toBe('rotated')
  })

  it('does not refresh requests that opt out of authentication recovery', async () => {
    localStorage.setItem('access_token', 'existing-access')
    localStorage.setItem('refresh_token', 'existing-refresh')
    const refresh = vi.fn(async () => ({ access: 'unexpected' }))
    configureTokenRefreshRequest(refresh)

    await expect(apiClient.get('login-like/', {
      skipAuthRefresh: true,
      adapter: async (config) => {
        const response = { data: {}, status: 401, statusText: 'Unauthorized', headers: {}, config } as AxiosResponse
        throw new AxiosError('Unauthorized', 'ERR_BAD_REQUEST', config, undefined, response)
      },
    })).rejects.toBeInstanceOf(AxiosError)

    expect(refresh).not.toHaveBeenCalled()
    expect(localStorage.getItem('access_token')).toBe('existing-access')
    expect(localStorage.getItem('refresh_token')).toBe('existing-refresh')
  })

  it('clears the session when rotating the refresh token fails', async () => {
    localStorage.setItem('access_token', 'expired')
    localStorage.setItem('refresh_token', 'invalid-refresh')
    const unauthorized = vi.fn()
    configureUnauthorizedHandler(unauthorized)
    configureTokenRefreshRequest(vi.fn(async () => { throw new Error('refresh rejected') }))

    await expect(apiClient.get('protected/', {
      adapter: async (config) => {
        const response = { data: {}, status: 401, statusText: 'Unauthorized', headers: {}, config } as AxiosResponse
        throw new AxiosError('Unauthorized', 'ERR_BAD_REQUEST', config, undefined, response)
      },
    })).rejects.toBeInstanceOf(AxiosError)

    expect(localStorage.getItem('access_token')).toBeNull()
    expect(localStorage.getItem('refresh_token')).toBeNull()
    expect(unauthorized).toHaveBeenCalledOnce()
  })

  it('does not refresh twice when the replayed request is also unauthorized', async () => {
    localStorage.setItem('access_token', 'expired')
    localStorage.setItem('refresh_token', 'rotating-refresh')
    const refresh = vi.fn(async () => ({ access: 'fresh', refresh: 'rotated' }))
    const unauthorized = vi.fn()
    configureTokenRefreshRequest(refresh)
    configureUnauthorizedHandler(unauthorized)
    let attempts = 0

    await expect(apiClient.get('still-forbidden/', {
      adapter: async (config) => {
        attempts += 1
        const response = { data: {}, status: 401, statusText: 'Unauthorized', headers: {}, config } as AxiosResponse
        throw new AxiosError('Unauthorized', 'ERR_BAD_REQUEST', config, undefined, response)
      },
    })).rejects.toBeInstanceOf(AxiosError)

    expect(refresh).toHaveBeenCalledOnce()
    expect(attempts).toBe(2)
    expect(unauthorized).toHaveBeenCalledOnce()
    expect(localStorage.getItem('access_token')).toBeNull()
    expect(localStorage.getItem('refresh_token')).toBeNull()
  })

  it('reports a unified message after a server error', async () => {
    const serverError = vi.fn()
    configureServerErrorHandler(serverError)
    const response = { data: {}, status: 500, statusText: 'Server Error', headers: {}, config: { headers: {} } } as AxiosResponse

    await expect(apiClient.get('probe/', {
      adapter: async () => { throw new AxiosError('Server Error', 'ERR_BAD_RESPONSE', undefined, undefined, response) },
    })).rejects.toBeInstanceOf(AxiosError)

    expect(serverError).toHaveBeenCalledWith('服务暂时不可用，请稍后重试')
  })
})
