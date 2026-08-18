<script setup lang="ts">
import { PhArrowRight, PhCalendarBlank, PhCaretRight, PhCheck } from '@phosphor-icons/vue';
import { computed, onMounted, ref } from 'vue';
import { useRouter } from 'vue-router';
import { courseApi, peopleApi, recordApi, type Course, type Member, type TrainingPlan, type TrainingRecord } from '@newyoga/api-client';
import { useSessionStore } from '../session';
import studentWelcome from '../assets/student-welcome.webp';

const router = useRouter();
const session = useSessionStore();
const courses = ref<Course[]>([]);
const records = ref<TrainingRecord[]>([]);
const member = ref<Member>();
const plan = ref<TrainingPlan>();
const notice = ref('');
let noticeTimer: ReturnType<typeof setTimeout> | undefined;

onMounted(async () => {
  const memberId = session.identity?.member_profile_id;
  const [courseResult, memberResult, recordResult, planResult] = await Promise.allSettled([
    courseApi.list(),
    memberId ? peopleApi.member(memberId) : Promise.reject(),
    recordApi.list(),
    memberId ? peopleApi.plan(memberId) : Promise.reject(),
  ]);
  if (courseResult.status === 'fulfilled') courses.value = courseResult.value.data;
  if (memberResult.status === 'fulfilled') member.value = memberResult.value.data;
  if (recordResult.status === 'fulfilled') records.value = recordResult.value.data;
  if (planResult.status === 'fulfilled') plan.value = planResult.value.data;
});

const nextCourse = computed(() => courses.value.find((course) => ['scheduled', 'in_progress'].includes(course.display_status)));
const completedSessions = computed(() => courses.value.filter((course) => course.display_status === 'finished').length);
const practiceDays = computed(() => {
  const today = new Date();
  const monday = new Date(today);
  const weekday = today.getDay() || 7;
  monday.setDate(today.getDate() - weekday + 1);
  const completed = new Set(records.value.map((record) => new Date(record.starts_at).toDateString()));
  return Array.from({ length: 7 }, (_, index) => {
    const date = new Date(monday);
    date.setDate(monday.getDate() + index);
    return { week: ['一', '二', '三', '四', '五', '六', '日'][index], date: date.getDate(), practiced: completed.has(date.toDateString()), today: date.toDateString() === today.toDateString() };
  });
});
const practicedThisWeek = computed(() => practiceDays.value.filter((day) => day.practiced).length);
const completionRate = computed(() => courses.value.length ? Math.round((completedSessions.value / courses.value.length) * 100) : 0);

function formatCourseTime(course?: Course) {
  return course ? new Intl.DateTimeFormat('zh-CN', { month: 'long', day: 'numeric', hour: '2-digit', minute: '2-digit' }).format(new Date(course.starts_at)) : '';
}
function showUnavailable() {
  notice.value = '功能暂未开放';
  clearTimeout(noticeTimer);
  noticeTimer = setTimeout(() => (notice.value = ''), 2600);
}
</script>

<template>
  <section class="screen">
    <div class="app-scroll home-screen student-home">
      <header class="simple-title">我的瑜悦练</header>
      <section class="welcome-panel">
        <p>你好，{{ member?.name || '会员' }}</p>
        <span>坚持练习，遇见更好的自己</span>
        <img :src="studentWelcome" alt="正在练习瑜伽的会员" />
      </section>
      <section class="today-card">
        <div>
          <span>下一节课</span>
          <strong>{{ nextCourse ? nextCourse.title : '暂无待上课程' }}</strong>
          <small>{{ nextCourse ? formatCourseTime(nextCourse) : '等待教练安排课程' }}</small>
        </div>
        <button type="button" @click="router.push('/courses')">查看课程 <PhArrowRight :size="18" /></button>
      </section>
      <section class="practice-calendar">
        <button class="practice-calendar-heading" type="button" @click="router.push('/records')">
          <PhCalendarBlank :size="21" />
          <div><span>练习日历</span><strong>本周已练习 {{ practicedThisWeek }} 天</strong></div>
          <PhCaretRight :size="18" />
        </button>
        <div class="practice-week">
          <div v-for="day in practiceDays" :key="`${day.week}-${day.date}`" :class="{ 'is-today': day.today }">
            <span>{{ day.week }}</span><strong>{{ day.date }}</strong>
            <i :class="{ 'is-practiced': day.practiced }"><PhCheck v-if="day.practiced" :size="10" weight="bold" /></i>
          </div>
        </div>
        <p>完成课程并生成训练记录后，本周练习会自动更新。</p>
      </section>
      <div class="metric-grid">
        <article><span>累计课时</span><strong>{{ completedSessions }}</strong></article>
        <article><span>课程完成率</span><strong>{{ completionRate }}%</strong></article>
        <article><span>训练记录</span><strong>{{ records.length }} 条</strong></article>
        <article><span>当前计划</span><strong>{{ plan ? 1 : 0 }} 个</strong></article>
      </div>
      <button class="home-course-entry" type="button" @click="showUnavailable">
        <div><span>自主预约</span><strong>选择适合你的下一次练习</strong></div><PhArrowRight :size="20" />
      </button>
    </div>
    <Transition name="notice-fade"><p v-if="notice" class="mobile-feature-notice" role="status">{{ notice }}</p></Transition>
  </section>
</template>
