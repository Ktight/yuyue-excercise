import { apiClient } from '@/api/client'
import { getAllPages } from '@/api/pagination'

export type MembershipKind = 'count' | 'month' | 'quarter' | 'year' | 'stored_value'
export type MembershipValidity = 'active' | 'expiring' | 'expired' | 'not_started'

export interface Assessment {
  id: string
  company_id: string
  student_id: string
  recorder: { id: string; name: string }
  assess_date: string
  height: number | null
  weight: number | null
  posture_spine: string
  posture_pelvis: string
  posture_shoulder: string
  flexibility_score: number | null
  core_strength_score: number | null
  photos: string[]
  notes: string
  created_at: string
  updated_at: string
}

export type AssessmentWrite = Omit<Assessment, 'id' | 'company_id' | 'student_id' | 'recorder' | 'created_at' | 'updated_at'>

export type MembershipChangeKind = 'create' | 'renew' | 'replace' | 'balance_correction' | 'attendance_deduction' | 'attendance_correction'
export interface MembershipSnapshot {
  kind: MembershipKind
  starts_on: string
  expires_on: string
  balance: number
}
export interface MembershipChange {
  id: string
  kind: MembershipChangeKind
  before_snapshot: MembershipSnapshot | null
  after_snapshot: MembershipSnapshot
  reason: string
  actor: { id: string; name: string }
  operated_at: string
}

export interface StudentProfile {
  id: string
  company_id: string
  account: { id: string; mobile: string; name: string; avatar: string; status: 'active' | 'disabled' }
  home_store: { id: string; name: string }
  primary_trainer: { id: string; name: string } | null
  gender: 'unspecified' | 'female' | 'male' | 'other'
  birth_date: string | null
  emergency_contact: string
  health_notes: string
  injury_history: string
  contraindications: string
  training_goal: string
  preferred_style: string
  status: 'active' | 'disabled'
  membership: {
    kind: MembershipKind
    starts_on: string
    expires_on: string
    balance: number
    validity_status: MembershipValidity
  }
  latest_assessment: Pick<Assessment, 'id' | 'assess_date' | 'height' | 'weight' | 'flexibility_score' | 'core_strength_score' | 'photos'> | null
  latest_class_date: string | null
  created_at: string
  updated_at: string
}

export interface StudentCreate {
  mobile: string
  password: string
  name: string
  company_id?: number
  home_store_id: number
  primary_trainer_id?: number | null
  gender?: StudentProfile['gender']
  birth_date?: string | null
  emergency_contact?: string
  health_notes?: string
  injury_history?: string
  contraindications?: string
  training_goal?: string
  preferred_style?: string
  membership_kind: MembershipKind
  membership_starts_on: string
  membership_expires_on: string
  membership_balance?: number
}

export interface StudentsListParams {
  q?: string
  home_store_id?: string
  primary_trainer_id?: string
  membership_status?: MembershipValidity
}

export type MembershipChangeType = 'renew' | 'replace' | 'balance_correction'
export type StudentUpdate = Partial<Omit<StudentCreate, 'mobile' | 'password' | 'name' | 'company_id'>> & {
  status?: 'active' | 'disabled'
  membership_change_type?: MembershipChangeType
  membership_change_reason?: string
}

export const studentsApi = {
  async getList(params?: StudentsListParams) {
    return getAllPages<StudentProfile>('students/', params)
  },
  async getDetail(id: string) { return (await apiClient.get<StudentProfile>(`students/${id}/`)).data },
  async create(payload: StudentCreate) { return (await apiClient.post<StudentProfile>('students/', payload)).data },
  async update(id: string, payload: StudentUpdate) { return (await apiClient.patch<StudentProfile>(`students/${id}/`, payload)).data },
  async search(query: string) { return this.getList({ q: query }) },
}

export const assessmentsApi = {
  async getList(studentId: string, params?: Record<string, string>) {
    return getAllPages<Assessment>(`students/${studentId}/assessments/`, params, true)
  },
  async getDetail(studentId: string, assessmentId: string) {
    return (await apiClient.get<Assessment>(`students/${studentId}/assessments/${assessmentId}/`)).data
  },
  async create(studentId: string, payload: AssessmentWrite) {
    return (await apiClient.post<Assessment>(`students/${studentId}/assessments/`, payload)).data
  },
  async update(studentId: string, assessmentId: string, payload: Partial<AssessmentWrite>) {
    return (await apiClient.patch<Assessment>(`students/${studentId}/assessments/${assessmentId}/`, payload)).data
  },
}

export const membershipChangesApi = {
  async getList(studentId: string) {
    return getAllPages<MembershipChange>(`students/${studentId}/membership-changes/`)
  },
}
