<script setup lang="ts">
import {
  PhArrowRight,
  PhCheckCircle,
  PhClipboardText,
  PhClock,
  PhUserCheck,
  PhUsersThree,
} from '@phosphor-icons/vue';
import { computed, onBeforeUnmount, onMounted, ref } from 'vue';
import { useRouter } from 'vue-router';
import { useSessionStore } from '../../session';
import { courseApi, type CourseMedia } from '@newyoga/api-client';
import {
  createAuthGateway,
  createTrainerGateway,
  MobileApiError,
  type MobileAttendance,
  type MobileSchedule,
  type MobileUser,
  type TrainerClassRecord,
  type TrainerMobileStudent,
} from '@api-adapter';
import MobileBottomNav, { type MobileNavItem } from '@mobile-ui/MobileBottomNav.vue';
import type { MediaFileItem } from '@mobile-ui/MediaFilePicker.vue';
import defaultStudentAvatar from './assets/student-avatar.webp';
import trainerWelcome from './assets/trainer-welcome.webp';
import { TrainerDataView } from './features/data';
import { TrainerProfileView } from './features/profile';
import {
  TrainerCourseRecordsView,
  TrainerRecordDetailView,
  TrainerRecordFormView,
  TrainerRecordsView,
} from './features/records';
import {
  TrainerAttendanceView,
  TrainerCourseDetailView,
  TrainerScheduleView,
} from './features/schedule';
import { TrainerStudentDetailView, TrainerStudentsView } from './features/students';
import type { TrainerCourse, TrainerRecord, TrainerStudent } from './model';
import { selectableRecordCourses } from './recordWorkflow';
import { selectedCourseAfterSync } from '../api-adapter/courseDetailState';

type TrainerScreen =
  | 'home'
  | 'schedule'
  | 'course-detail'
  | 'course-records'
  | 'attendance'
  | 'students'
  | 'student-detail'
  | 'records'
  | 'record-form'
  | 'record-detail'
  | 'data'
  | 'profile';

const enableMock = false;
const hostRouter = useRouter();
const hostSession = useSessionStore();
const gatewayOptions = {
  apiBaseUrl: import.meta.env.VITE_API_BASE_URL ?? '/api',
  enableMock,
  appRole: 'trainer' as const,
};
const authGateway = createAuthGateway(gatewayOptions);
const trainerGateway = createTrainerGateway(gatewayOptions);
const screen = ref<TrainerScreen>('home');
const isBootstrapping = ref(true);
const selectedCourseId = ref(1);
const courseBackTarget = ref<TrainerScreen>('schedule');
const courseRecordsBackTarget = ref<TrainerScreen>('course-detail');
const profileSubpageOpen = ref(false);
const selectedStudentId = ref(1);
const studentBackTarget = ref<TrainerScreen>('students');
const selectedRecordId = ref(1);
const recordBackTarget = ref<TrainerScreen>('records');
const savedRecord = ref<TrainerRecord | null>(null);
const savedRecordMedia = ref<MediaFileItem[]>([]);
const trainerCourses = ref<TrainerCourse[]>([]);
const trainerStudents = ref<TrainerStudent[]>([]);
const trainerRecords = ref<TrainerRecord[]>([]);
const trainerRecordSources = ref(new Map<number, TrainerClassRecord>());
const attendances = ref<MobileAttendance[]>([]);
const attendanceSaveState = ref<'idle' | 'saving' | 'saved' | 'error'>('idle');
const trainerName = ref('教练');
const dataNotice = ref(enableMock ? '演示数据' : '正在连接后端');
const isLoadingData = ref(false);
const recordSaveState = ref<'idle' | 'saving' | 'saved' | 'error'>('idle');
const currentUser = ref<MobileUser | null>(null);
const profileSaveState = ref<'idle' | 'saving' | 'saved' | 'error'>('idle');
const passwordSaveState = ref<'idle' | 'saving' | 'saved' | 'error'>('idle');
const homeScrollOffset = ref(0);

const navItems: MobileNavItem[] = [
  { key: 'home', label: '首页' },
  { key: 'schedule', label: '课表' },
  { key: 'students', label: '学员' },
  { key: 'records', label: '记录' },
  { key: 'data', label: '数据' },
  { key: 'profile', label: '我的' },
];

const isTopLevel = computed(
  () =>
    ['home', 'schedule', 'students', 'records', 'data', 'profile'].includes(screen.value) &&
    !(screen.value === 'profile' && profileSubpageOpen.value),
);
const recordCoursesToFill = computed(() =>
  selectableRecordCourses(trainerCourses.value, trainerRecords.value),
);

function durationMinutes(schedule: MobileSchedule): number {
  const start = new Date(`2000-01-01T${schedule.startTime}`);
  const end = new Date(`2000-01-01T${schedule.endTime}`);
  return Math.max(0, (end.getTime() - start.getTime()) / 60000);
}

function toTrainerCourse(schedule: MobileSchedule): TrainerCourse {
  return {
    id: schedule.id,
    sourceId: schedule.sourceId,
    date: schedule.date,
    time: schedule.startTime.slice(0, 5),
    endTime: schedule.endTime.slice(0, 5),
    name: schedule.name,
    room: schedule.roomName,
    duration: durationMinutes(schedule),
    booked: schedule.bookingsCount,
    capacity: schedule.capacity,
    studentIds: schedule.participantIds ?? [],
    studentNames: schedule.participantNames ?? [],
    state: schedule.status === 'completed' ? '已结束' : '后台已排课',
    stateTone: schedule.status === 'published' ? 'upcoming' : 'attention',
    focus: schedule.description || '课程内容以门店后台发布信息为准',
    note: schedule.practiceReminder || '课程由门店后台统一排课。教练可查看学员名单、签到并在课后填写教学记录。',
    mediaItems: [],
    recordEligible: schedule.recordEligible ?? schedule.status === 'completed',
  };
}

function getAge(birthDate: string | null): number {
  if (!birthDate) return 0;
  const birth = new Date(`${birthDate}T00:00:00`);
  const now = new Date();
  let age = now.getFullYear() - birth.getFullYear();
  if (
    now.getMonth() < birth.getMonth() ||
    (now.getMonth() === birth.getMonth() && now.getDate() < birth.getDate())
  ) {
    age -= 1;
  }
  return Math.max(age, 0);
}

function remainingDays(expiresOn: string): number {
  const expires = new Date(`${expiresOn}T00:00:00+08:00`).getTime();
  return Math.max(0, Math.ceil((expires - Date.now()) / 86400000));
}

function toTrainerStudent(student: TrainerMobileStudent): TrainerStudent {
  const days = remainingDays(student.membershipExpiresOn);
  return {
    id: student.id,
    account: {
      id: String(student.userId),
      name: student.name,
      phone: student.phone,
      avatarUrl: student.avatarUrl || defaultStudentAvatar,
    },
    age: getAge(student.birthDate),
    goal: student.trainingGoal || '暂未填写训练目标',
    days,
    tone: !student.membershipActive ? 'red' : days <= 14 ? 'amber' : 'green',
    needsAttention: student.status !== 'active',
    gender: student.gender,
    birthDate: student.birthDate,
    membershipType: student.membershipType,
    membershipExpiresOn: student.membershipExpiresOn,
    recentAssessment: student.recentAssessment,
  };
}

function toTrainerRecord(record: TrainerClassRecord): TrainerRecord {
  const course = trainerCourses.value.find((item) => item.id === record.scheduleId);
  return {
    id: record.id,
    courseId: record.scheduleId ?? 0,
    studentId: record.studentId,
    name: `${course?.name ?? record.theme} · ${record.studentName}`,
    date: record.classDate,
    time: '',
    room: '以对应排课为准',
    students: 1,
    status: record.status === 'completed' ? '已完成' : '待填写',
    tone: record.status === 'completed' ? 'done' : 'pending',
    completion: record.completionRating === null ? undefined : `${record.completionRating} / 5`,
    performance: record.trainerNotes,
    homework: record.homework,
    dietGuidance: record.dietGuidance,
    suggestion: record.nextFocus || record.homework,
  };
}

async function loadTrainerData() {
  if (isLoadingData.value) return;
  isLoadingData.value = true;
  dataNotice.value = '正在同步';
  const activeUser = currentUser.value;
  const results = await Promise.allSettled([
    trainerGateway.fetchSchedules(),
    trainerGateway.fetchStudents(),
    trainerGateway.fetchClassRecords(),
  ]);
  let succeeded = 0;
  const [scheduleResult, studentResult, recordResult] = results;
  if (scheduleResult?.status === 'fulfilled') {
    trainerCourses.value = scheduleResult.value.map(toTrainerCourse);
    if (!enableMock) {
      trainerCourses.value = await Promise.all(trainerCourses.value.map(withFreshCourseMedia));
    }
    selectedCourseId.value = selectedCourseAfterSync(
      selectedCourseId.value,
      trainerCourses.value.map((item) => item.id),
    );
    succeeded += 1;
  }
  if (studentResult?.status === 'fulfilled') {
    trainerStudents.value = studentResult.value.map(toTrainerStudent);
    if (trainerStudents.value[0]) selectedStudentId.value = trainerStudents.value[0].id;
    succeeded += 1;
  }
  if (recordResult?.status === 'fulfilled') {
    trainerRecordSources.value = new Map(recordResult.value.map((item) => [item.id, item]));
    trainerRecords.value = recordResult.value.map(toTrainerRecord);
    if (trainerRecords.value[0]) selectedRecordId.value = trainerRecords.value[0].id;
    succeeded += 1;
  }
  dataNotice.value = enableMock
    ? '演示数据'
    : succeeded === results.length
      ? '数据已同步'
      : succeeded > 0
        ? `已同步 ${succeeded}/${results.length} 个数据模块`
        : '后端数据同步失败';
  if (
    !enableMock &&
    activeUser &&
    currentUser.value &&
    activeUser.id !== currentUser.value.id
  ) {
    resetTrainerSessionState();
    void hostRouter.replace('/login');
    isLoadingData.value = false;
    return;
  }
  isLoadingData.value = false;
}

function resetTrainerSessionState() {
  trainerCourses.value = [];
  trainerStudents.value = [];
  trainerRecords.value = [];
  trainerRecordSources.value = new Map();
  attendances.value = [];
  currentUser.value = null;
  trainerName.value = '教练';
  dataNotice.value = enableMock ? '演示数据' : '正在连接后端';
}

function navigate(target: TrainerScreen) {
  if (target !== 'profile') profileSubpageOpen.value = false;
  screen.value = target;
}

function updateHomeParallax(event: globalThis.Event) {
  const target = event.currentTarget as InstanceType<typeof globalThis.HTMLElement>;
  homeScrollOffset.value = Math.min(target.scrollTop * 0.34, 88);
}

function selectNav(key: string) {
  navigate(key as TrainerScreen);
}

function mediaItemsFor(course: TrainerCourse, media: CourseMedia[]) {
  return media.map((item) => ({
    src: item.access_url,
    alt: item.original_filename || `${course.name}课程媒体`,
    caption: item.original_filename,
    kind: item.media_type,
  }));
}

async function withFreshCourseMedia(course: TrainerCourse): Promise<TrainerCourse> {
  if (enableMock || !course.sourceId) return course;
  try {
    const response = await courseApi.media(course.sourceId);
    return { ...course, mediaItems: mediaItemsFor(course, response.data) };
  } catch {
    return course;
  }
}

async function refreshCourseMedia(id: number) {
  const index = trainerCourses.value.findIndex((course) => course.id === id);
  const course = trainerCourses.value[index];
  if (!course) return;
  const refreshed = await withFreshCourseMedia(course);
  if (refreshed !== course) trainerCourses.value.splice(index, 1, refreshed);
}

async function openCourse(id: number, from: TrainerScreen = 'schedule') {
  selectedCourseId.value = id;
  courseBackTarget.value = from;
  navigate('course-detail');
  void refreshCourseMedia(id);
  try {
    attendances.value = await trainerGateway.fetchAttendances(id);
  } catch {
    attendances.value = [];
  }
}

async function openAttendance() {
  screen.value = 'attendance';
  attendanceSaveState.value = 'idle';
  try {
    await trainerGateway.autoCreateAttendances(selectedCourseId.value);
    attendances.value = await trainerGateway.fetchAttendances(selectedCourseId.value);
  } catch (error) {
    dataNotice.value = error instanceof MobileApiError ? error.message : '考勤名单加载失败';
  }
}

async function saveAttendances(
  changes: Array<{ attendanceId: number; state: 'present' | 'absent' | 'leave' }>,
) {
  attendanceSaveState.value = 'saving';
  try {
    const updated = await Promise.all(
      changes.map((change) => {
        if (change.state === 'leave') {
          return trainerGateway.markAttendanceLeave(change.attendanceId);
        }
        if (change.state === 'present') {
          return trainerGateway.checkInAttendance(change.attendanceId);
        }
        const existing = attendances.value.find((item) => item.id === change.attendanceId);
        if (existing?.status === 'absent') return Promise.resolve(existing);
        throw new MobileApiError('当前后端不支持把已签到学员改回缺勤', 409);
      }),
    );
    const byId = new Map(updated.map((item) => [item.id, item]));
    attendances.value = attendances.value.map((item) => byId.get(item.id) ?? item);
    attendanceSaveState.value = 'saved';
  } catch {
    attendanceSaveState.value = 'error';
  }
}

async function updateAccountProfile(input: { name: string; avatarUrl: string | null }) {
  profileSaveState.value = 'saving';
  try {
    currentUser.value = await authGateway.updateProfile(input);
    trainerName.value = currentUser.value.name;
    profileSaveState.value = 'saved';
  } catch {
    profileSaveState.value = 'error';
  }
}

async function changeAccountPassword(input: { currentPassword: string; newPassword: string }) {
  passwordSaveState.value = 'saving';
  try {
    await authGateway.changePassword(input.currentPassword, input.newPassword);
    passwordSaveState.value = 'saved';
  } catch {
    passwordSaveState.value = 'error';
  }
}

function openStudent(id: number, from: TrainerScreen) {
  selectedStudentId.value = id;
  studentBackTarget.value = from;
  navigate('student-detail');
}

function openRecord(record: TrainerRecord, from: TrainerScreen = 'records') {
  selectedRecordId.value = record.id;
  recordBackTarget.value = from;
  recordSaveState.value = 'idle';
  const source = trainerRecordSources.value.get(record.id);
  savedRecordMedia.value =
    source?.media.map((item) => ({
      id: String(item.id),
      name: item.caption || `${item.type === 'video' ? '课堂视频' : '课堂图片'} ${item.id}`,
      kind: item.type,
      src: item.url,
    })) ?? [];
  navigate(record.tone === 'pending' ? 'record-form' : 'record-detail');
}

function openCourseRecords(from: TrainerScreen = 'course-detail') {
  courseRecordsBackTarget.value = from;
  navigate('course-records');
}

function openCourseRecordsFromList(courseId: number) {
  selectedCourseId.value = courseId;
  openCourseRecords('records');
}

async function openCourseMemberRecord(memberId: number) {
  const record = trainerRecords.value.find(
    (item) =>
      item.courseId === selectedCourseId.value && item.studentId === memberId,
  );
  if (record) {
    openRecord(record, 'course-records');
    return;
  }
  const course = trainerCourses.value.find((item) => item.id === selectedCourseId.value);
  if (!course) {
    dataNotice.value = '未找到本节课程';
    return;
  }

  try {
    const created = await trainerGateway.createClassRecordForMember(
      selectedCourseId.value,
      memberId,
      course.name,
    );
    trainerRecordSources.value.set(created.id, created);
    const createdRecord = toTrainerRecord(created);
    trainerRecords.value = [createdRecord, ...trainerRecords.value];
    openRecord(createdRecord, 'course-records');
  } catch (error) {
    dataNotice.value = error instanceof MobileApiError ? error.message : '课后记录创建失败';
  }
}

function openProfileRecord(id: number) {
  const record = trainerRecords.value.find((item) => item.id === id);
  if (record) openRecord(record, 'profile');
}

async function saveRecord(record: TrainerRecord, media: MediaFileItem[]) {
  recordSaveState.value = 'saving';
  const source = trainerRecordSources.value.get(record.id);
  if (!source) {
    recordSaveState.value = 'error';
    dataNotice.value = '未找到对应的课堂记录';
    return;
  }
  try {
    let updated = await trainerGateway.updateClassRecord(record.id, {
      theme: record.theme ?? source.theme,
      trainerNotes: record.performance ?? '',
      homework: record.homework ?? '',
      dietGuidance: record.dietGuidance ?? '',
      completionRating: record.completionRating ?? null,
      improvementTags: record.improvementTags ?? [],
      nextFocus: record.nextFocus ?? record.suggestion ?? '',
    });
    const retainedMediaIds = new Set(
      media.filter((item) => item.file === undefined).map((item) => Number(item.id)),
    );
    await Promise.all(
      source.media
        .filter((item) => !retainedMediaIds.has(item.id))
        .map((item) => trainerGateway.deleteClassMedia(record.id, item.id)),
    );
    for (const [index, item] of media.entries()) {
      if (!item.file) continue;
      const uploaded = await trainerGateway.uploadClassMediaFile(item.file, item.kind);
      await trainerGateway.createClassMedia(record.id, {
        type: item.kind,
        fileUrl: uploaded.fileUrl,
        thumbnailUrl: uploaded.thumbnailUrl,
        caption: item.name,
        sortOrder: index,
      });
    }
    updated = await trainerGateway.completeClassRecord(record.id);
    trainerRecordSources.value.set(updated.id, updated);
    const mapped = toTrainerRecord(updated);
    trainerRecords.value = trainerRecords.value.map((item) =>
      item.id === mapped.id ? mapped : item,
    );
    savedRecord.value = mapped;
    recordSaveState.value = 'saved';
    dataNotice.value = '教学记录和课堂媒体已保存';
  } catch (error) {
    recordSaveState.value = 'error';
    dataNotice.value = error instanceof MobileApiError ? error.message : '教学记录保存失败';
    return;
  }
  savedRecordMedia.value = media;
  selectedRecordId.value = record.id;
  navigate('record-detail');
}

async function logout() {
  try {
    await hostSession.logout();
  } finally {
    resetTrainerSessionState();
    await hostRouter.replace('/login?from=logout');
  }
}

const headerNotice = computed(() => {
  if (isLoadingData.value) return '正在同步后端数据…';
  if (enableMock) return '演示数据';
  if (dataNotice.value === '数据已同步') {
    const storeId = currentUser.value?.storeId;
    return storeId ? `数据范围：门店 #${storeId}` : '数据已同步';
  }
  return dataNotice.value;
});

let liveSyncTimer = 0;
const liveSync = () => {
  if (document.visibilityState !== 'visible' || !isTopLevel.value) return;
  void loadTrainerData();
};

onMounted(async () => {
  try {
    const session = await authGateway.restore('trainer');
    if (!session) {
      await hostRouter.replace('/login');
      return;
    }
    currentUser.value = session.user;
    trainerName.value = session.user.name;
    screen.value = 'home';
    await loadTrainerData();
    window.addEventListener('focus', liveSync);
    document.addEventListener('visibilitychange', liveSync);
    liveSyncTimer = window.setInterval(liveSync, 15_000);
    isBootstrapping.value = false;
  } catch {
    resetTrainerSessionState();
    await hostRouter.replace('/login');
  }
});
onBeforeUnmount(() => {
  window.removeEventListener('focus', liveSync);
  document.removeEventListener('visibilitychange', liveSync);
  window.clearInterval(liveSyncTimer);
});
</script>

<template>
  <main class="prototype-stage legacy-mobile">
    <section class="mobile-prototype" aria-label="瑜悦练教练移动端">
      <div v-if="isBootstrapping" class="screen" aria-label="正在加载" />
      <div v-else class="screen">
        <template v-if="screen === 'home'">
          <div
            class="app-scroll home-screen trainer-home"
            :style="{ '--home-scroll-offset': `${homeScrollOffset}px` }"
            @scroll.passive="updateHomeParallax"
          >
            <header class="simple-title">训练师工作台</header>
            <p class="pending-inline-note">{{ headerNotice }}</p>
            <section class="welcome-panel trainer-welcome-panel">
              <p>上午好，{{ trainerName }}</p>
              <span>今天的工作围绕签到与课后记录展开</span>
              <img :src="trainerWelcome" alt="瑜伽垫与训练辅具线稿" />
            </section>
            <section class="trainer-task-section">
              <div class="home-section-heading">
                <div><small>正在进行</small><strong>上课签到</strong></div>
                <span>优先处理</span>
              </div>
              <article class="trainer-current-course">
                <div class="task-time">
                  <strong>{{ trainerCourses[0]?.time ?? '—' }}</strong
                  ><span>今日排课</span>
                </div>
                <div class="task-course-copy">
                  <strong>{{ trainerCourses[0]?.name ?? '暂无待上课程' }}</strong>
                  <small>
                    <PhClock :size="13" />{{ trainerCourses[0]?.duration ?? 0 }}分钟 ·
                    {{ trainerCourses[0]?.room ?? '—' }}
                  </small>
                  <small>
                    <PhUsersThree :size="13" />{{ trainerCourses[0]?.booked ?? 0 }}位学员
                  </small>
                </div>
              </article>
              <button class="task-primary-button" type="button" @click="openAttendance">
                <PhUserCheck :size="18" />进入点名并记录缺勤<PhArrowRight :size="17" />
              </button>
            </section>
            <section class="trainer-task-section is-record-task">
              <div class="home-section-heading">
                <div><small>课后待办</small><strong>教学记录</strong></div>
                <span
                  >{{
                    trainerRecords.filter((item) => item.tone === 'pending').length +
                    recordCoursesToFill.length
                  }}条待写</span
                >
              </div>
              <article class="record-reminder-row">
                <PhCheckCircle :size="22" weight="fill" />
                <div>
                  <strong>{{ trainerRecords[0]?.name ?? '暂无待写记录' }}</strong>
                  <span
                    >{{ trainerRecords[0]?.date ?? '—' }} ·
                    {{ trainerRecords[0]?.status ?? '—' }}</span
                  >
                </div>
              </article>
              <button class="task-secondary-button" type="button" @click="navigate('records')">
                <PhClipboardText :size="18" />填写课后记录<PhArrowRight :size="17" />
              </button>
            </section>
            <div class="home-actions trainer-secondary-actions">
              <button type="button" @click="navigate('schedule')">
                <strong>完整课表</strong><span>查看后台分配的全部课程</span>
              </button>
              <button type="button" @click="navigate('students')">
                <strong>学员档案</strong><span>查看评估、规划与训练记录</span>
              </button>
            </div>
          </div>
        </template>
        <TrainerScheduleView
          v-else-if="screen === 'schedule'"
          :courses="trainerCourses"
          @back="navigate('home')"
          @open="openCourse"
        />
        <TrainerCourseDetailView
          v-else-if="screen === 'course-detail'"
          :course-id="selectedCourseId"
          :courses="trainerCourses"
          :students="trainerStudents"
          :attendances="attendances"
          @back="navigate(courseBackTarget)"
          @attendance="openAttendance"
          @record="openCourseRecords()"
          @student="openStudent($event, 'course-detail')"
        />
        <TrainerCourseRecordsView
          v-else-if="screen === 'course-records'"
          :course-id="selectedCourseId"
          :courses="trainerCourses"
          :records="trainerRecords"
          @back="navigate(courseRecordsBackTarget)"
          @open="openRecord($event, 'course-records')"
          @create="openCourseMemberRecord"
        />
        <TrainerAttendanceView
          v-else-if="screen === 'attendance'"
          :course="trainerCourses.find((item) => item.id === selectedCourseId) ?? null"
          :students="trainerStudents"
          :attendances="attendances"
          :start-pending="attendanceSaveState !== 'saved'"
          :save-state="attendanceSaveState"
          @back="navigate('home')"
          @save="saveAttendances"
        />
        <TrainerStudentsView
          v-else-if="screen === 'students'"
          :students="trainerStudents"
          @back="navigate('home')"
          @open="openStudent($event, 'students')"
        />
        <TrainerStudentDetailView
          v-else-if="screen === 'student-detail'"
          :student-id="selectedStudentId"
          :students="trainerStudents"
          :records="trainerRecords"
          @back="navigate(studentBackTarget)"
          @open-record="openRecord($event, 'student-detail')"
        />
        <TrainerRecordsView
          v-else-if="screen === 'records'"
          :records="trainerRecords"
          :selectable-courses="recordCoursesToFill"
          @back="navigate('home')"
          @open="openRecord"
          @create="openCourseRecordsFromList"
        />
        <TrainerRecordFormView
          v-else-if="screen === 'record-form'"
          :record-id="selectedRecordId"
          :records="trainerRecords"
          :media="savedRecordMedia"
          :save-state="recordSaveState"
          @back="navigate(recordBackTarget)"
          @save="saveRecord"
          @update:media="savedRecordMedia = $event"
        />
        <TrainerRecordDetailView
          v-else-if="screen === 'record-detail'"
          :record-id="selectedRecordId"
          :records="trainerRecords"
          :saved-record="savedRecord"
          :media="savedRecordMedia"
          :editable="trainerRecordSources.has(selectedRecordId)"
          @back="navigate(recordBackTarget)"
          @edit="navigate('record-form')"
        />
        <TrainerDataView
          v-else-if="screen === 'data'"
          :courses="trainerCourses"
          :records="trainerRecords"
          :student-count="trainerStudents.length"
          :attendances="attendances"
          @back="navigate('home')"
        />
        <TrainerProfileView
          v-else-if="screen === 'profile'"
          :user="currentUser"
          :courses="trainerCourses"
          :records="trainerRecords"
          :student-count="trainerStudents.length"
          :profile-save-state="profileSaveState"
          :password-save-state="passwordSaveState"
          :using-real-api="!enableMock && currentUser !== null"
          @back="navigate('home')"
          @update-profile="updateAccountProfile"
          @change-password="changeAccountPassword"
          @open-course="openCourse($event, 'profile')"
          @open-record="openProfileRecord"
          @subpage-change="profileSubpageOpen = $event"
          @logout="logout"
        />
        <MobileBottomNav v-if="isTopLevel" :items="navItems" :active="screen" @select="selectNav" />
      </div>
    </section>
  </main>
</template>
