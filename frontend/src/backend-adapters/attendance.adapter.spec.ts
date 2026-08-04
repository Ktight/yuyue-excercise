import { describe, expect, it } from 'vitest';
import { server } from '@/shared/mocks/server';
import { attendanceHandlers } from '@/features/attendance';
import {
  checkInAttendance,
  confirmAttendance,
  fetchAttendances,
  fetchAttendanceStats,
} from './attendance.adapter';

describe('attendance adapter', () => {
  it('maps student and confirmation fields', async () => {
    server.use(...attendanceHandlers);
    const result = await fetchAttendances({ scheduleId: 1 });
    expect(result.items[0]).toMatchObject({
      studentId: 6,
      status: 'pending',
      checkedById: null,
      confirmedById: null,
      confirmationNote: '',
    });
  });

  it('supports student check-in followed by trainer confirmation', async () => {
    server.use(...attendanceHandlers);
    expect((await checkInAttendance(1)).status).toBe('checked_in');
    const confirmed = await confirmAttendance(1, 'present', '已核对');
    expect(confirmed).toMatchObject({
      status: 'present',
      confirmedById: 4,
      confirmationNote: '已核对',
    });
  });

  it('maps both stats dimensions', async () => {
    server.use(...attendanceHandlers);
    const stats = await fetchAttendanceStats({ studentId: 6, scheduleId: 1 });
    expect(stats.studentStats?.attendanceRate).toBe(100);
    expect(stats.courseStats?.arrivedCount).toBe(1);
  });
});
