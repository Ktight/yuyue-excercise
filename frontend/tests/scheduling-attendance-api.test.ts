import { afterEach, describe, expect, it, vi } from 'vitest'

import { apiClient } from '@/api/client'
import { attendanceApi } from '@/api/modules/attendance'
import { bookingApi, schedulesApi } from '@/api/modules/courses'

describe('schedule, booking and attendance API contracts', () => {
  afterEach(() => vi.restoreAllMocks())

  it('uses the literal OpenAPI schedule and booking paths without an invented v2 prefix', async () => {
    const get = vi.spyOn(apiClient, 'get').mockResolvedValue({ data: { results: [] } })
    const post = vi.spyOn(apiClient, 'post').mockResolvedValue({ data: { id: '1' } })
    const patch = vi.spyOn(apiClient, 'patch').mockResolvedValue({ data: { id: '8' } })

    await schedulesApi.getList({ status: 'published', ordering: '-starts_at', store_id: 3 })
    await schedulesApi.create({
      course_template_id: 1, store_id: 3, room_id: 4, trainer_id: 5, mode: 'recurring',
      recurrence: { start_date: '2026-09-01', weekdays: [2, 4], weeks: 4, start_time: '09:00', end_time: '10:00' },
    })
    await schedulesApi.complete('8')
    await schedulesApi.update('8', { room_id: 4, capacity: 6, booking_deadline: null })
    await bookingApi.book('8', '12')
    await bookingApi.getScheduleBookings('8')
    await bookingApi.cancel('41', '管理人员代取消')
    await bookingApi.checkIn('41')

    expect(get).toHaveBeenCalledWith('schedules/', { params: { status: 'published', ordering: '-starts_at', store_id: 3 } })
    expect(post).toHaveBeenCalledWith('schedules/', expect.objectContaining({ mode: 'recurring' }))
    expect(post).toHaveBeenCalledWith('schedules/8/complete/')
    expect(patch).toHaveBeenCalledWith('schedules/8/', { room_id: 4, capacity: 6, booking_deadline: null })
    expect(post).toHaveBeenCalledWith('bookings/', { schedule_id: 8, student_id: 12 })
    expect(get).toHaveBeenCalledWith('bookings/', { params: { schedule_id: 8 } })
    expect(post).toHaveBeenCalledWith('bookings/41/cancel/', { reason: '管理人员代取消' })
    expect(post).toHaveBeenCalledWith('bookings/41/check-in/')
  })

  it('rejects immutable schedule fields from the update type', () => {
    if (false) {
      // @ts-expect-error course_template_id is immutable on schedule PATCH
      void schedulesApi.update('8', { course_template_id: 1 })
      // @ts-expect-error status is changed only by lifecycle commands
      void schedulesApi.update('8', { status: 'published' })
      // @ts-expect-error recurring batch identity cannot be patched
      void schedulesApi.update('8', { recurring_batch_key: 'batch' })
    }
    expect(true).toBe(true)
  })

  it('sends a student booking body with only the schedule identity',async()=>{
    const post=vi.spyOn(apiClient,'post').mockResolvedValue({data:{id:'41'}})
    await bookingApi.book('8')
    expect(post).toHaveBeenCalledWith('bookings/',{schedule_id:8})
  })

  it('sends a student cancellation with only the fixed personal reason',async()=>{
    const post=vi.spyOn(apiClient,'post').mockResolvedValue({data:{id:'41'}})
    await bookingApi.cancel('41','学员本人取消')
    expect(post).toHaveBeenCalledWith('bookings/41/cancel/',{reason:'学员本人取消'})
  })

  it('sends batch attendance as one request and corrections with a mandatory reason', async () => {
    const post = vi.spyOn(apiClient, 'post').mockResolvedValue({ data: { results: [] } })

    await attendanceApi.batchCheckIn('8', [{ booking_id: 1, status: 'present' }, { booking_id: 2, status: 'late' }])
    await attendanceApi.correct('3', 'leave', '补交请假证明')

    expect(post).toHaveBeenCalledWith('schedules/8/attendance/batch/', {
      entries: [{ booking_id: 1, status: 'present' }, { booking_id: 2, status: 'late' }],
    })
    expect(post).toHaveBeenCalledWith('attendance/3/correct/', { status: 'leave', reason: '补交请假证明' })
  })
})
