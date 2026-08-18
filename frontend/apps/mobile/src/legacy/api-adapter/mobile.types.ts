import type { MobileAppRole } from './auth.types';

export interface MobileGatewayOptions {
  apiBaseUrl: string;
  appRole: MobileAppRole;
}

export interface MobileSchedule {
  id: number;
  sourceId?: string;
  date: string;
  startTime: string;
  endTime: string;
  name: string;
  description?: string;
  practiceReminder?: string;
  trainerName: string;
  roomName: string;
  capacity: number;
  bookingsCount: number;
  remainingCapacity: number;
  participantIds?: number[];
  participantNames?: string[];
  status: 'published' | 'cancelled' | 'completed';
  recordEligible?: boolean;
}

export interface MobileBooking {
  id: number;
  scheduleId: number;
  status: 'booked' | 'cancelled';
  schedule: MobileSchedule;
}

export interface StudentMobileHome {
  generatedAt: string;
  studentName: string;
  nextClass: MobileSchedule | null;
  completedSessions: number;
  attendanceRate: number;
  currentStreakDays: number;
  activePlanCount: number;
}

export interface StudentMobileProfile {
  name: string;
  phone: string;
  avatarUrl: string | null;
  storeName: string;
  trainerName: string;
  joinedAt: string;
  trainingGoals: string[];
  membership: {
    typeLabel: string;
    status: string;
    expiresAt: string | null;
    remainingSessions: number | null;
  } | null;
}

export interface StudentClassRecord {
  id: number;
  /** Scoped source course; null is reserved for legacy demo records. */
  courseId?: number | null;
  classDate: string;
  theme: string;
  trainerName: string;
  sessionNumber: number;
  completionRating: number | null;
  improvementTags: string[];
  homework: string;
  hasFeedback: boolean;
  /** Present when the scoped records endpoint includes short-lived media URLs. */
  media?: Array<{
    id: number;
    type: 'image' | 'video';
    url: string;
    thumbnailUrl: string;
    caption: string;
  }>;
}

export interface StudentClassRecordDetail extends StudentClassRecord {
  trainerNotes: string;
  nextFocus: string;
  poses: Array<{
    name: string;
    durationMinutes: number;
    notes: string;
  }>;
  media: Array<{
    id: number;
    type: 'image' | 'video';
    url: string;
    thumbnailUrl: string;
    caption: string;
  }>;
}

export interface StudentTrainingPlan {
  id: number;
  title: string;
  trainerName: string;
  status: string;
  startDate: string;
  endDate: string;
  completedSessionsCount: number;
  progressPercentage: number;
  goalDescription: string;
  focusTags: string[];
}

export type StudentFeedbackFeeling = 'easy' | 'moderate' | 'hard';

export interface StudentFeedback {
  id: number;
  classRecordId: number;
  feeling: StudentFeedbackFeeling;
  improvementNote: string;
  comment: string;
  createdAt: string;
}

export interface StudentFeedbackCreate {
  classRecordId: number;
  feeling: StudentFeedbackFeeling;
  improvementNote: string;
  comment: string;
}

export interface TrainerMobileStudent {
  id: number;
  userId: number;
  name: string;
  phone: string;
  avatarUrl: string | null;
  gender: 'male' | 'female';
  birthDate: string | null;
  trainingGoal: string;
  membershipType: string;
  membershipExpiresOn: string;
  membershipActive: boolean;
  status: string;
  recentAssessment: {
    assessedAt: string;
    flexibilityScore: number | null;
    coreStrengthScore: number | null;
    shoulder: string;
    spine: string;
    pelvis: string;
  } | null;
}

export interface TrainerClassRecord {
  id: number;
  scheduleId: number | null;
  studentId: number;
  studentName: string;
  classDate: string;
  theme: string;
  trainerNotes: string;
  homework: string;
  dietGuidance: string;
  completionRating: number | null;
  improvementTags: string[];
  nextFocus: string;
  status: 'draft' | 'completed';
  media: Array<{
    id: number;
    type: 'image' | 'video';
    url: string;
    thumbnailUrl: string | null;
    caption: string;
  }>;
}

export interface TrainerClassRecordUpdate {
  theme: string;
  trainerNotes: string;
  homework: string;
  dietGuidance: string;
  completionRating: number | null;
  improvementTags: string[];
  nextFocus: string;
}

export interface TrainerClassMediaCreate {
  type: 'image' | 'video';
  fileUrl: string;
  thumbnailUrl: string;
  caption: string;
  sortOrder: number;
}

export interface MobileAttendance {
  id: number;
  scheduleId: number;
  studentUserId: number;
  studentName: string;
  status: 'checked_in' | 'present' | 'late' | 'absent' | 'leave';
  checkInTime: string | null;
}

export interface StudentMobileGateway {
  fetchHome(): Promise<StudentMobileHome>;
  fetchProfile(): Promise<StudentMobileProfile>;
  fetchSchedules(): Promise<MobileSchedule[]>;
  fetchBookings(): Promise<MobileBooking[]>;
  bookSchedule(scheduleId: number): Promise<MobileBooking>;
  cancelBooking(bookingId: number): Promise<MobileBooking>;
  fetchClassRecords(): Promise<StudentClassRecord[]>;
  fetchClassRecord(recordId: number): Promise<StudentClassRecordDetail>;
  fetchTrainingPlans(): Promise<StudentTrainingPlan[]>;
  fetchAttendances(): Promise<MobileAttendance[]>;
  checkInAttendance(attendanceId: number): Promise<MobileAttendance>;
  fetchClassRecordFeedback(classRecordId: number): Promise<StudentFeedback | null>;
  createClassRecordFeedback(input: StudentFeedbackCreate): Promise<StudentFeedback>;
}

export interface TrainerMobileGateway {
  fetchSchedules(): Promise<MobileSchedule[]>;
  fetchStudents(): Promise<TrainerMobileStudent[]>;
  fetchClassRecords(): Promise<TrainerClassRecord[]>;
  createClassRecordForMember(
    scheduleId: number,
    memberId: number,
    theme: string,
  ): Promise<TrainerClassRecord>;
  updateClassRecord(recordId: number, input: TrainerClassRecordUpdate): Promise<TrainerClassRecord>;
  completeClassRecord(recordId: number): Promise<TrainerClassRecord>;
  uploadClassMediaFile(
    file: File,
    type: 'image' | 'video',
  ): Promise<{ fileUrl: string; thumbnailUrl: string }>;
  createClassMedia(
    recordId: number,
    input: TrainerClassMediaCreate,
  ): Promise<TrainerClassRecord['media'][number]>;
  deleteClassMedia(recordId: number, mediaId: number): Promise<void>;
  autoCreateAttendances(scheduleId: number): Promise<number>;
  fetchAttendances(scheduleId?: number): Promise<MobileAttendance[]>;
  checkInAttendance(attendanceId: number): Promise<MobileAttendance>;
  markAttendanceLeave(attendanceId: number): Promise<MobileAttendance>;
}
