<script setup lang="ts">
import {
  PhCalendarBlank,
  PhClock,
  PhImages,
  PhMapPin,
  PhNotePencil,
  PhTarget,
  PhUsersThree,
} from '@phosphor-icons/vue';
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue';
import type { MobileAttendance } from '@api-adapter';
import MediaCarousel, { type CarouselItem } from '@mobile-ui/MediaCarousel.vue';
import MobileTopBar from '@mobile-ui/MobileTopBar.vue';
import { findOrFirst } from '@mobile-ui/collection';
import type { TrainerCourse, TrainerStudent } from '../../model';

const props = defineProps<{
  courseId: number;
  courses: TrainerCourse[];
  students: TrainerStudent[];
  attendances: MobileAttendance[];
}>();
const emit = defineEmits<{
  back: [];
  attendance: [];
  record: [];
  student: [id: number];
}>();
const actionBar = ref<HTMLElement | null>(null);
const actionBarHeight = ref(76);
let actionBarObserver: ResizeObserver | undefined;

function measureActionBar() {
  if (actionBar.value) actionBarHeight.value = Math.ceil(actionBar.value.getBoundingClientRect().height);
}

onMounted(async () => {
  await nextTick();
  measureActionBar();
  if (typeof ResizeObserver !== 'undefined' && actionBar.value) {
    actionBarObserver = new ResizeObserver(measureActionBar);
    actionBarObserver.observe(actionBar.value);
  }
  window.addEventListener('resize', measureActionBar);
});
onBeforeUnmount(() => {
  actionBarObserver?.disconnect();
  window.removeEventListener('resize', measureActionBar);
});

const course = computed(() =>
  findOrFirst(props.courses, (item) => item.id === props.courseId, 'COURSE'),
);
const courseDateLabel = computed(() => {
  const parsed = new Date(`${course.value.date}T00:00:00`);
  if (Number.isNaN(parsed.getTime())) return course.value.date;
  return `${parsed.getMonth() + 1}月${parsed.getDate()}日`;
});
const media = computed<CarouselItem[]>(() =>
  course.value.mediaItems.map((item) => ({
    src: item.src,
    alt: item.alt,
    caption: item.caption,
    kind: item.kind,
  })),
);

function attendanceNote(status: MobileAttendance['status']): string {
  switch (status) {
    case 'present':
      return '已到课';
    case 'late':
      return '迟到';
    case 'checked_in':
      return '已签到，待教练确认';
    case 'leave':
      return '已请假';
    case 'absent':
      return '缺勤';
    default:
      return '待签到';
  }
}

const roster = computed(() => {
  const courseAttendances = props.attendances.filter(
    (item) => item.scheduleId === props.courseId,
  );
  const exactRoster = course.value.studentIds.map((studentId, index) => {
    const student = props.students.find((item) => item.id === studentId);
    const attendance = student
      ? courseAttendances.find((item) => String(item.studentUserId) === student.account.id)
      : undefined;
    return {
      id: studentId,
      name: student?.account.name ?? course.value.studentNames[index] ?? `会员 #${studentId}`,
      note: attendance
        ? attendanceNote(attendance.status)
        : '本节课程会员',
      avatarUrl: student?.account.avatarUrl ?? '',
    };
  });
  if (exactRoster.length) return exactRoster;

  return props.students.slice(0, course.value.booked).map((student) => ({
    id: student.id,
    name: student.account.name,
    note: '本节课程会员',
    avatarUrl: student.account.avatarUrl,
  }));
});
</script>

<template>
  <MobileTopBar title="课程详情" @back="emit('back')" />
  <div
    class="app-scroll trainer-course-detail-scroll"
    :style="{ height: `calc(100% - 58px - ${actionBarHeight}px)` }"
  >
    <section class="trainer-course-hero">
      <span>{{ course.state }}</span>
      <h1>{{ course.name }}</h1>
      <p>{{ course.focus }}</p>
    </section>
    <MediaCarousel
      v-if="media.length"
      :items="media"
      :label="`${course.name}课程图片与视频`"
      compact
    />
    <section v-else class="media-empty" aria-label="课程封面空状态">
      <PhImages :size="22" />
      <strong>暂无课程封面</strong>
      <span>门店尚未上传该课程的图片或视频。下方学员名单与排课信息均来自正式后端数据。</span>
    </section>
    <section class="course-facts">
      <div>
        <PhCalendarBlank :size="19" /><span
          >上课日期<strong>{{ courseDateLabel }}</strong></span
        >
      </div>
      <div>
        <PhClock :size="19" /><span
          >上课时间<strong>{{ course.time }}—{{ course.endTime }}</strong></span
        >
      </div>
      <div>
        <PhMapPin :size="19" /><span
          >上课教室<strong>{{ course.room }}</strong></span
        >
      </div>
      <div>
        <PhUsersThree :size="19" /><span
          >预约人数<strong>{{ course.booked }}/{{ course.capacity }}人</strong></span
        >
      </div>
      <div>
        <PhTarget :size="19" /><span
          >课程重点<strong>{{ course.focus }}</strong></span
        >
      </div>
    </section>
    <section class="trainer-course-note">
      <small>教学提示</small>
      <p>{{ course.note }}</p>
    </section>
    <section class="roster-section">
      <div class="section-heading">
        <div><small>本节课</small><strong>学员名单</strong></div>
        <span>{{ course.booked }}人</span>
      </div>
      <p v-if="!roster.length" class="roster-empty-note">当前还没有预约学员。</p>
      <button
        v-for="student in roster"
        :key="student.id"
        type="button"
        @click="emit('student', student.id)"
      >
        <img
          class="student-avatar student-avatar--sm"
          :src="student.avatarUrl"
          :alt="`${student.name}头像`"
        />
        <div>
          <strong>{{ student.name }}</strong
          ><span>{{ student.note }}</span>
        </div>
      </button>
    </section>
  </div>
  <div ref="actionBar" class="dual-sticky-action">
    <button class="secondary-action" type="button" @click="emit('attendance')">
      <PhUsersThree :size="18" />课堂签到
    </button>
    <button class="primary-cta" type="button" @click="emit('record')">
      <PhNotePencil :size="18" />填写记录
    </button>
  </div>
</template>

<style scoped>
.roster-empty-note {
  margin: 0;
  padding: 14px;
  color: var(--muted);
  font-size: 11px;
}
</style>
