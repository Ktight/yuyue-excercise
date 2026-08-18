import {
  ApiError,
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
import { courseParticipants } from './courseDetailState';

const uuidByNumericId = new Map<number, string>();
const numericIdByUuid = new Map<string, number>();

async function mobileRequest<T>(request: () => Promise<T>): Promise<T> {
  try {
    return await request();
  } catch (error) {
    if (error instanceof ApiError) throw new MobileApiError(error.message, error.status);
    throw error;
  }
}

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

export function createCurrentAuthGateway(role: MobileAppRole): MobileAuthGateway {
  return {
    async login(phone, password, expectedRole) {
      await authApi.login(phone, password);
      return sessionFor(await currentMobileUser(expectedRole));
    },
    async restore(expectedRole) {
      try { return sessionFor(await currentMobileUser(expectedRole)); } catch { return null; }
    },
    async getCurrentUser(expectedRole) { return currentMobileUser(expectedRole); },
    async updateProfile(input) {
      const identity = (await authApi.session()).data;
      const profileId = role === 'student' ? identity.member_profile_id : identity.coach_profile_id;
      if (!profileId) throw new MobileApiError('当前账号没有对应档案', 403);
      if (role === 'student') await mobileRequest(() => peopleApi.updateMember(profileId, { name: input.name }));
      else await mobileRequest(() => peopleApi.updateCoach(profileId, { name: input.name }));
      const user = await currentMobileUser(role);
      return { ...user, avatarUrl: input.avatarUrl ?? user.avatarUrl };
    },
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

function scheduleFromCourse(
  course: Course,
  coachName = course.coach_name,
  roomName = course.venue_name,
): MobileSchedule {
  const participants = courseParticipants(course, numericId);
  return {
    id: numericId(course.id),
    sourceId: course.id,
    date: datePart(course.starts_at),
    startTime: timePart(course.starts_at),
    endTime: timePart(course.ends_at),
    name: course.title,
    description: course.description,
    practiceReminder: course.practice_reminder,
    trainerName: coachName,
    roomName,
    capacity: participants.capacity,
    bookingsCount: participants.booked,
    remainingCapacity: 0,
    participantIds: participants.ids,
    participantNames: participants.names,
    status: course.schedule_status === 'cancelled' ? 'cancelled' : course.display_status === 'finished' ? 'completed' : 'published',
    recordEligible:
      course.schedule_status !== 'cancelled' &&
      ['in_progress', 'finished'].includes(course.display_status),
  };
}

function studentRecord(record: TrainingRecord, index = 0): StudentClassRecordDetail {
  return {
    id: numericId(record.id),
    courseId: numericId(record.course_id),
    classDate: datePart(record.starts_at),
    theme: record.action_teaching || '本节训练记录',
    trainerName: record.coach_name,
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
  const hasDetails = Boolean(
    record.exercise_rationale || record.diet_guidance || record.completion_notes
    || record.follow_up_advice || record.media.length,
  );
  return {
    id: numericId(record.id),
    scheduleId: numericId(record.course_id),
    studentId: numericId(record.member_id),
    studentName: record.member_name,
    classDate: datePart(record.starts_at),
    theme: record.action_teaching || '本节训练记录',
    trainerNotes: record.completion_notes,
    homework: record.exercise_rationale,
    dietGuidance: record.diet_guidance,
    completionRating: null,
    improvementTags: [],
    nextFocus: record.follow_up_advice,
    status: hasDetails ? 'completed' : 'draft',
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
    peopleApi.member(identity.member_profile_id), courseApi.all(), recordApi.all(), peopleApi.plan(identity.member_profile_id),
  ]);
  if (memberResult.status !== 'fulfilled') throw new MobileApiError('会员档案读取失败', 500);
  const courses = coursesResult.status === 'fulfilled' ? coursesResult.value : [];
  return {
    identity,
    member: memberResult.value.data,
    courses,
    records: recordsResult.status === 'fulfilled' ? recordsResult.value : [],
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
      const schedules = data.courses.map((course) => scheduleFromCourse(course));
      const completed = data.courses.filter((item) => item.display_status === 'finished').length;
      return {
        generatedAt: new Date().toISOString(), studentName: data.member.name,
        nextClass: schedules.find((_, index) => ['scheduled', 'in_progress'].includes(data.courses[index]?.display_status ?? '')) ?? null,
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
    async fetchSchedules() {
      const data = await loadContext();
      return data.courses.map((course) => scheduleFromCourse(course));
    },
    async fetchBookings() {
      const data = await loadContext();
      return data.courses.filter((item) => item.schedule_status !== 'cancelled').map((course) => {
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
  const [coursesResult, membersResult, recordsResult] = await Promise.all([courseApi.all(), peopleApi.allMembers(), recordApi.all()]);
  return { courses: coursesResult, members: membersResult, records: recordsResult };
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
  const pendingUploads = new Map<string, File>();
  let nextPendingUpload = 1;

  return {
    async fetchSchedules() {
      const data = await loadContext();
      return data.courses.map((course) => scheduleFromCourse(course));
    },
    async fetchStudents() { return (await loadContext()).members.map(memberFromCurrent); },
    async fetchClassRecords() { return (await loadContext()).records.map(trainerRecord); },
    async createClassRecordForMember(scheduleId, memberId, theme) {
      const courseId = uuidFor(scheduleId);
      try {
        return trainerRecord(
          (await recordApi.forCourseMember(courseId, uuidFor(memberId))).data,
        );
      } catch (error) {
        if (!(error instanceof ApiError) || error.status !== 404) {
          if (error instanceof ApiError) throw new MobileApiError(error.message, error.status);
          throw error;
        }
        const created = await mobileRequest(() =>
          recordApi.createForMember(courseId, uuidFor(memberId), {
            action_teaching: theme,
          }),
        );
        return trainerRecord(created.data);
      }
    },
    async updateClassRecord(recordId, input: TrainerClassRecordUpdate) {
      const updated = await mobileRequest(() => recordApi.update(uuidFor(recordId), {
        action_teaching: input.theme, completion_notes: input.trainerNotes,
        exercise_rationale: input.homework, diet_guidance: input.dietGuidance,
        follow_up_advice: input.nextFocus,
      }));
      return trainerRecord(updated.data);
    },
    async completeClassRecord(recordId) { return trainerRecord((await recordApi.get(uuidFor(recordId))).data); },
    async uploadClassMediaFile(file) {
      const token = `pending-upload:${nextPendingUpload++}`;
      pendingUploads.set(token, file);
      return { fileUrl: token, thumbnailUrl: token };
    },
    async createClassMedia(recordId, input) {
      const file = pendingUploads.get(input.fileUrl);
      if (!file) throw new MobileApiError('待上传文件不存在', 400);
      try {
        const item = (await mobileRequest(() => recordApi.uploadMedia(uuidFor(recordId), file))).data;
        return {
          id: numericId(item.id), type: item.media_type, url: item.access_url,
          thumbnailUrl: item.access_url, caption: item.original_filename,
        };
      } finally {
        pendingUploads.delete(input.fileUrl);
      }
    },
    async deleteClassMedia(recordId, mediaId) {
      await mobileRequest(() => recordApi.deleteMedia(uuidFor(recordId), uuidFor(mediaId)));
    },
    async autoCreateAttendances() { throw new MobileApiError('功能暂未开放', 501); },
    async fetchAttendances() { return []; },
    async checkInAttendance() { throw new MobileApiError('功能暂未开放', 501); },
    async markAttendanceLeave() { throw new MobileApiError('功能暂未开放', 501); },
  };
}
