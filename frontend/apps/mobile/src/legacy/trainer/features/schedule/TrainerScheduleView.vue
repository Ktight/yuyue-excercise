<script setup lang="ts">
import {
  PhCalendarBlank,
  PhCaretRight,
  PhClock,
  PhMapPin,
  PhUsersThree,
} from '@phosphor-icons/vue';
import { computed, ref, watch } from 'vue';
import MobileTopBar from '@mobile-ui/MobileTopBar.vue';
import type { TrainerCourse } from '../../model';

const props = defineProps<{ courses: TrainerCourse[] }>();
const emit = defineEmits<{ back: []; open: [id: number] }>();
const activeDate = ref('');
const dateOptions = computed(() =>
  [...new Set(props.courses.map((course) => course.date))].sort().map((date) => {
    const value = new Date(`${date}T00:00:00+08:00`);
    return {
      key: date,
      day: new Intl.DateTimeFormat('zh-CN', { weekday: 'short' }).format(value),
      date: String(value.getDate()).padStart(2, '0'),
    };
  }),
);
const filteredCourses = computed(() =>
  props.courses.filter((course) => !activeDate.value || course.date === activeDate.value),
);

watch(
  dateOptions,
  (options) => {
    if (!options.some((item) => item.key === activeDate.value)) {
      activeDate.value = options[0]?.key ?? '';
    }
  },
  { immediate: true },
);
</script>

<template>
  <MobileTopBar title="我的课表" @back="emit('back')" />
  <div class="app-scroll content-with-nav">
    <section class="schedule-date">
      <div><small>本周课程</small><strong>7月27日—8月2日</strong></div>
      <PhCalendarBlank :size="22" />
    </section>
    <div class="chips schedule-chips">
      <button
        v-for="item in dateOptions"
        :key="item.key"
        type="button"
        :class="{ 'is-active': activeDate === item.key }"
        @click="activeDate = item.key"
      >
        {{ item.day }} {{ item.date }}
      </button>
    </div>
    <section class="assigned-notice">
      课程由门店后台统一排课；点击课程可查看课堂信息、学员名单和课后记录入口。
    </section>
    <div class="schedule-list">
      <button
        v-for="course in filteredCourses"
        :key="course.id"
        class="schedule-row"
        type="button"
        @click="emit('open', course.id)"
      >
        <div class="schedule-time">
          <strong>{{ course.time }}</strong
          ><span>{{ course.endTime }}</span>
        </div>
        <div class="schedule-copy">
          <div>
            <strong>{{ course.name }}</strong>
            <span :class="`course-state course-state--${course.stateTone}`">{{
              course.state
            }}</span>
          </div>
          <small><PhMapPin :size="14" />{{ course.room }}</small>
          <small>
            <PhClock :size="14" />{{ course.duration }}分钟 <PhUsersThree :size="14" />{{
              course.booked
            }}/{{ course.capacity }}人
          </small>
        </div>
        <PhCaretRight :size="19" />
      </button>
    </div>
    <section v-if="!filteredCourses.length" class="mobile-empty-state">
      <strong>当天暂无排课</strong><span>课程由门店后台统一安排。</span>
    </section>
  </div>
</template>
