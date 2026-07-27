import { setupWorker } from 'msw/browser';
import { healthHandlers } from '@/shared/mocks/handlers';
import { authHandlers } from '@/features/auth';
import { usersHandlers } from '@/features/users';
import { companiesHandlers } from '@/features/companies';
import { storesHandlers } from '@/features/stores';
import { roomsHandlers } from '@/features/rooms';
import { courseTemplatesHandlers } from '@/features/course-templates';
import { studentsHandlers } from '@/features/students';
import { bodyAssessmentsHandlers } from '@/features/body-assessments';
import { schedulesHandlers } from '@/features/schedules';
import { bookingsHandlers } from '@/features/bookings';
import { attendanceHandlers } from '@/features/attendance';
import { classTemplatesHandlers } from '@/features/class-templates';
import { classRecordsHandlers } from '@/features/class-records';
import { trainingPlansHandlers } from '@/features/training-plans';
import { feedbackHandlers } from '@/features/feedback';
import { reportsHandlers } from '@/features/reports';
import { dashboardHandlers } from '@/features/dashboard';
import { remindersHandlers } from '@/features/reminders';
import { studentSelfServiceHandlers } from '@/features/student-self-service';

const worker = setupWorker(
  ...healthHandlers,
  ...authHandlers,
  ...usersHandlers,
  ...companiesHandlers,
  ...storesHandlers,
  ...roomsHandlers,
  ...courseTemplatesHandlers,
  ...studentsHandlers,
  ...bodyAssessmentsHandlers,
  ...schedulesHandlers,
  ...bookingsHandlers,
  ...attendanceHandlers,
  ...classTemplatesHandlers,
  ...classRecordsHandlers,
  ...trainingPlansHandlers,
  ...feedbackHandlers,
  ...reportsHandlers,
  ...dashboardHandlers,
  ...remindersHandlers,
  ...studentSelfServiceHandlers,
);

export async function startMocks(): Promise<void> {
  await worker.start({
    onUnhandledRequest(request) {
      const url = new URL(request.url);
      if (url.pathname.startsWith('/api/')) {
        throw new Error(`[MSW] 未实现的 API Mock：${request.method} ${url.pathname}`);
      }
    },
  });
}
