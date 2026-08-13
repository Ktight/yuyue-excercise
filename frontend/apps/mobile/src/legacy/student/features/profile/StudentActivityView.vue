<script setup lang="ts">
import { PhArrowLeft, PhImage, PhPlay, PhVideoCamera } from '@phosphor-icons/vue';
import { computed, ref } from 'vue';
import type { TrainingRecord } from '../../model';

const props = defineProps<{ records: TrainingRecord[] }>();
const emit = defineEmits<{ back: []; openRecord: [id: number] }>();
const filter = ref<'all' | 'image' | 'video'>('all');
const visible = computed(() => {
  const selected = filter.value;
  return selected === 'all'
    ? props.records
    : props.records.filter((record) => record.mediaKinds.includes(selected));
});
</script>

<template>
  <section class="student-profile-subpage">
    <header class="student-profile-page-header">
      <button type="button" aria-label="返回" @click="emit('back')">
        <PhArrowLeft :size="24" />
      </button>
      <h1>我的动态</h1>
      <span />
    </header>
    <div class="student-profile-filter-row">
      <button :class="{ 'is-active': filter === 'all' }" type="button" @click="filter = 'all'">
        全部
      </button>
      <button :class="{ 'is-active': filter === 'image' }" type="button" @click="filter = 'image'">
        <PhImage :size="16" /> 有图片
      </button>
      <button :class="{ 'is-active': filter === 'video' }" type="button" @click="filter = 'video'">
        <PhVideoCamera :size="16" /> 有视频
      </button>
    </div>
    <div class="student-profile-card-list">
      <button
        v-for="record in visible"
        :key="record.id"
        type="button"
        @click="emit('openRecord', record.id)"
      >
        <span class="student-profile-list-icon"><PhPlay :size="20" weight="fill" /></span>
        <span
          ><strong>{{ record.name }}</strong
          ><small>{{ record.date }} · {{ record.duration }} 分钟 · {{ record.source }}</small></span
        >
      </button>
    </div>
    <p v-if="!visible.length" class="student-profile-empty">当前筛选下还没有训练动态</p>
  </section>
</template>
