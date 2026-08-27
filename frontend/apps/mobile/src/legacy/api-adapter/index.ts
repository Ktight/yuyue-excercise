export { createMockAuthGateway } from './auth.mock';
export { createMockStudentGateway } from './student.mock';
export { createMockTrainerGateway } from './trainer.mock';
export { MobileApiError } from './errors';
export type {
  AuthGatewayOptions,
  AuthSession,
  MobileAppRole,
  MobileAuthGateway,
  MobileUser,
} from './auth.types';
export type {
  MobileAttendance,
  MobileBooking,
  MobileSchedule,
  StudentClassRecord,
  StudentClassRecordDetail,
  StudentFeedback,
  StudentFeedbackCreate,
  StudentFeedbackFeeling,
  StudentMobileGateway,
  StudentMobileHome,
  StudentMobileProfile,
  StudentTrainingPlan,
  TrainerClassRecord,
  TrainerClassMediaCreate,
  TrainerClassRecordUpdate,
  TrainerMobileGateway,
  TrainerMobileStudent,
} from './mobile.types';

import { createCurrentAuthGateway, createCurrentStudentGateway, createCurrentTrainerGateway } from './current';
import type { AuthGatewayOptions } from './auth.types';

export function createAuthGateway(_options: AuthGatewayOptions) {
  return createCurrentAuthGateway(_options.appRole);
}

export function createStudentGateway(_options: AuthGatewayOptions) {
  return createCurrentStudentGateway();
}

export function createTrainerGateway(_options: AuthGatewayOptions) {
  return createCurrentTrainerGateway();
}
