import axios, { type AxiosError, type InternalAxiosRequestConfig } from 'axios'

declare module 'axios' {
  export interface AxiosRequestConfig { skipAuthRefresh?: boolean }
  export interface InternalAxiosRequestConfig { skipAuthRefresh?: boolean; _retry?: boolean }
}

export const ACCESS_TOKEN_KEY = 'access_token'
const REFRESH_TOKEN_KEY = 'refresh_token'
let unauthorizedHandler: (() => void) | null = null
let serverErrorHandler: ((message: string) => void) | null = null
let refreshPromise: Promise<string> | null = null
type TokenRefreshResponse = { access: string; refresh?: string }
const defaultTokenRefreshRequest = (refresh: string) => axios.post<TokenRefreshResponse>('/api/token/refresh/', { refresh }).then(({ data }) => data)
let tokenRefreshRequest = defaultTokenRefreshRequest

export function configureUnauthorizedHandler(handler: (() => void) | null) {
  unauthorizedHandler = handler
}

export function configureServerErrorHandler(handler: ((message: string) => void) | null) {
  serverErrorHandler = handler
}

export function configureTokenRefreshRequest(handler: ((refresh: string) => Promise<TokenRefreshResponse>) | null) {
  tokenRefreshRequest = handler ?? defaultTokenRefreshRequest
  refreshPromise = null
}

export const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE || '/api/',
})


apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem(ACCESS_TOKEN_KEY)
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

function clearTokens() {
  localStorage.removeItem(ACCESS_TOKEN_KEY)
  localStorage.removeItem(REFRESH_TOKEN_KEY)
}

export async function refreshAccessToken() {
  if (!refreshPromise) {
    const refresh = localStorage.getItem(REFRESH_TOKEN_KEY)
    if (!refresh) throw new Error('Missing refresh token')
    refreshPromise = tokenRefreshRequest(refresh)
      .then((data) => {
        localStorage.setItem(ACCESS_TOKEN_KEY, data.access)
        if (data.refresh) localStorage.setItem(REFRESH_TOKEN_KEY, data.refresh)
        return data.access
      })
      .finally(() => { refreshPromise = null })
  }
  return refreshPromise
}

apiClient.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const config = error.config as InternalAxiosRequestConfig | undefined
    if (error.response?.status === 401 && !config) {
      clearTokens()
      unauthorizedHandler?.()
      return Promise.reject(error)
    }
    if (error.response?.status === 401 && config && !config.skipAuthRefresh && !config._retry) {
      config._retry = true
      try {
        const access = await refreshAccessToken()
        config.headers.Authorization = `Bearer ${access}`
        return await apiClient.request(config)
      } catch {
        clearTokens()
        unauthorizedHandler?.()
      }
    }
    if ((error.response?.status ?? 0) >= 500) {
      serverErrorHandler?.('服务暂时不可用，请稍后重试')
    }
    return Promise.reject(error)
  },
)
