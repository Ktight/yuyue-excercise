<script setup lang="ts">
import {
  PhCaretRight,
  PhClock,
  PhMagnifyingGlass,
  PhUsersThree,
} from '@phosphor-icons/vue';
import { computed, ref } from 'vue';
import MobileTopBar from '@mobile-ui/MobileTopBar.vue';
import type { StudentCourse } from '../../model';

const props = defineProps<{ courses: StudentCourse[] }>();
const emit = defineEmits<{
  back: [];
  open: [id: number];
}>();

const query = ref('');
const visibleCourses = computed(() => {
  const normalized = query.value.trim();
  return props.courses.filter(
    (course) => !normalized || `${course.name}${course.coach}${course.category}`.includes(normalized),
  );
});
</script>

<template>
  <MobileTopBar title="课程" @back="emit('back')" />
  <div class="app-scroll content-with-nav">
    <div class="search-row">
      <PhMagnifyingGlass :size="19" />
      <input v-model="query" aria-label="搜索课程" placeholder="搜索课程或教练" />
    </div>
    <section class="course-section-title">
      <div><small>为你推荐</small><strong>本周可预约课程</strong></div>
      <span>{{ visibleCourses.length }} 节</span>
    </section>
    <div class="student-course-list">
      <button
        v-for="course in visibleCourses"
        :key="course.id"
        class="student-course-card"
        type="button"
        @click="emit('open', course.id)"
      >
        <div class="course-date">
          <strong>{{ course.day }}</strong
          ><span>{{ course.weekday }}</span>
        </div>
        <div class="course-main">
          <div>
            <strong>{{ course.name }}</strong
            ><span>{{ course.level }}</span>
          </div>
          <p>{{ course.time }} · {{ course.coach }}</p>
          <small>
            <PhClock :size="14" />{{ course.duration }}分钟 <PhUsersThree :size="14" />剩余
            {{ course.remaining }} 位
          </small>
        </div>
        <PhCaretRight :size="19" />
      </button>
    </div>
  </div>
</template>
