<script setup lang="ts">
import { computed } from 'vue';
import { PhCaretRight, PhCheckCircle, PhNotePencil, PhUsersThree } from '@phosphor-icons/vue';
import MobileTopBar from '@mobile-ui/MobileTopBar.vue';
import type { TrainerCourse, TrainerRecord } from '../../model';

const props = defineProps<{
  courseId: number;
  courses: TrainerCourse[];
  records: TrainerRecord[];
}>();
const emit = defineEmits<{
  back: [];
  open: [record: TrainerRecord];
  create: [memberId: number];
}>();

const course = computed(() => props.courses.find((item) => item.id === props.courseId));
const members = computed(() =>
  (course.value?.studentIds ?? []).map((id, index) => ({
    id,
    name: course.value?.studentNames[index] ?? `会员 #${id}`,
    record: props.records.find(
      (item) => item.courseId === props.courseId && item.studentId === id,
    ),
  })),
);
</script>

<template>
  <MobileTopBar title="选择填写会员" @back="emit('back')" />
  <div class="app-scroll content-with-nav">
    <section v-if="course" class="form-course-summary">
      <small>{{ course.date }} {{ course.time }} · {{ course.room }}</small>
      <strong>{{ course.name }}</strong>
      <span><PhUsersThree :size="14" /> {{ members.length }} 位参课会员</span>
    </section>

    <section class="record-task-card">
      <PhNotePencil :size="24" />
      <div>
        <small>分别填写</small>
        <strong>请选择本次要记录的会员</strong>
      </div>
    </section>

    <div class="trainer-record-list">
      <button
        v-for="member in members"
        :key="member.id"
        type="button"
        @click="member.record ? emit('open', member.record) : emit('create', member.id)"
      >
        <PhCheckCircle v-if="member.record?.tone === 'done'" :size="22" weight="fill" />
        <PhNotePencil v-else :size="22" />
        <div>
          <strong>{{ member.name }}</strong>
          <small>会员 #{{ member.id }} · {{ member.record ? '已有教学记录' : '尚未填写' }}</small>
        </div>
        <span :class="`record-state record-state--${member.record?.tone ?? 'pending'}`">
          {{ member.record?.status ?? '待填写' }}
        </span>
        <PhCaretRight :size="18" />
      </button>
    </div>

    <section v-if="!members.length" class="mobile-empty-state">
      <strong>本节课程没有会员名单</strong>
      <span>请先让后台补全参课会员，再填写教学记录。</span>
    </section>
  </div>
</template>
