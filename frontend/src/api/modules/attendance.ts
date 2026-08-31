import { apiClient } from '@/api/client'
import { getAllPages } from '@/api/pagination'

export type AttendanceStatus = 'present' | 'late' | 'absent' | 'leave'

export interface Attendance {
  id: string
  booking_id: string
  schedule_id: string
  student_id: string
  student_name: string
  status: AttendanceStatus
  checked_in_at: string | null
  operated_by_id: string
  deduction_type: 'count' | 'stored_value' | null
  deduction_value: number
  deducted_at: string | null
}

export interface AttendanceStats {
  students: Array<{
    student_id: string
    student_name: string
    attendance_rate: number | null
    late_count: number
    leave_count: number
    consecutive_attendance: number
  }>
  schedules: Array<{
    schedule_id: string
    course_name: string
    booked_count: number
    attended_count: number
    attendance_rate: number | null
  }>
}

export interface AttendanceStatsParams {
  schedule_id?: number
  student_id?: number
}

export const attendanceApi = {
  async getScheduleAttendances(scheduleId: string) {
    return getAllPages<Attendance>('attendance/', { schedule_id: Number(scheduleId) })
  },
  async createAttendance(bookingId: string, status: AttendanceStatus = 'present') {
    return (await apiClient.post<Attendance>('attendance/', { booking_id: Number(bookingId), status })).data
  },
  async batchCheckIn(scheduleId: string, entries: Array<{ booking_id: number; status: AttendanceStatus }>) {
    return (await apiClient.post<{ results: Attendance[] }>(`schedules/${scheduleId}/attendance/batch/`, { entries })).data.results
  },
  async markLeave(attendanceId: string, reason: string) {
    return (await apiClient.post<Attendance>(`attendance/${attendanceId}/correct/`, { status: 'leave', reason })).data
  },
  async correct(attendanceId: string, status: AttendanceStatus, reason: string) {
    return (await apiClient.post<Attendance>(`attendance/${attendanceId}/correct/`, { status, reason })).data
  },
  async getStats(params?: AttendanceStatsParams) {
    return (await apiClient.get<AttendanceStats>('attendance/stats/', { params })).data
  },
}
