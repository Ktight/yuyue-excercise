<script setup lang="ts">
import { PhArrowLeft, PhCaretRight, PhClipboardText } from '@phosphor-icons/vue';
import type { TrainerRecord } from '../../model';
defineProps<{ records: TrainerRecord[] }>();
const emit = defineEmits<{ back: []; openRecord: [id: number] }>();
</script>

<template>
  <section class="student-profile-subpage">
    <header class="student-profile-page-header">
      <button type="button" aria-label="返回" @click="emit('back')">
        <PhArrowLeft :size="24" />
      </button>
      <h1>教学动态</h1>
      <span />
    </header>
    <div class="student-profile-filter-row">
      <button class="is-active" type="button">全部</button><button type="button">待填写</button
      ><button type="button">已完成</button>
    </div>
    <div class="student-profile-card-list">
      <button
        v-for="record in records"
        :key="record.id"
        type="button"
        @click="emit('openRecord', record.id)"
      >
        <span class="student-profile-list-icon"><PhClipboardText :size="20" /></span>
        <span
          ><strong>{{ record.name }}</strong
          ><small>{{ record.date }} · {{ record.status }}</small></span
        ><PhCaretRight :size="18" />
      </button>
    </div>
  </section>
</template>
