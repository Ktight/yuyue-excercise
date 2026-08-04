import { http, HttpResponse } from 'msw';
import type { components } from '@/generated/api-types';
import { MOCK_ATTENDANCES } from './attendance.fixtures';

type Confirmation = components['schemas']['AttendanceConfirmationRequest'];
const ok = <T>(data: T) => HttpResponse.json({ code: 'OK', message: '', data });
const missing = () =>
  HttpResponse.json(
    { code: 'NOT_FOUND', message: '考勤不存在', errors: {}, request_id: 'req_mock' },
    { status: 404 },
  );

function studentCheckIn(id: number) {
  const index = MOCK_ATTENDANCES.findIndex((value) => value.id === id);
  const current = MOCK_ATTENDANCES[index];
  if (!current) return;
  const now = new Date().toISOString();
  MOCK_ATTENDANCES[index] = {
    ...current,
    status: 'checked_in',
    check_in_time: now,
    checked_by: current.student,
    checked_by_name: current.student_name,
    updated_at: now,
  };
  return MOCK_ATTENDANCES[index];
}

function confirm(id: number, body: Confirmation) {
  const index = MOCK_ATTENDANCES.findIndex((value) => value.id === id);
  const current = MOCK_ATTENDANCES[index];
  if (!current) return;
  const now = new Date().toISOString();
  MOCK_ATTENDANCES[index] = {
    ...current,
    status: body.status,
    confirmed_at: now,
    confirmed_by: 4,
    confirmed_by_name: 'Mock 教练',
    confirmation_note: body.note ?? '',
    updated_at: now,
  };
  return MOCK_ATTENDANCES[index];
}

export const attendanceHandlers = [
  http.get('/api/attendances/', ({ request }) => {
    const scheduleId = Number(new URL(request.url).searchParams.get('schedule_id')) || undefined;
    const items = MOCK_ATTENDANCES.filter((value) => !scheduleId || value.schedule === scheduleId);
    return ok({ items, page: 1, page_size: 20, total: items.length });
  }),
  http.get('/api/attendances/stats/', ({ request }) => {
    const url = new URL(request.url);
    const studentId = Number(url.searchParams.get('student_id')) || undefined;
    const scheduleId = Number(url.searchParams.get('schedule_id')) || undefined;
    const data: Record<string, unknown> = {};
    if (studentId)
      data.student_stats = {
        student_id: studentId,
        total_count: 1,
        attended_count: 1,
        attendance_rate: 100,
        late_count: 0,
        leave_count: 0,
        consecutive_attendance: 1,
      };
    if (scheduleId)
      data.course_stats = {
        schedule_id: scheduleId,
        booking_count: 1,
        arrived_count: 1,
        attendance_rate: 100,
      };
    return ok(data);
  }),
  http.get('/api/attendances/:id/', ({ params }) => {
    const value = MOCK_ATTENDANCES.find((item) => item.id === Number(params.id));
    return value ? ok(value) : missing();
  }),
  http.post('/api/attendances/:id/check-in/', ({ params }) => {
    const value = studentCheckIn(Number(params.id));
    return value ? ok(value) : missing();
  }),
  http.post('/api/attendances/:id/confirm/', async ({ params, request }) => {
    const value = confirm(Number(params.id), (await request.json()) as Confirmation);
    return value ? ok(value) : missing();
  }),
];
