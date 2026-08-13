<script setup lang="ts">
import { PhCalendarBlank, PhCaretRight, PhCheck } from '@phosphor-icons/vue';
import { computed, onMounted, ref } from 'vue';
import { useRouter } from 'vue-router';
import { useSessionStore } from '../../session';
import {
  createAuthGateway,
  createStudentGateway,
  MobileApiError,
  type MobileAttendance,
  type StudentMobileHome,
  type StudentMobileProfile,
  type StudentClassRecord,
  type StudentClassRecordDetail,
  type StudentFeedback,
  type StudentFeedbackCreate,
  type StudentTrainingPlan,
  type MobileUser,
} from '@api-adapter';
import MobileBottomNav, { type MobileNavItem } from '@mobile-ui/MobileBottomNav.vue';
import studentWelcome from './assets/student-welcome-v2.webp';
import { CourseDetailView } from './features/courses';
import { StudentDataView } from './features/data';
import { StudentProfileView } from './features/profile';
import { OfficialClassRecordDetailView, TrainingRecordsView } from './features/records';
import { ScheduleView } from './features/schedule';
import type { StudentCourse, TrainingRecord } from './model';

type StudentScreen =
  | 'home'
  | 'course-detail'
  | 'schedule'
  | 'records'
  | 'official-record-detail'
  | 'data'
  | 'profile';

const enableMock = false;
const hostRouter = useRouter();
const hostSession = useSessionStore();
const gatewayOptions = {
  apiBaseUrl: import.meta.env.VITE_API_BASE_URL ?? '/api',
  enableMock,
  appRole: 'student' as const,
};
const authGateway = createAuthGateway(gatewayOptions);
const studentGateway = createStudentGateway(gatewayOptions);
const screen = ref<StudentScreen>('home');
const isBootstrapping = ref(true);
const selectedCourseId = ref(1);
const courseBackTarget = ref<StudentScreen>('schedule');
const profileSubpageOpen = ref(false);
const courses = ref<StudentCourse[]>([]);
const bookedCourseIds = ref<number[]>([]);
const bookingIds = ref(new Map<number, number>());
const home = ref<StudentMobileHome | null>(null);
const profile = ref<StudentMobileProfile | null>(null);
const plans = ref<StudentTrainingPlan[]>([]);
const officialRecords = ref<StudentClassRecord[]>([]);
const selectedOfficialRecord = ref<StudentClassRecordDetail | null>(null);
const officialRecordLoading = ref(false);
const officialRecordError = ref('');
const officialRecordFeedback = ref<StudentFeedback | null>(null);
const officialRecordFeedbackLoading = ref(false);
const officialRecordFeedbackError = ref('');
const attendances = ref<MobileAttendance[]>([]);
const attendanceActionId = ref<number | null>(null);
const dataNotice = ref(enableMock ? '演示数据' : '正在连接后端');
const isLoadingData = ref(false);
const profileSaveState = ref<'idle' | 'saving' | 'saved' | 'error'>('idle');
const passwordSaveState = ref<'idle' | 'saving' | 'saved' | 'error'>('idle');
const homeScrollOffset = ref(0);
const currentUser = ref<MobileUser | null>(null);
const showPracticeCalendarOnHome = true;
const displayName = computed(
  () =>
    home.value?.studentName?.trim() ||
    profile.value?.name?.trim() ||
    currentUser.value?.name?.trim() ||
    '学员',
);
const remainingSessionsLabel = computed(() => {
  const remainingSessions = profile.value?.membership?.remainingSessions;
  return remainingSessions === null || remainingSessions === undefined
    ? '—'
    : String(remainingSessions);
});
const primaryTrainingGoal = computed(
  () =>
    profile.value?.trainingGoals.find((goal) => goal.trim())?.trim() ||
    plans.value[0]?.goalDescription?.trim() ||
    '待制定',
);

const dataScopeLabel = computed(() => {
  if (enableMock) return '演示数据';
  const store = profile.value?.storeName?.trim();
  return store ? `数据范围：${store}` : '数据已同步';
});
const studentRecords = computed<TrainingRecord[]>(() =>
  officialRecords.value.map((record) => ({
    id: record.id,
    date: record.classDate,
    createdAt: record.classDate,
    name: record.theme,
    source: '正式课堂记录',
    duration: 0,
    mediaKinds: [],
    note: '',
    feedback: '',
    suggestion: '',
  })),
);
const navItems: MobileNavItem[] = [
  { key: 'home', label: '首页' },
  { key: 'schedule', label: '日程' },
  { key: 'records', label: '记录' },
  { key: 'data', label: '数据' },
  { key: 'profile', label: '我的' },
];
const upcomingCourseDates = computed(
  () =>
    new Set(
      courses.value
        .filter((course) => course.scheduleState === 'upcoming')
        .map((course) => course.dateKey),
    ),
);
const practiceDays = computed<
  Array<{
    week: string;
    date: number;
    practiced: boolean;
    upcoming: boolean;
    today: boolean;
  }>
>(() => {
  const now = new Date();
  const monday = new Date(now);
  const weekday = now.getDay() || 7;
  monday.setDate(now.getDate() - weekday + 1);
  const practicedDates = new Set(officialRecords.value.map((record) => record.classDate));
  return Array.from({ length: 7 }, (_, index) => {
    const date = new Date(monday);
    date.setDate(monday.getDate() + index);
    const key = new Intl.DateTimeFormat('en-CA', {
      timeZone: 'Asia/Shanghai',
      year: 'numeric',
      month: '2-digit',
      day: '2-digit',
    }).format(date);
    return {
      week: ['一', '二', '三', '四', '五', '六', '日'][index] ?? '',
      date: date.getDate(),
      practiced: practicedDates.has(key),
      upcoming: !practicedDates.has(key) && upcomingCourseDates.value.has(key),
      today: date.toDateString() === now.toDateString(),
    };
  });
});
const isTopLevel = computed(
  () =>
    ['home', 'schedule', 'records', 'data', 'profile'].includes(screen.value) &&
    !(screen.value === 'profile' && profileSubpageOpen.value),
);

function toStudentCourse(
  schedule: Awaited<ReturnType<typeof studentGateway.fetchSchedules>>[number],
): StudentCourse {
  const date = new Date(`${schedule.date}T00:00:00+08:00`);
  const start = new Date(`2000-01-01T${schedule.startTime}`);
  const end = new Date(`2000-01-01T${schedule.endTime}`);
  return {
    id: schedule.id,
    scheduleState:
      schedule.status === 'completed'
        ? 'completed'
        : schedule.status === 'cancelled'
          ? 'cancelled'
          : 'upcoming',
    day: String(date.getDate()).padStart(2, '0'),
    weekday: new Intl.DateTimeFormat('zh-CN', { weekday: 'short' }).format(date),
    dateKey: schedule.date,
    date: new Intl.DateTimeFormat('zh-CN', { month: 'long', day: 'numeric' }).format(date),
    name: schedule.name,
    category: '正式排课',
    level: '级别未标注',
    time: schedule.startTime.slice(0, 5),
    duration: Math.max(0, (end.getTime() - start.getTime()) / 60000),
    coach: schedule.trainerName,
    room: schedule.roomName,
    remaining: schedule.remainingCapacity,
    capacity: schedule.capacity,
    summary: '课程信息来自门店正式排课。',
    description: '课程内容与练习要求请以授课教练和门店发布的信息为准。',
    mediaItems: [],
  };
}

async function loadStudentData() {
  isLoadingData.value = true;
  dataNotice.value = '正在同步';
  const activeUser = currentUser.value;
  const results = await Promise.allSettled([
    studentGateway.fetchHome(),
    studentGateway.fetchProfile(),
    studentGateway.fetchSchedules(),
    studentGateway.fetchBookings(),
    studentGateway.fetchTrainingPlans(),
    studentGateway.fetchClassRecords(),
    studentGateway.fetchAttendances(),
  ]);
  const [
    homeResult,
    profileResult,
    scheduleResult,
    bookingResult,
    planResult,
    recordResult,
    attendanceResult,
  ] = results;
  let succeeded = 0;
  if (homeResult?.status === 'fulfilled') {
    home.value = homeResult.value;
    succeeded += 1;
  }
  if (profileResult?.status === 'fulfilled') {
    profile.value = profileResult.value;
    succeeded += 1;
  }
  if (scheduleResult?.status === 'fulfilled') {
    courses.value = scheduleResult.value.map(toStudentCourse);
    if (courses.value[0]) selectedCourseId.value = courses.value[0].id;
    succeeded += 1;
  }
  if (bookingResult?.status === 'fulfilled') {
    const bookedCourses = bookingResult.value.map((booking) => ({
      ...toStudentCourse(booking.schedule),
      scheduleState:
        booking.status === 'cancelled'
          ? ('cancelled' as const)
          : toStudentCourse(booking.schedule).scheduleState,
    }));
    const courseMap = new Map(courses.value.map((course) => [course.id, course]));
    bookedCourses.forEach((course) => courseMap.set(course.id, course));
    courses.value = [...courseMap.values()].sort((a, b) => a.date.localeCompare(b.date));
    bookingIds.value = new Map(
      bookingResult.value
        .filter((booking) => booking.status === 'booked')
        .map((booking) => [booking.scheduleId, booking.id]),
    );
    bookedCourseIds.value = [...bookingIds.value.keys()];
    succeeded += 1;
  }
  if (planResult?.status === 'fulfilled') {
    plans.value = planResult.value;
    succeeded += 1;
  }
  if (recordResult?.status === 'fulfilled') {
    officialRecords.value = recordResult.value;
    succeeded += 1;
  }
  if (attendanceResult?.status === 'fulfilled') {
    attendances.value = attendanceResult.value;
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
    resetStudentSessionState();
    void hostRouter.replace('/login');
    isLoadingData.value = false;
    return;
  }
  isLoadingData.value = false;
}

function resetStudentSessionState() {
  home.value = null;
  profile.value = null;
  courses.value = [];
  bookedCourseIds.value = [];
  bookingIds.value = new Map();
  plans.value = [];
  officialRecords.value = [];
  selectedOfficialRecord.value = null;
  attendances.value = [];
  currentUser.value = null;
  dataNotice.value = enableMock ? '演示数据' : '正在连接后端';
}

function navigate(target: StudentScreen) {
  if (target !== 'profile') profileSubpageOpen.value = false;
  screen.value = target;
}

function updateHomeParallax(event: globalThis.Event) {
  const target = event.currentTarget as InstanceType<typeof globalThis.HTMLElement>;
  homeScrollOffset.value = Math.min(target.scrollTop * 0.34, 88);
}

function selectNav(key: string) {
  navigate(key as StudentScreen);
}

function openCourse(id: number, from: StudentScreen) {
  selectedCourseId.value = id;
  courseBackTarget.value = from;
  navigate('course-detail');
}

async function updateAccountProfile(input: { name: string; avatarUrl: string | null }) {
  profileSaveState.value = 'saving';
  try {
    const user = await authGateway.updateProfile(input);
    profile.value = {
      name: user.name,
      phone: user.phone,
      avatarUrl: user.avatarUrl,
      storeName: profile.value?.storeName ?? '所属门店',
      trainerName: profile.value?.trainerName ?? '',
      joinedAt: profile.value?.joinedAt ?? '',
      trainingGoals: profile.value?.trainingGoals ?? [],
      membership: profile.value?.membership ?? null,
    };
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

async function openOfficialRecord(id: number) {
  officialRecordError.value = '';
  selectedOfficialRecord.value = null;
  officialRecordFeedback.value = null;
  officialRecordFeedbackError.value = '';
  navigate('official-record-detail');
  officialRecordLoading.value = true;
  officialRecordFeedbackLoading.value = true;
  try {
    const [record, feedback] = await Promise.all([
      studentGateway.fetchClassRecord(id),
      studentGateway.fetchClassRecordFeedback(id),
    ]);
    selectedOfficialRecord.value = record;
    officialRecordFeedback.value = feedback;
  } catch (error) {
    officialRecordError.value =
      error instanceof MobileApiError ? error.message : '课堂训练记录加载失败';
  } finally {
    officialRecordLoading.value = false;
    officialRecordFeedbackLoading.value = false;
  }
}

async function submitOfficialFeedback(input: StudentFeedbackCreate) {
  officialRecordFeedbackError.value = '';
  officialRecordFeedbackLoading.value = true;
  try {
    officialRecordFeedback.value = await studentGateway.createClassRecordFeedback(input);
    officialRecords.value = officialRecords.value.map((record) =>
      record.id === input.classRecordId ? { ...record, hasFeedback: true } : record,
    );
  } catch (error) {
    officialRecordFeedbackError.value =
      error instanceof MobileApiError ? error.message : '反馈提交失败，请稍后重试';
  } finally {
    officialRecordFeedbackLoading.value = false;
  }
}

async function checkIn(attendanceId: number) {
  if (attendanceActionId.value !== null) return;
  attendanceActionId.value = attendanceId;
  try {
    const updated = await studentGateway.checkInAttendance(attendanceId);
    attendances.value = attendances.value.map((item) => (item.id === updated.id ? updated : item));
    dataNotice.value = updated.status === 'late' ? '签到成功，系统记录为迟到' : '签到成功';
  } catch (error) {
    dataNotice.value = error instanceof MobileApiError ? error.message : '签到失败';
  } finally {
    attendanceActionId.value = null;
  }
}

async function logout() {
  try {
    await hostSession.logout();
  } finally {
    resetStudentSessionState();
    await hostRouter.replace('/login?from=logout');
  }
}

const headerNotice = computed(() => {
  if (isLoadingData.value) return '正在同步后端数据…';
  if (enableMock) return '演示数据';
  if (dataNotice.value === '数据已同步') return dataScopeLabel.value;
  return dataNotice.value;
});

onMounted(async () => {
  try {
    const session = await authGateway.restore('student');
    if (!session) {
      await hostRouter.replace('/login');
      return;
    }
    currentUser.value = session.user;
    screen.value = 'home';
    await loadStudentData();
    isBootstrapping.value = false;
  } catch {
    resetStudentSessionState();
    await hostRouter.replace('/login');
  }
});
</script>

<template>
  <main class="prototype-stage legacy-mobile">
    <section class="mobile-prototype" aria-label="瑜悦练学员移动端">
      <div v-if="isBootstrapping" class="screen" aria-label="正在加载" />
      <div v-else class="screen">
        <template v-if="screen === 'home'">
          <div
            class="app-scroll home-screen student-home"
            :style="{ '--home-scroll-offset': `${homeScrollOffset}px` }"
            @scroll.passive="updateHomeParallax"
          >
            <section class="welcome-panel">
              <img :src="studentWelcome" alt="正在侧伸展练习的瑜伽学员线稿" />
            </section>
            <section v-if="!showPracticeCalendarOnHome" class="today-card">
              <strong>{{ home?.nextClass?.name ?? '暂无已预约课程' }}</strong>
            </section>
            <section v-if="showPracticeCalendarOnHome" class="practice-calendar">
              <button class="practice-calendar-heading" type="button" @click="navigate('records')">
                <PhCalendarBlank :size="21" />
                <div>
                  <span>本周安排</span><strong>日历</strong>
                </div>
                <PhCaretRight :size="18" />
              </button>
              <div class="practice-week">
                <div
                  v-for="day in practiceDays"
                  :key="`${day.week}-${day.date}`"
                  :class="{ 'is-today': day.today }"
                >
                  <span>{{ day.week }}</span
                  ><strong>{{ day.date }}</strong>
                  <i :class="{ 'is-practiced': day.practiced, 'is-upcoming': day.upcoming }">
                    <PhCheck v-if="day.practiced" :size="10" weight="bold" />
                    <b v-else-if="day.upcoming">!</b>
                  </i>
                </div>
              </div>
              <p>✓ 已完成　·　! 待上课</p>
            </section>
            <div class="metric-grid">
              <article>
                <span>剩余课时</span>
                <strong>
                  {{ remainingSessionsLabel }}<small v-if="remainingSessionsLabel !== '—'"> 节</small>
                </strong>
              </article>
              <article class="home-goal-metric">
                <span>目标</span><strong>{{ primaryTrainingGoal }}</strong>
              </article>
            </div>
          </div>
        </template>
        <CourseDetailView
          v-else-if="screen === 'course-detail'"
          :course-id="selectedCourseId"
          :courses="courses"
          @back="navigate(courseBackTarget)"
        />
        <ScheduleView
          v-else-if="screen === 'schedule'"
          :booked-course-ids="bookedCourseIds"
          :courses="courses"
          :attendances="attendances"
          :attendance-action-id="attendanceActionId"
          @back="navigate('home')"
          @open="openCourse($event, 'schedule')"
          @check-in="checkIn"
        />
        <TrainingRecordsView
          v-else-if="screen === 'records'"
          :official-records="officialRecords"
          @back="navigate('home')"
          @open-official="openOfficialRecord"
        />
        <OfficialClassRecordDetailView
          v-else-if="screen === 'official-record-detail'"
          :record="selectedOfficialRecord"
          :loading="officialRecordLoading"
          :error="officialRecordError"
          :feedback="officialRecordFeedback"
          :feedback-loading="officialRecordFeedbackLoading"
          :feedback-error="officialRecordFeedbackError"
          @back="navigate('records')"
          @submit-feedback="submitOfficialFeedback"
        />
        <StudentDataView
          v-else-if="screen === 'data'"
          :home="home"
          :plans="plans"
          @back="navigate('home')"
        />
        <StudentProfileView
          v-else-if="screen === 'profile'"
          :profile="profile"
          :courses="courses"
          :booked-course-ids="bookedCourseIds"
          :records="studentRecords"
          :using-real-api="!enableMock && profile !== null"
          :profile-save-state="profileSaveState"
          :password-save-state="passwordSaveState"
          @back="navigate('home')"
          @update-profile="updateAccountProfile"
          @change-password="changeAccountPassword"
          @open-course="openCourse($event, 'profile')"
          @open-record="openOfficialRecord"
          @subpage-change="profileSubpageOpen = $event"
          @logout="logout"
        />
        <MobileBottomNav v-if="isTopLevel" :items="navItems" :active="screen" @select="selectNav" />
      </div>
    </section>
    <Transition name="notice-fade">
    </Transition>
  </main>
</template>
