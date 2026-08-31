import { apiClient } from '@/api/client'
import { getAllPages } from '@/api/pagination'
import type { LifecycleStatus } from '@/api/modules/companies'

export type CourseCategory = 'private' | 'small_group' | 'group'
export type CourseDifficulty = 'beginner' | 'intermediate' | 'advanced'

export interface CourseTemplate {
  id: string
  company_id: string
  name: string
  category: CourseCategory
  default_duration_minutes: number
  default_capacity: number
  difficulty: CourseDifficulty
  description: string
  cover: string
  count_cost: number
  stored_value_cost: number
  status: LifecycleStatus
  created_at: string
  updated_at: string
}

export interface CourseTemplateListParams {
  q?: string
  category?: CourseCategory
  status?: LifecycleStatus
}
export interface CourseTemplateCreate {
  company_id?: number
  name: string
  category: CourseCategory
  default_duration_minutes: number
  default_capacity: number
  difficulty: CourseDifficulty
  description?: string
  cover?: string
  count_cost: number
  stored_value_cost: number
  status?: LifecycleStatus
}
export type CourseTemplateUpdate = Partial<Omit<CourseTemplateCreate, 'company_id'>>
/** @deprecated Prefer the precise create/update request types. */
export type CourseTemplateWrite = CourseTemplateCreate

export const courseTemplatesApi = {
  async getList(params: CourseTemplateListParams = {}) {
    return getAllPages<CourseTemplate>('course-templates/', params)
  },
  async getDetail(id: string) { return (await apiClient.get<CourseTemplate>(`course-templates/${id}/`)).data },
  async create(payload: CourseTemplateCreate) { return (await apiClient.post<CourseTemplate>('course-templates/', payload)).data },
  async update(id: string, payload: CourseTemplateUpdate) { return (await apiClient.patch<CourseTemplate>(`course-templates/${id}/`, payload)).data },
  async delete(id: string) { await apiClient.delete(`course-templates/${id}/`) },
}

export type ScheduleStatus = 'draft' | 'published' | 'cancelled' | 'completed'
export type ScheduleMode = 'single' | 'recurring'
export type BookingAvailability = 'open' | 'already_booked' | 'full' | 'deadline_passed' | 'started' | 'not_published'
export interface ScheduleListParams {
  available?: boolean
  category?: CourseCategory
  ordering?: 'starts_at' | '-starts_at'
  starts_before?: string
  starts_from?: string
  status?: ScheduleStatus
  store_id?: number
  trainer_id?: number
}

export interface CourseSchedule {
  id: string
  company_id: string
  store_id: string
  store_name: string
  room_id: string
  room_name: string
  course_template_id: string
  course_name: string
  category: CourseCategory
  trainer_id: string
  trainer_name: string
  starts_at: string
  ends_at: string
  capacity: number
  bookings_count: number
  booking_deadline: string | null
  mode: ScheduleMode
  recurring_batch_key: string
  status: ScheduleStatus
  completed_at: string | null
  cancelled_at: string | null
  cancellation_reason: string
  course_description: string
  course_cover: string
  course_difficulty: CourseDifficulty
  trainer_avatar: string
  viewer_booking_id: string | null
  viewer_booking_status: CourseBooking['status'] | null
  booking_availability: BookingAvailability
  can_book: boolean
}

interface ScheduleWriteBase {
  course_template_id: number
  store_id: number
  room_id: number
  trainer_id: number
  capacity?: number | null
  booking_deadline?: string | null
  publish?: boolean
}

export type ScheduleWrite = ScheduleWriteBase & (
  | { mode?: 'single'; starts_at: string; ends_at: string; recurrence?: never }
  | { mode: 'recurring'; starts_at?: never; ends_at?: never; recurrence: {
    start_date: string
    weekdays: number[]
    weeks: number
    start_time: string
    end_time: string
    booking_deadline_minutes?: number | null
  } }
)

export type ScheduleUpdate = Partial<Pick<ScheduleWriteBase, 'store_id' | 'room_id' | 'trainer_id' | 'capacity' | 'booking_deadline'>> & {
  starts_at?: string
  ends_at?: string
}

export interface CourseBooking {
  id: string
  company_id: string
  status: 'booked' | 'cancelled'
  booked_at: string
  student: { id: string; name: string; home_store_id: string }
  schedule: CourseSchedule
  hold_type: 'count' | 'stored_value' | null
  hold_value: number
  hold_status: 'none' | 'held' | 'released' | 'consumed'
  cancelled_at: string | null
  cancellation_reason: string
  attendance: BookingAttendance | null
}

export interface Attendance {
  id: string
  booking_id: string
  schedule_id: string
  student_id: string
  student_name: string
  status: 'present' | 'late' | 'absent' | 'leave'
  checked_in_at: string | null
  operated_by_id: string
  deduction_type: 'count' | 'stored_value' | null
  deduction_value: number
  deducted_at: string | null
}

export interface BookingAttendance extends Attendance {
  class_record_id: string | null
  feedback_id: string | null
}

export interface BookingListParams {
  schedule_id?: number
  status?: CourseBooking['status']
}

export const schedulesApi = {
  async getList(params?: ScheduleListParams) {
    return getAllPages<CourseSchedule>('schedules/', params)
  },
  async getDetail(id: string) { return (await apiClient.get<CourseSchedule>(`schedules/${id}/`)).data },
  async create(payload: ScheduleWrite) {
    return (await apiClient.post<CourseSchedule | { created_count: number; results: CourseSchedule[] }>('schedules/', payload)).data
  },
  async update(id: string, payload: ScheduleUpdate) {
    return (await apiClient.patch<CourseSchedule>(`schedules/${id}/`, payload)).data
  },
  async publish(id: string) { return (await apiClient.post<CourseSchedule>(`schedules/${id}/publish/`)).data },
  async cancel(id: string, reason: string) { return (await apiClient.post<CourseSchedule>(`schedules/${id}/cancel/`, { reason })).data },
  async complete(id: string) { return (await apiClient.post<CourseSchedule>(`schedules/${id}/complete/`)).data },
}

export const bookingApi = {
  async book(scheduleId: string, studentId?: string) {
    return (await apiClient.post<CourseBooking>('bookings/', {
      schedule_id: Number(scheduleId), ...(studentId ? { student_id: Number(studentId) } : {}),
    })).data
  },
  async cancel(bookingId: string, reason = '') {
    return (await apiClient.post<CourseBooking>(`bookings/${bookingId}/cancel/`, { reason })).data
  },
  async getList(params?: BookingListParams) {
    return getAllPages<CourseBooking>('bookings/', params)
  },
  async getMyBookings() { return getAllPages<CourseBooking>('bookings/') },
  async checkIn(bookingId: string) {
    return (await apiClient.post<Attendance>(`bookings/${bookingId}/check-in/`)).data
  },
  async getScheduleBookings(scheduleId: string) {
    return getAllPages<CourseBooking>('bookings/', { schedule_id: Number(scheduleId) })
  },
}
