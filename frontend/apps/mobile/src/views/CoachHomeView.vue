<script setup lang="ts">
import { PhArrowRight, PhCheckCircle, PhClipboardText, PhClock, PhUserCheck, PhUsersThree } from '@phosphor-icons/vue';
import { computed, onMounted, ref } from 'vue';
import { useRouter } from 'vue-router';
import { courseApi, peopleApi, recordApi, type Coach, type Course, type Member, type TrainingRecord } from '@newyoga/api-client';
import { useSessionStore } from '../session';
import trainerWelcome from '../assets/trainer-welcome.webp';

const router = useRouter();
const session = useSessionStore();
const coach = ref<Coach>();
const courses = ref<Course[]>([]);
const members = ref<Member[]>([]);
const records = ref<TrainingRecord[]>([]);
const notice = ref('');
let noticeTimer: ReturnType<typeof setTimeout> | undefined;

onMounted(async () => {
  const coachId = session.identity?.coach_profile_id;
  const [coachResult, courseResult, memberResult, recordResult] = await Promise.allSettled([
    coachId ? peopleApi.coach(coachId) : Promise.reject(), courseApi.list(), peopleApi.members(), recordApi.list(),
  ]);
  if (coachResult.status === 'fulfilled') coach.value = coachResult.value.data;
  if (courseResult.status === 'fulfilled') courses.value = courseResult.value.data;
  if (memberResult.status === 'fulfilled') members.value = memberResult.value.data;
  if (recordResult.status === 'fulfilled') records.value = recordResult.value.data;
});

const currentCourse = computed(() => courses.value.find((course) => ['in_progress', 'scheduled'].includes(course.display_status)));
const pendingRecordCount = computed(() => courses.value.filter((course) => course.display_status === 'finished' && !records.value.some((record) => record.course_id === course.id)).length);
const courseTime = computed(() => currentCourse.value ? new Intl.DateTimeFormat('zh-CN', { hour: '2-digit', minute: '2-digit' }).format(new Date(currentCourse.value.starts_at)) : '—');
const courseDuration = computed(() => currentCourse.value ? Math.max(0, Math.round((new Date(currentCourse.value.ends_at).getTime() - new Date(currentCourse.value.starts_at).getTime()) / 60000)) : 0);
function showUnavailable() {
  notice.value = '功能暂未开放';
  clearTimeout(noticeTimer);
  noticeTimer = setTimeout(() => (notice.value = ''), 2600);
}
</script>

<template>
  <section class="screen">
    <div class="app-scroll home-screen trainer-home">
      <header class="simple-title">教练工作台</header>
      <section class="welcome-panel trainer-welcome-panel">
        <p>你好，{{ coach?.name || '教练' }}</p><span>今天的工作围绕课程与训练记录展开</span>
        <img :src="trainerWelcome" alt="瑜伽垫与训练辅具" />
      </section>
      <section class="trainer-task-section">
        <div class="home-section-heading">
          <div><small>当前安排</small><strong>最近课程</strong></div>
          <span>{{ currentCourse?.display_status === 'in_progress' ? '进行中' : '待上课' }}</span>
        </div>
        <article class="trainer-current-course">
          <div class="task-time"><strong>{{ courseTime }}</strong><span>课程时间</span></div>
          <div class="task-course-copy">
            <strong>{{ currentCourse ? currentCourse.title : '暂无待上课程' }}</strong>
            <small><PhClock :size="13" />{{ courseDuration }} 分钟</small>
            <small><PhUsersThree :size="13" />{{ currentCourse ? '1 位会员' : `${members.length} 位负责会员` }}</small>
          </div>
        </article>
        <button class="task-primary-button" type="button" @click="showUnavailable"><PhUserCheck :size="18" />进入签到<PhArrowRight :size="17" /></button>
      </section>
      <section class="trainer-task-section is-record-task">
        <div class="home-section-heading"><div><small>课后待办</small><strong>训练记录</strong></div><span>{{ pendingRecordCount }} 条待写</span></div>
        <article class="record-reminder-row"><PhCheckCircle :size="22" weight="fill" /><div><strong>{{ pendingRecordCount ? '还有课程需要完成记录' : '训练记录已同步' }}</strong><span>一节课程对应一份训练记录</span></div></article>
        <button class="task-secondary-button" type="button" @click="router.push('/records')"><PhClipboardText :size="18" />查看训练记录<PhArrowRight :size="17" /></button>
      </section>
      <div class="home-actions trainer-secondary-actions">
        <button type="button" @click="router.push('/courses')"><strong>完整课表</strong><span>查看后台分配的全部课程</span></button>
        <button type="button" @click="router.push('/members')"><strong>会员档案</strong><span>查看负责会员与训练资料</span></button>
      </div>
    </div>
    <Transition name="notice-fade"><p v-if="notice" class="mobile-feature-notice" role="status">{{ notice }}</p></Transition>
  </section>
</template>
