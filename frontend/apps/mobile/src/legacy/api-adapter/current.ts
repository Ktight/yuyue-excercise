import {
  authApi,
  courseApi,
  peopleApi,
  recordApi,
  type Course,
  type Member,
  type TrainingPlan,
  type TrainingRecord,
} from '@newyoga/api-client';
import { MobileApiError } from './errors';
import type {
  MobileSchedule,
  StudentClassRecordDetail,
  StudentMobileGateway,
  StudentTrainingPlan,
  TrainerClassRecord,
  TrainerClassRecordUpdate,
  TrainerMobileGateway,
  TrainerMobileStudent,
} from './mobile.types';
import type { AuthSession, MobileAppRole, MobileAuthGateway, MobileUser } from './auth.types';

const uuidByNumericId = new Map<number, string>();
const numericIdByUuid = new Map<string, number>();

function numericId(uuid: string): number {
  const existing = numericIdByUuid.get(uuid);
  if (existing) return existing;
  let value = 2166136261;
  for (const char of uuid) value = Math.imul(value ^ char.charCodeAt(0), 16777619);
  value = Math.abs(value | 0) || 1;
  while (uuidByNumericId.has(value) && uuidByNumericId.get(value) !== uuid) value += 1;
  numericIdByUuid.set(uuid, value);
  uuidByNumericId.set(value, uuid);
  return value;
}

function uuidFor(id: number): string {
  const uuid = uuidByNumericId.get(id);
  if (!uuid) throw new MobileApiError('记录不存在', 404);
  return uuid;
}

async function currentMobileUser(role: MobileAppRole): Promise<MobileUser> {
  const identity = (await authApi.session()).data;
  const profileId = role === 'student' ? identity.member_profile_id : identity.coach_profile_id;
  if (!profileId) throw new MobileApiError('当前账号没有对应档案', 403);
  const profile = role === 'student' ? (await peopleApi.member(profileId)).data : (await peopleApi.coach(profileId)).data;
  return {
    id: numericId(identity.account.id), phone: identity.account.login, name: profile.name,
    role, avatarUrl: profile.avatar || null, companyId: null, storeId: null, isActive: profile.status === 'active',
  };
}

function sessionFor(user: MobileUser): AuthSession {
  return { accessToken: '', refreshToken: '', expiresIn: 0, refreshExpiresIn: 0, user };
}

export function createCurrentAuthGateway(): MobileAuthGateway {
  return {
    async login(phone, password, expectedRole) {
      await authApi.login(phone, password);
      return sessionFor(await currentMobileUser(expectedRole));
    },
    async restore(expectedRole) {
      try { return sessionFor(await currentMobileUser(expectedRole)); } catch { return null; }
    },
    async getCurrentUser(expectedRole) { return currentMobileUser(expectedRole); },
    async updateProfile() { throw new MobileApiError('功能暂未开放', 501); },
    async changePassword(currentPassword, newPassword) { await authApi.changePassword(currentPassword, newPassword); },
    async logout() { await authApi.logout(); },
  };
}

function datePart(value: string): string {
  return new Intl.DateTimeFormat('en-CA', {
    timeZone: 'Asia/Shanghai', year: 'numeric', month: '2-digit', day: '2-digit',
  }).format(new Date(value));
}

function timePart(value: string): string {
  return new Intl.DateTimeFormat('en-GB', {
    timeZone: 'Asia/Shanghai', hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: false,
  }).format(new Date(value));
}

function scheduleFromCourse(course: Course): MobileSchedule {
  return {
    id: numericId(course.id),
    date: datePart(course.starts_at),
    startTime: timePart(course.starts_at),
    endTime: timePart(course.ends_at),
    name: '私教课程',
    trainerName: '课程教练',
    roomName: '已安排场馆',
    capacity: 1,
    bookingsCount: course.schedule_status === 'cancelled' ? 0 : 1,
    remainingCapacity: 0,
    status: course.schedule_status === 'cancelled' ? 'cancelled' : course.display_status === 'completed' ? 'completed' : 'published',
  };
}

function studentRecord(record: TrainingRecord, index = 0): StudentClassRecordDetail {
  return {
    id: numericId(record.id),
    classDate: datePart(record.starts_at),
    theme: record.action_teaching || '本节训练记录',
    trainerName: '课程教练',
    sessionNumber: index + 1,
    completionRating: null,
    improvementTags: [],
    homework: record.follow_up_advice,
    hasFeedback: false,
    trainerNotes: [record.exercise_rationale, record.completion_notes, record.diet_guidance].filter(Boolean).join('\n'),
    nextFocus: record.follow_up_advice,
    poses: [],
    media: record.media.map((item) => ({
      id: numericId(item.id), type: item.media_type, url: item.access_url,
      thumbnailUrl: item.access_url, caption: item.original_filename,
    })),
  };
}

function trainerRecord(record: TrainingRecord): TrainerClassRecord {
  return {
    id: numericId(record.id),
    scheduleId: numericId(record.course_id),
    studentId: numericId(record.member_id),
    studentName: '会员',
    classDate: datePart(record.starts_at),
    theme: record.action_teaching || '本节训练记录',
    trainerNotes: [record.exercise_rationale, record.completion_notes, record.diet_guidance].filter(Boolean).join('\n'),
    homework: record.follow_up_advice,
    completionRating: null,
    improvementTags: [],
    nextFocus: record.follow_up_advice,
    status: 'completed',
    media: record.media.map((item) => ({
      id: numericId(item.id), type: item.media_type, url: item.access_url,
      thumbnailUrl: item.access_url, caption: item.original_filename,
    })),
  };
}

async function studentContext() {
  const identity = (await authApi.session()).data;
  if (!identity.member_profile_id) throw new MobileApiError('会员档案不存在', 403);
  const [memberResult, coursesResult, recordsResult, planResult] = await Promise.allSettled([
    peopleApi.member(identity.member_profile_id), courseApi.list(), recordApi.list(), peopleApi.plan(identity.member_profile_id),
  ]);
  if (memberResult.status !== 'fulfilled') throw new MobileApiError('会员档案读取失败', 500);
  return {
    identity,
    member: memberResult.value.data,
    courses: coursesResult.status === 'fulfilled' ? coursesResult.value.data : [],
    records: recordsResult.status === 'fulfilled' ? recordsResult.value.data : [],
    plan: planResult.status === 'fulfilled' ? planResult.value.data : null,
  };
}

function planFromCurrent(plan: TrainingPlan, completed: number): StudentTrainingPlan {
  return {
    id: numericId(plan.id), title: '当前训练规划', trainerName: '当前教练', status: 'active',
    startDate: datePart(plan.created_at), endDate: datePart(plan.updated_at),
    completedSessionsCount: completed, progressPercentage: 0,
    goalDescription: plan.content, focusTags: [],
  };
}

function singleFlight<T>(loader: () => Promise<T>): () => Promise<T> {
  let inFlight: Promise<T> | null = null;

  return () => {
    if (inFlight) return inFlight;

    const request = loader();
    inFlight = request;
    const clear = () => {
      if (inFlight === request) inFlight = null;
    };
    void request.then(clear, clear);
    return request;
  };
}

export function createCurrentStudentGateway(): StudentMobileGateway {
  const loadContext = singleFlight(studentContext);

  return {
    async fetchHome() {
      const data = await loadContext();
      const schedules = data.courses.map(scheduleFromCourse);
      const completed = data.courses.filter((item) => item.display_status === 'completed').length;
      return {
        generatedAt: new Date().toISOString(), studentName: data.member.name,
        nextClass: schedules.find((_, index) => ['upcoming', 'in_progress'].includes(data.courses[index]?.display_status ?? '')) ?? null,
        completedSessions: completed,
        attendanceRate: data.courses.length ? Math.round((completed / data.courses.length) * 100) : 0,
        currentStreakDays: 0, activePlanCount: data.plan ? 1 : 0,
      };
    },
    async fetchProfile() {
      const data = await loadContext();
      return {
        name: data.member.name, phone: data.member.contact, avatarUrl: data.member.avatar || null,
        storeName: '', trainerName: data.member.current_coach_id ? '当前教练' : '',
        joinedAt: '', trainingGoals: data.member.training_goal ? [data.member.training_goal] : [], membership: null,
      };
    },
    async fetchSchedules() { return (await loadContext()).courses.map(scheduleFromCourse); },
    async fetchBookings() {
      return (await loadContext()).courses.filter((item) => item.schedule_status !== 'cancelled').map((course) => {
        const schedule = scheduleFromCourse(course);
        return { id: schedule.id, scheduleId: schedule.id, status: 'booked' as const, schedule };
      });
    },
    async bookSchedule() { throw new MobileApiError('功能暂未开放', 501); },
    async cancelBooking() { throw new MobileApiError('功能暂未开放', 501); },
    async fetchClassRecords() { return (await loadContext()).records.map(studentRecord); },
    async fetchClassRecord(recordId) {
      const records = (await loadContext()).records;
      const record = records.find((item) => numericId(item.id) === recordId);
      if (!record) throw new MobileApiError('课堂记录不存在', 404);
      return studentRecord(record, records.indexOf(record));
    },
    async fetchTrainingPlans() {
      const data = await loadContext();
      return data.plan ? [planFromCurrent(data.plan, data.records.length)] : [];
    },
    async fetchAttendances() { return []; },
    async checkInAttendance() { throw new MobileApiError('功能暂未开放', 501); },
    async fetchClassRecordFeedback() { return null; },
    async createClassRecordFeedback() { throw new MobileApiError('功能暂未开放', 501); },
  };
}

async function trainerContext() {
  const [coursesResult, membersResult, recordsResult] = await Promise.all([courseApi.list(), peopleApi.members(), recordApi.list()]);
  return { courses: coursesResult.data, members: membersResult.data, records: recordsResult.data };
}

function memberFromCurrent(member: Member): TrainerMobileStudent {
  return {
    id: numericId(member.id), userId: member.account_id ? numericId(member.account_id) : numericId(member.id),
    name: member.name, phone: member.contact, avatarUrl: member.avatar || null,
    gender: 'female', birthDate: null, trainingGoal: member.training_goal,
    membershipType: '私教会员', membershipExpiresOn: '', membershipActive: member.status === 'active',
    status: member.status, recentAssessment: null,
  };
}

export function createCurrentTrainerGateway(): TrainerMobileGateway {
  const loadContext = singleFlight(trainerContext);

  return {
    async fetchSchedules() { return (await loadContext()).courses.map(scheduleFromCourse); },
    async fetchStudents() { return (await loadContext()).members.map(memberFromCurrent); },
    async fetchClassRecords() { return (await loadContext()).records.map(trainerRecord); },
    async createClassRecordsForSchedule(scheduleId, theme) {
      const courseId = uuidFor(scheduleId);
      try { return [trainerRecord((await recordApi.forCourse(courseId)).data)]; } catch {
        return [trainerRecord((await recordApi.create(courseId, { action_teaching: theme })).data)];
      }
    },
    async updateClassRecord(recordId, input: TrainerClassRecordUpdate) {
      const updated = await recordApi.update(uuidFor(recordId), {
        action_teaching: input.theme, completion_notes: input.trainerNotes,
        follow_up_advice: input.nextFocus || input.homework,
      });
      return trainerRecord(updated.data);
    },
    async completeClassRecord(recordId) { return trainerRecord((await recordApi.get(uuidFor(recordId))).data); },
    async uploadClassMediaFile() { throw new MobileApiError('功能暂未开放', 501); },
    async createClassMedia() { throw new MobileApiError('功能暂未开放', 501); },
    async deleteClassMedia() { throw new MobileApiError('功能暂未开放', 501); },
    async autoCreateAttendances() { throw new MobileApiError('功能暂未开放', 501); },
    async fetchAttendances() { return []; },
    async checkInAttendance() { throw new MobileApiError('功能暂未开放', 501); },
    async markAttendanceLeave() { throw new MobileApiError('功能暂未开放', 501); },
  };
}
