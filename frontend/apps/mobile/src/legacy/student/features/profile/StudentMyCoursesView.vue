<script setup lang="ts">
import { PhArrowLeft, PhCalendarBlank, PhCaretRight } from '@phosphor-icons/vue';
import { computed, ref } from 'vue';
import type { StudentCourse } from '../../model';

const props = defineProps<{ courses: StudentCourse[]; bookedCourseIds: number[] }>();
const emit = defineEmits<{ back: []; openCourse: [id: number] }>();
const filter = ref<'all' | 'upcoming' | 'completed'>('all');
const visible = computed(() =>
  props.courses.filter((course) => {
    if (!props.bookedCourseIds.includes(course.id) && course.scheduleState !== 'completed')
      return false;
    return filter.value === 'all' || course.scheduleState === filter.value;
  }),
);
</script>

<template>
  <section class="student-profile-subpage">
    <header class="student-profile-page-header">
      <button type="button" aria-label="返回" @click="emit('back')">
        <PhArrowLeft :size="24" />
      </button>
      <h1>我的课程</h1>
      <span />
    </header>
    <div class="student-profile-filter-row">
      <button :class="{ 'is-active': filter === 'all' }" type="button" @click="filter = 'all'">
        全部
      </button>
      <button
        :class="{ 'is-active': filter === 'upcoming' }"
        type="button"
        @click="filter = 'upcoming'"
      >
        待上课
      </button>
      <button
        :class="{ 'is-active': filter === 'completed' }"
        type="button"
        @click="filter = 'completed'"
      >
        已完成
      </button>
    </div>
    <div class="student-profile-card-list">
      <button
        v-for="course in visible"
        :key="course.id"
        type="button"
        @click="emit('openCourse', course.id)"
      >
        <span class="student-profile-list-icon"><PhCalendarBlank :size="21" /></span>
        <span>
          <strong>{{ course.name }}</strong>
          <small
            >{{ course.date }} {{ course.time }} · {{ course.coach }} · {{ course.room }}</small
          >
        </span>
        <PhCaretRight :size="18" />
      </button>
    </div>
    <p v-if="!visible.length" class="student-profile-empty">这里还没有对应课程</p>
  </section>
</template>
