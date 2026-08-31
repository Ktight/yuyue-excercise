import { apiClient } from '@/api/client'
import { getAllPages } from '@/api/pagination'

export type UserRole = 'super_admin' | 'company_admin' | 'store_manager' | 'trainer' | 'student'

export interface AuthenticatedUser {
  id: string
  mobile: string
  name: string
  avatar: string
  role: UserRole
  company_id: string | null
  primary_store_id: string | null
  status: 'active' | 'disabled'
}

export interface LoginResponse {
  access: string
  refresh: string
  user: AuthenticatedUser
}

export interface UserCreate {
  mobile: string
  password: string
  name: string
  role: UserRole
  company_id?: number | null
  primary_store_id?: number | null
  status: 'active' | 'disabled'
  membership_kind?: 'count' | 'month' | 'quarter' | 'year' | 'stored_value'
  membership_starts_on?: string
  membership_expires_on?: string
  membership_balance?: number
}

export interface UsersListParams {
  q?: string
  role?: UserRole
}

export const authApi = {
  async login(mobile: string, password: string): Promise<LoginResponse> {
    const { data } = await apiClient.post<LoginResponse>('auth/login/', { mobile, password }, { skipAuthRefresh: true })
    return data
  },
  async getProfile(): Promise<AuthenticatedUser> {
    const { data } = await apiClient.get<AuthenticatedUser>('auth/profile/')
    return data
  },
  async updateProfile(payload: { name?: string; avatar?: string }): Promise<AuthenticatedUser> {
    const { data } = await apiClient.patch<AuthenticatedUser>('auth/profile/', payload)
    return data
  },
  async refresh(refresh: string): Promise<{ access: string; refresh?: string }> {
    const { data } = await apiClient.post<{ access: string; refresh?: string }>('token/refresh/', { refresh }, { skipAuthRefresh: true })
    return data
  },
  async changePassword(currentPassword: string, newPassword: string): Promise<void> {
    await apiClient.patch('auth/password/', {
      current_password: currentPassword,
      new_password: newPassword,
    })
  },
}

export const usersApi = {
  async getList(params: UsersListParams = {}) {
    return getAllPages<AuthenticatedUser>('users/', params)
  },
  async create(payload: UserCreate) {
    return (await apiClient.post<AuthenticatedUser>('users/', payload)).data
  },
}
