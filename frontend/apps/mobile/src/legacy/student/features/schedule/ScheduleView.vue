<script setup lang="ts">
import { PhCalendarBlank, PhCaretRight, PhClock, PhMapPin } from '@phosphor-icons/vue';
import { computed, ref } from 'vue';
import MobileTopBar from '@mobile-ui/MobileTopBar.vue';
import type { MobileAttendance } from '@api-adapter';
import type { StudentCourse } from '../../model';

const props = defineProps<{
  bookedCourseIds: number[];
  courses: StudentCourse[];
  attendances: MobileAttendance[];
  attendanceActionId: number | null;
}>();
const emit = defineEmits<{
  back: [];
  open: [id: number];
  browse: [];
  checkIn: [attendanceId: number];
}>();
type ScheduleFilter = StudentCourse['scheduleState'];
const activeFilter = ref<ScheduleFilter>('upcoming');
const tabs: Array<{ key: ScheduleFilter; label: string }> = [
  { key: 'upcoming', label: '待上课' },
  { key: 'completed', label: '已完成' },
  { key: 'cancelled', label: '已取消' },
];
const bookedCourses = computed(() =>
  props.courses.filter((course) => props.bookedCourseIds.includes(course.id)),
);
const visibleCourses = computed(() =>
  bookedCourses.value.filter((course) => course.scheduleState === activeFilter.value),
);
const countByState = computed(() =>
  bookedCourses.value.reduce(
    (result, course) => {
      result[course.scheduleState] += 1;
      return result;
    },
    { upcoming: 0, completed: 0, cancelled: 0 },
  ),
);
const stateLabel: Record<ScheduleFilter, string> = {
  upcoming: '已预约',
  completed: '已完成',
  cancelled: '已取消',
};
const attendanceBySchedule = computed(
  () => new Map(props.attendances.map((attendance) => [attendance.scheduleId, attendance])),
);
const attendanceLabel: Record<MobileAttendance['status'], string> = {
  checked_in: '已签到',
  present: '已签到',
  late: '迟到签到',
  absent: '等待签到',
  leave: '已请假',
};
</script>

<template>
  <MobileTopBar title="我的日程" @back="emit('back')" />
  <div class="app-scroll content-with-nav">
    <section class="schedule-summary">
      <PhCalendarBlank :size="24" />
      <div>
        <small>我的课程安排</small
        ><strong
          >{{ countByState.upcoming }} 节待上课 · {{ countByState.completed }} 节已完成</strong
        >
      </div>
      <span>7月27日—8月2日</span>
    </section>
    <div class="schedule-tabs">
      <button
        v-for="item in tabs"
        :key="item.key"
        type="button"
        :class="{ 'is-active': activeFilter === item.key }"
        @click="activeFilter = item.key"
      >
        {{ item.label }} {{ countByState[item.key] }}
      </button>
    </div>
    <div class="student-agenda">
      <article v-for="course in visibleCourses" :key="course.id">
        <button type="button" class="agenda-main" @click="emit('open', course.id)">
          <div class="agenda-date">
            <strong>{{ course.day }}</strong
            ><span>{{ course.weekday }}</span>
          </div>
          <div>
            <span class="agenda-status">{{ stateLabel[course.scheduleState] }}</span>
            <strong>{{ course.name }}</strong>
            <small><PhClock :size="14" />{{ course.time }} · {{ course.coach }}</small>
            <small><PhMapPin :size="14" />{{ course.room }}</small>
          </div>
          <PhCaretRight :size="19" />
        </button>
        <div v-if="attendanceBySchedule.get(course.id)" class="student-check-in">
          <span>{{ attendanceLabel[attendanceBySchedule.get(course.id)!.status] }}</span>
          <button
            v-if="attendanceBySchedule.get(course.id)!.status === 'absent'"
            type="button"
            :disabled="attendanceActionId !== null"
            @click="emit('checkIn', attendanceBySchedule.get(course.id)!.id)"
          >
            {{
              attendanceActionId === attendanceBySchedule.get(course.id)!.id
                ? '签到中…'
                : '本人签到'
            }}
          </button>
        </div>
      </article>
    </div>
    <section v-if="!visibleCourses.length" class="mobile-empty-state">
      <strong>暂无{{ tabs.find((item) => item.key === activeFilter)?.label }}课程</strong>
      <span>课程状态发生变化后会自动归入对应分类。</span>
    </section>
    <button class="outline-button schedule-more" type="button" @click="emit('browse')">
      继续预约课程
    </button>
  </div>
</template>
