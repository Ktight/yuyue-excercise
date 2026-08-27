<script setup lang="ts">
import {
  PhArrowRight,
  PhCalendarBlank,
  PhCaretRight,
  PhCheck,
} from '@phosphor-icons/vue';
import { computed, onBeforeUnmount, onMounted, ref } from 'vue';
import { useRouter } from 'vue-router';
import { useSessionStore } from '../../session';
import { courseApi, type CourseMedia } from '@newyoga/api-client';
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
import studentWelcome from './assets/student-welcome.webp';
import { CourseDetailView, CourseListView } from './features/courses';
import { StudentDataView } from './features/data';
import { StudentProfileView } from './features/profile';
import { OfficialClassRecordDetailView, TrainingRecordsView } from './features/records';
import { ScheduleView } from './features/schedule';
import type { StudentCourse, TrainingRecord } from './model';

type StudentScreen =
  | 'home'
  | 'courses'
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
const courseBackTarget = ref<StudentScreen>('courses');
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
const displayName = computed(
  () =>
    home.value?.studentName?.trim() ||
    profile.value?.name?.trim() ||
    currentUser.value?.name?.trim() ||
    '学员',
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
  { key: 'courses', label: '课程' },
  { key: 'schedule', label: '日程' },
  { key: 'records', label: '记录' },
  { key: 'data', label: '数据' },
  { key: 'profile', label: '我的' },
];
const practiceDays = computed<
  Array<{
    week: string;
    date: number;
    practiced: boolean;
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
      today: date.toDateString() === now.toDateString(),
    };
  });
});
const practicedThisWeek = computed(() => practiceDays.value.filter((day) => day.practiced).length);

const isTopLevel = computed(
  () =>
    ['home', 'courses', 'schedule', 'records', 'data', 'profile'].includes(screen.value) &&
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
    sourceId: schedule.sourceId,
    scheduleState:
      schedule.status === 'completed'
        ? 'completed'
        : schedule.status === 'cancelled'
          ? 'cancelled'
          : 'upcoming',
    day: String(date.getDate()).padStart(2, '0'),
    weekday: new Intl.DateTimeFormat('zh-CN', { weekday: 'short' }).format(date),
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
    description: schedule.description || '课程内容与练习要求请以授课教练和门店发布的信息为准。',
    practiceReminder: schedule.practiceReminder || '请提前 10 分钟到店，穿着舒适运动服并自备饮水。',
    mediaItems: [],
  };
}

async function loadStudentData() {
  if (isLoadingData.value) return;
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
  if (!enableMock && courses.value.length) {
    courses.value = await Promise.all(courses.value.map(withFreshCourseMedia));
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

function mediaItemsFor(course: StudentCourse, media: CourseMedia[]) {
  return media.map((item) => ({
    src: item.access_url,
    alt: item.original_filename || `${course.name}课程媒体`,
    caption: item.original_filename,
    kind: item.media_type,
  }));
}

async function withFreshCourseMedia(course: StudentCourse): Promise<StudentCourse> {
  if (enableMock || !course.sourceId) return course;
  try {
    const response = await courseApi.media(course.sourceId);
    return { ...course, mediaItems: mediaItemsFor(course, response.data) };
  } catch {
    return course;
  }
}

async function refreshCourseMedia(id: number) {
  const index = courses.value.findIndex((course) => course.id === id);
  const course = courses.value[index];
  if (!course) return;
  const refreshed = await withFreshCourseMedia(course);
  if (refreshed !== course) courses.value.splice(index, 1, refreshed);
}

function openCourse(id: number, from: StudentScreen) {
  selectedCourseId.value = id;
  courseBackTarget.value = from;
  navigate('course-detail');
  void refreshCourseMedia(id);
}

async function bookCourse(id: number) {
  if (bookedCourseIds.value.includes(id)) return;
  try {
    const booking = await studentGateway.bookSchedule(id);
    bookingIds.value.set(id, booking.id);
    bookedCourseIds.value = [...bookingIds.value.keys()];
    dataNotice.value = '预约成功';
  } catch (error) {
    dataNotice.value = error instanceof MobileApiError ? error.message : '预约失败';
  }
}

async function cancelCourse(id: number) {
  const bookingId = bookingIds.value.get(id);
  if (bookingId === undefined) {
    dataNotice.value = '未找到可取消的预约';
    return;
  }
  try {
    await studentGateway.cancelBooking(bookingId);
    bookingIds.value.delete(id);
    bookedCourseIds.value = [...bookingIds.value.keys()];
    dataNotice.value = '预约已取消';
  } catch (error) {
    dataNotice.value = error instanceof MobileApiError ? error.message : '取消预约失败';
  }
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

let liveSyncTimer = 0;
const liveSync = () => {
  if (document.visibilityState !== 'visible') return;
  void loadStudentData();
};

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
    window.addEventListener('focus', liveSync);
    document.addEventListener('visibilitychange', liveSync);
    liveSyncTimer = window.setInterval(liveSync, 15_000);
    isBootstrapping.value = false;
  } catch {
    resetStudentSessionState();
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
    <section class="mobile-prototype" aria-label="瑜悦练学员移动端">
      <div v-if="isBootstrapping" class="screen loading-screen" aria-label="正在加载">
        <div class="loading-mark" />
      </div>
      <div v-else class="screen">
        <template v-if="screen === 'home'">
          <div
            class="app-scroll home-screen student-home"
            :style="{ '--home-scroll-offset': `${homeScrollOffset}px` }"
            @scroll.passive="updateHomeParallax"
          >
            <header class="simple-title">我的瑜悦练</header>
            <p class="pending-inline-note">{{ headerNotice }}</p>
            <section class="welcome-panel">
              <p>上午好，{{ displayName }}</p>
              <span>坚持练习，遇见更好的自己</span>
              <img :src="studentWelcome" alt="正在侧伸展练习的瑜伽学员线稿" />
            </section>
            <section class="today-card">
              <div>
                <span>下一节课</span>
                <strong>{{ home?.nextClass?.name ?? '暂无已预约课程' }}</strong>
                <small v-if="home?.nextClass">
                  {{ home.nextClass.date }} {{ home.nextClass.startTime }} ·
                  {{ home.nextClass.trainerName }}
                </small>
                <small v-else>前往课程页查看可预约排课</small>
              </div>
              <button type="button" @click="navigate('schedule')">
                查看日程 <PhArrowRight :size="18" />
              </button>
            </section>
            <section class="practice-calendar">
              <button class="practice-calendar-heading" type="button" @click="navigate('records')">
                <PhCalendarBlank :size="21" />
                <div>
                  <span>练习日历</span><strong>本周已练习 {{ practicedThisWeek }} 天</strong>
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
                  <i :class="{ 'is-practiced': day.practiced }">
                    <PhCheck v-if="day.practiced" :size="10" weight="bold" />
                  </i>
                </div>
              </div>
              <p>
                连续练习 {{ home?.currentStreakDays ?? 0 }} 天；完成课程后，本周记录会自动更新。
              </p>
            </section>
            <div class="metric-grid">
              <article>
                <span>累计课时</span><strong>{{ home?.completedSessions ?? 0 }}</strong>
              </article>
              <article>
                <span>出勤率</span><strong>{{ home?.attendanceRate ?? 0 }}%</strong>
              </article>
              <article>
                <span>连续练习</span><strong>{{ home?.currentStreakDays ?? 0 }} 天</strong>
              </article>
              <article>
                <span>当前计划</span><strong>{{ home?.activePlanCount ?? 0 }} 个</strong>
              </article>
            </div>
            <button class="home-course-entry" type="button" @click="navigate('courses')">
              <div><span>发现课程</span><strong>选择适合你的下一次练习</strong></div>
              <PhArrowRight :size="20" />
            </button>
          </div>
        </template>
        <CourseListView
          v-else-if="screen === 'courses'"
          :courses="courses"
          @back="navigate('home')"
          @open="openCourse($event, 'courses')"
        />
        <CourseDetailView
          v-else-if="screen === 'course-detail'"
          :course-id="selectedCourseId"
          :booked="bookedCourseIds.includes(selectedCourseId)"
          :courses="courses"
          @back="navigate(courseBackTarget)"
          @book="bookCourse"
          @cancel="cancelCourse"
        />
        <ScheduleView
          v-else-if="screen === 'schedule'"
          :booked-course-ids="bookedCourseIds"
          :courses="courses"
          :attendances="attendances"
          :attendance-action-id="attendanceActionId"
          @back="navigate('home')"
          @open="openCourse($event, 'schedule')"
          @browse="navigate('courses')"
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
  </main>
</template>
