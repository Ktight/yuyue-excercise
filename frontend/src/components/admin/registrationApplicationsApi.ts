import { apiClient } from '@/api/client'
import { getAllPages } from '@/api/pagination'
import type { MembershipKind } from '@/api/modules/members'

export type RegistrationApplicationStatus = 'pending'|'approved'|'rejected'
export interface RegistrationReference { id?: string; name?: string }
export interface RegistrationApplication {
  id: string
  company: RegistrationReference
  home_store: RegistrationReference
  name: string
  mobile: string
  status: RegistrationApplicationStatus
  reviewed_by: RegistrationReference|null
  reviewed_at: string|null
  rejection_reason: string
  created_student_id: string|null
  created_at: string
  updated_at: string
}
export interface RegistrationApplicationFilters { q?: string; status?: RegistrationApplicationStatus; home_store_id?: number }
export interface RegistrationApproval {
  membership_kind: MembershipKind
  membership_starts_on: string
  membership_expires_on: string
  membership_balance?: number
  primary_trainer_id?: number|null
}

export const registrationApplicationsApi = {
  async getList(params?: RegistrationApplicationFilters) {
    return getAllPages<RegistrationApplication>('registration-applications/',params)
  },
  async getDetail(id:string) {
    return (await apiClient.get<RegistrationApplication>(`registration-applications/${id}/`)).data
  },
  async approve(id:string,payload:RegistrationApproval) {
    return (await apiClient.post<RegistrationApplication>(`registration-applications/${id}/approve/`,payload)).data
  },
  async reject(id:string,reason:string) {
    return (await apiClient.post<RegistrationApplication>(`registration-applications/${id}/reject/`,{reason})).data
  },
}
