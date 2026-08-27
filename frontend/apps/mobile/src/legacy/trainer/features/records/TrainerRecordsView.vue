<script setup lang="ts">
import {
  PhCaretRight,
  PhCheckCircle,
  PhClock,
  PhNotePencil,
  PhWarningCircle,
} from '@phosphor-icons/vue';
import MobileTopBar from '@mobile-ui/MobileTopBar.vue';
import { computed, ref } from 'vue';
import type { TrainerCourse, TrainerRecord } from '../../model';
import { missingRecordMemberCount } from '../../recordWorkflow';

const props = defineProps<{ records: TrainerRecord[]; selectableCourses: TrainerCourse[] }>();
const emit = defineEmits<{
  back: [];
  open: [record: TrainerRecord];
  create: [courseId: number];
}>();
const activeFilter = ref<'all' | 'pending' | 'done'>('all');
const visibleRecords = computed(() =>
  props.records.filter(
    (record) => activeFilter.value === 'all' || record.tone === activeFilter.value,
  ),
);
const pendingCount = computed(
  () =>
    props.selectableCourses.reduce(
      (total, course) => total + missingRecordMemberCount(course, props.records),
      0,
    ) +
    props.records.filter((record) => record.tone === 'pending').length,
);
const doneCount = computed(() => props.records.filter((record) => record.tone === 'done').length);
const totalCount = computed(() => props.records.length + props.selectableCourses.length);
const completionRate = computed(() =>
  totalCount.value ? Math.round((doneCount.value / totalCount.value) * 100) : 0,
);
</script>

<template>
  <MobileTopBar title="教学记录" @back="emit('back')" />
  <div class="app-scroll content-with-nav">
    <section class="record-task-card">
      <PhWarningCircle :size="24" />
      <div>
        <small>待处理</small><strong>{{ pendingCount }} 节课程需要填写课后记录</strong>
      </div>
      <span>今日</span>
    </section>
    <section class="trainer-record-overview">
      <div>
        <span>当前记录</span><strong>{{ records.length }}节</strong>
      </div>
      <div>
        <span>记录完成率</span><strong>{{ completionRate }}%</strong>
      </div>
      <div>
        <span>覆盖学员</span
        ><strong>{{ records.reduce((total, record) => total + record.students, 0) }}人次</strong>
      </div>
    </section>
    <div class="schedule-tabs">
      <button
        type="button"
        :class="{ 'is-active': activeFilter === 'all' }"
        @click="activeFilter = 'all'"
      >
        全部 {{ totalCount }}
      </button>
      <button
        type="button"
        :class="{ 'is-active': activeFilter === 'pending' }"
        @click="activeFilter = 'pending'"
      >
        待填写 {{ pendingCount }}
      </button>
      <button
        type="button"
        :class="{ 'is-active': activeFilter === 'done' }"
        @click="activeFilter = 'done'"
      >
        已完成 {{ doneCount }}
      </button>
    </div>
    <div class="trainer-record-list">
      <button
        v-for="course in activeFilter === 'all' || activeFilter === 'pending'
          ? selectableCourses
          : []"
        :key="`course-${course.id}`"
        type="button"
        @click="emit('create', course.id)"
      >
        <PhNotePencil :size="22" />
        <div>
          <strong>{{ course.name }}</strong>
          <small>
            <PhClock :size="13" />{{ course.date }} {{ course.time }} ·
            {{ missingRecordMemberCount(course, records) }}位会员待填写
          </small>
        </div>
        <span class="record-state record-state--pending">待填写</span>
        <PhCaretRight :size="18" />
      </button>
      <button
        v-for="record in visibleRecords"
        :key="record.id"
        type="button"
        @click="emit('open', record)"
      >
        <PhCheckCircle v-if="record.tone === 'done'" :size="22" weight="fill" />
        <PhNotePencil v-else :size="22" />
        <div>
          <strong>{{ record.name }}</strong
          ><small
            ><PhClock :size="13" />{{ record.date }} {{ record.time }} ·
            {{ record.students }}位学员</small
          >
        </div>
        <span :class="`record-state record-state--${record.tone}`">{{ record.status }}</span>
        <PhCaretRight :size="18" />
      </button>
    </div>
    <section
      v-if="
        !visibleRecords.length &&
        !((activeFilter === 'all' || activeFilter === 'pending') && selectableCourses.length)
      "
      class="mobile-empty-state"
    >
      <strong>当前状态没有记录</strong><span>切换其他状态可查看全部教学记录。</span>
    </section>
  </div>
</template>
