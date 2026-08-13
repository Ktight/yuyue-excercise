<script setup lang="ts">
import { PhArrowLeft, PhCalendarBlank, PhCaretRight } from '@phosphor-icons/vue';
import type { TrainerCourse } from '../../model';
defineProps<{ courses: TrainerCourse[] }>();
const emit = defineEmits<{ back: []; openCourse: [id: number] }>();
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
    <p class="student-profile-local-note">
      课程由门店后台统一排课，教练端负责查看、签到与课后记录。
    </p>
    <div class="student-profile-card-list">
      <button
        v-for="course in courses"
        :key="course.id"
        type="button"
        @click="emit('openCourse', course.id)"
      >
        <span class="student-profile-list-icon"><PhCalendarBlank :size="20" /></span>
        <span
          ><strong>{{ course.name }}</strong
          ><small>{{ course.date }} {{ course.time }} · {{ course.room }}</small></span
        ><PhCaretRight :size="18" />
      </button>
    </div>
  </section>
</template>
