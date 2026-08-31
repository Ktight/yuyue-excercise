import { apiClient } from '@/api/client'
import { getAllPages } from '@/api/pagination'

export type TrainingPlanStatus = 'active' | 'paused' | 'completed'

export interface LinkedClassRecordSummary {
  id: string
  class_date: string
  theme: string
  session_number: number
  completion_rating: number | null
  status: string
}

export interface TrainingPlanRatingTrendPoint {
  week_start: string
  completed_sessions: number
  average_rating: number | null
}

export interface TrainingPlan {
  id: string
  company_id: string
  student_id: string
  student_name: string
  trainer_id: string
  trainer_name: string
  title: string
  start_date: string
  end_date: string
  target_frequency_per_week: number
  goal_description: string
  focus_tags: string[]
  next_session_number: number
  status: TrainingPlanStatus
  progress: {
    target_sessions: number
    completed_sessions: number
    progress_percentage: number
    average_rating: number | null
    rating_trend: TrainingPlanRatingTrendPoint[]
  }
  linked_records?: {
    total: number
    limit: number
    offset: number
    results: LinkedClassRecordSummary[]
  }
  created_at: string
  updated_at: string
}

export interface TrainingPlanWrite {
  student_id: number
  title: string
  start_date: string
  end_date: string
  target_frequency_per_week: number
  goal_description: string
  focus_tags?: string[]
}

export type TrainingPlanUpdate = Omit<Partial<TrainingPlanWrite>, 'student_id'>

export const trainingPlansApi = {
  async list(params?: { student_id?: number; trainer_id?: number; status?: TrainingPlanStatus }) {
    return getAllPages<TrainingPlan>('training-plans/', params)
  },
  async get(id: string, params?: { linked_records_limit?: number; linked_records_offset?: number }) {
    return (await apiClient.get<TrainingPlan>(`training-plans/${id}/`, { params })).data
  },
  async create(payload: TrainingPlanWrite) {
    return (await apiClient.post<TrainingPlan>('training-plans/', payload)).data
  },
  async update(id: string, payload: TrainingPlanUpdate) {
    return (await apiClient.patch<TrainingPlan>(`training-plans/${id}/`, payload)).data
  },
  async pause(id: string) { return (await apiClient.post<TrainingPlan>(`training-plans/${id}/pause/`)).data },
  async resume(id: string) { return (await apiClient.post<TrainingPlan>(`training-plans/${id}/resume/`)).data },
  async complete(id: string) { return (await apiClient.post<TrainingPlan>(`training-plans/${id}/complete/`)).data },
  async remove(id: string) { await apiClient.delete(`training-plans/${id}/`) },
}
