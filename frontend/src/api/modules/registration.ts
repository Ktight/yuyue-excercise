import { apiClient } from '@/api/client'
import axios from 'axios'

export type RegistrationStatus = 'pending' | 'approved' | 'rejected'

export interface RegistrationStore { id: string; name: string }
export interface RegistrationEntry {
  registration_slug: string
  company_name: string
  stores: RegistrationStore[]
}
export interface RegistrationSubmit {
  registration_slug: string
  home_store_id: number
  name: string
  mobile: string
  password: string
}
export interface RegistrationSubmission {
  id: string
  status: RegistrationStatus
  tracking_token: string
  created_at: string
}
export interface RegistrationResult {
  id: string
  status: RegistrationStatus
  company_name: string
  home_store_name: string
  reviewed_at: string | null
  rejection_reason: string
  can_login: boolean
}

export const registrationApi = {
  async getEntry(registrationSlug: string) {
    return (await apiClient.get<RegistrationEntry>(`registration-entries/${encodeURIComponent(registrationSlug)}/`, { skipAuthRefresh:true })).data
  },
  async submit(payload: RegistrationSubmit) {
    return (await apiClient.post<RegistrationSubmission>('registration-applications/', payload, { skipAuthRefresh:true })).data
  },
  async getResult(applicationId: string, trackingToken: string) {
    return (await apiClient.get<RegistrationResult>(`registration-applications/${applicationId}/result/`, {
      headers:{ 'X-Registration-Token':trackingToken }, skipAuthRefresh:true,
    })).data
  },
}

export const registrationTrackingKey = (applicationId: string) => `registration_tracking:${applicationId}`

export type RegistrationField = 'home_store_id' | 'mobile' | 'name' | 'password'

export interface RegistrationFailure {
  status: number | 'network' | null
  code: string | null
  fields: Partial<Record<RegistrationField, string>>
}

const registrationFields: RegistrationField[]=['home_store_id','mobile','name','password']

export function parseRegistrationFailure(caught: unknown): RegistrationFailure {
  if (!axios.isAxiosError(caught)) return { status:null, code:null, fields:{} }
  if (!caught.response) return { status:'network', code:null, fields:{} }
  const data=caught.response.data as {
    error?:{ code?:unknown; details?:{ fields?:Record<string,unknown> } }
  }|undefined
  const fields: Partial<Record<RegistrationField,string>>={}
  for(const field of registrationFields){
    const raw=data?.error?.details?.fields?.[field]
    const candidate=Array.isArray(raw)?raw[0]:raw
    const message=typeof candidate==='string'
      ? candidate
      : candidate&&typeof candidate==='object'&&'message' in candidate&&typeof candidate.message==='string'
        ? candidate.message
        : null
    if(message) fields[field]=message
  }
  return {
    status:caught.response.status,
    code:typeof data?.error?.code==='string'?data.error.code:null,
    fields,
  }
}

export function registrationErrorMessage(caught: unknown, fallback: string) {
  const failure=parseRegistrationFailure(caught)
  if (failure.status==='network') return '无法连接服务器，请检查网络后重试'
  if (typeof failure.status==='number'&&failure.status>=500) return '服务暂时不可用，请稍后重试'
  return fallback
}
