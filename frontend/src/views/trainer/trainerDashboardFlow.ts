import axios from 'axios'

import type { AuthenticatedUser } from '@/api/modules/auth'
import type { DashboardParams, Period } from '@/api/modules/dashboard'

export interface TrainerDashboardView {
  period: Period
  summary: {
    course_count: number
    service_student_count: number
    responsible_student_count: number
    average_rating: number | null
  }
  rating_trend: Array<{ week_start: string; average_rating: number }>
  rating_trend_status: 'ready' | 'partial' | 'invalid' | 'empty'
  student_attendance: Array<{
    student_id: string
    name: string
    attendance_total: number
    attendance_rate: number | null
  }>
  student_attendance_status: 'ready' | 'partial' | 'invalid' | 'empty'
  warnings: string[]
}

const record = (value: unknown): value is Record<string, unknown> => Boolean(value) && typeof value === 'object' && !Array.isArray(value)
const finiteBetween = (value: unknown, min: number, max: number): value is number => typeof value === 'number' && Number.isFinite(value) && value >= min && value <= max
const count = (value: unknown): value is number => Number.isInteger(value) && Number(value) >= 0
const positiveId = (value: unknown): value is string => typeof value === 'string' && /^[1-9]\d*$/.test(value)
const monday = (value: string) => {
  const [year, month, day] = value.split('-').map(Number)
  return new Date(Date.UTC(year, month - 1, day)).getUTCDay() === 1
}

export function shanghaiToday() {
  return new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Shanghai', year: 'numeric', month: '2-digit', day: '2-digit' }).format(new Date())
}

export function validDate(value: unknown): value is string {
  if (typeof value !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(value)) return false
  const [year, month, day] = value.split('-').map(Number)
  const parsed = new Date(Date.UTC(year, month - 1, day))
  return parsed.getUTCFullYear() === year && parsed.getUTCMonth() === month - 1 && parsed.getUTCDate() === day
}

function dayNumber(value: string) {
  const [year, month, day] = value.split('-').map(Number)
  return Date.UTC(year, month - 1, day) / 86_400_000
}

export function validateDashboardRange(start: string, end: string, today = shanghaiToday()) {
  const errors: { start_date?: string; end_date?: string } = {}
  if (!validDate(start)) errors.start_date = '请选择真实有效的开始日期。'
  if (!validDate(end)) errors.end_date = '请选择真实有效的结束日期。'
  if (errors.start_date || errors.end_date) return errors
  if (start > end) errors.end_date = '结束日期不能早于开始日期。'
  else if (end > today) errors.end_date = '结束日期不能晚于今天。'
  else if (dayNumber(end) - dayNumber(start) > 365) errors.end_date = '统计区间最多为 366 个自然日。'
  return errors
}

export function expectedDashboardPeriod(params: DashboardParams | undefined, today = shanghaiToday()): Period {
  return params
    ? { start_date: params.start_date!, end_date: params.end_date! }
    : { start_date: `${today.slice(0, 8)}01`, end_date: today }
}

export function parseTrainerDashboard(value: unknown, actor: AuthenticatedUser, expectedPeriod: Period): TrainerDashboardView | null {
  if (actor.role !== 'trainer' || !positiveId(actor.id) || !positiveId(actor.company_id)) return null
  if (!record(value) || value.kind !== 'trainer' || value.role !== 'trainer' || !record(value.scope)) return null
  if (value.scope.type !== 'trainer' || value.scope.trainer_id !== actor.id || value.scope.company_id !== actor.company_id) return null
  if (!record(value.period) || !validDate(value.period.start_date) || !validDate(value.period.end_date)) return null
  if (value.period.start_date !== expectedPeriod.start_date || value.period.end_date !== expectedPeriod.end_date) return null
  if (!record(value.summary)) return null
  const { course_count, service_student_count, responsible_student_count, average_rating } = value.summary
  if (!count(course_count) || !count(service_student_count) || !count(responsible_student_count)) return null
  if (average_rating !== null && !finiteBetween(average_rating, 0, 5)) return null
  if (!Array.isArray(value.rating_trend) || !Array.isArray(value.student_attendance) || !Array.isArray(value.today_courses) || !Array.isArray(value.recent_records)) return null

  const warnings: string[] = []
  const rating_trend: TrainerDashboardView['rating_trend'] = []
  const seenWeeks = new Set<string>()
  let previousWeek = ''
  let ratingInvalid = false
  for (const item of value.rating_trend) {
    if (!record(item) || !validDate(item.week_start) || !monday(item.week_start) || !finiteBetween(item.average_rating, 0, 5) || seenWeeks.has(item.week_start) || (previousWeek && item.week_start <= previousWeek)) {
      ratingInvalid = true
      continue
    }
    seenWeeks.add(item.week_start)
    previousWeek = item.week_start
    rating_trend.push({ week_start: item.week_start, average_rating: item.average_rating })
  }
  if (ratingInvalid) warnings.push('部分评分趋势数据异常，已隐藏。')

  const student_attendance: TrainerDashboardView['student_attendance'] = []
  const seenStudents = new Set<string>()
  let attendanceInvalid = false
  for (const item of value.student_attendance) {
    if (!record(item) || !positiveId(item.student_id) || typeof item.name !== 'string' || !item.name.trim() || !count(item.attendance_total) || (item.attendance_rate !== null && !finiteBetween(item.attendance_rate, 0, 100)) || seenStudents.has(item.student_id)) {
      attendanceInvalid = true
      continue
    }
    seenStudents.add(item.student_id)
    student_attendance.push({ student_id: item.student_id, name: item.name.trim(), attendance_total: item.attendance_total, attendance_rate: item.attendance_rate })
  }
  if (attendanceInvalid) warnings.push('部分学员出勤数据异常，已隐藏。')

  return {
    period: { start_date: value.period.start_date, end_date: value.period.end_date },
    summary: { course_count, service_student_count, responsible_student_count, average_rating },
    rating_trend,
    rating_trend_status: ratingInvalid ? (rating_trend.length ? 'partial' : 'invalid') : (rating_trend.length ? 'ready' : 'empty'),
    student_attendance,
    student_attendance_status: attendanceInvalid ? (student_attendance.length ? 'partial' : 'invalid') : (student_attendance.length ? 'ready' : 'empty'),
    warnings,
  }
}

export function safeDashboardError(error: unknown) {
  if (!axios.isAxiosError(error) || !error.response) return '无法连接服务器，请检查网络后重试。'
  const code = typeof error.response.data?.error?.code === 'string' ? error.response.data.error.code : ''
  const stable: Record<string, string> = {
    date_order: '结束日期不能早于开始日期。',
    future_end_date: '结束日期不能晚于今天。',
    date_range_too_large: '统计区间最多为 366 个自然日。',
  }
  if (stable[code]) return stable[code]
  if (error.response.status === 401) return '登录状态已失效，请重新登录。'
  if (error.response.status === 403) return '当前账号无权查看个人教学数据。'
  if (error.response.status === 400) return '日期范围无效，请调整后重试。'
  if (error.response.status >= 500) return '个人教学数据暂不可用，请稍后重试。'
  return '个人教学数据加载失败，请稍后重试。'
}
