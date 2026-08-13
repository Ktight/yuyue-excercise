<script setup lang="ts">
import { PhCaretRight, PhCheckCircle } from '@phosphor-icons/vue';
import MobileTopBar from '@mobile-ui/MobileTopBar.vue';
import type { StudentClassRecord } from '@api-adapter';

defineProps<{
  officialRecords: StudentClassRecord[];
}>();
const emit = defineEmits<{
  back: [];
  openOfficial: [id: number];
}>();
</script>

<template>
  <MobileTopBar title="我的训练记录" @back="emit('back')" />
  <div class="app-scroll content-with-nav">
    <p class="record-generation-note">
      教练完成课后记录后会形成正式课堂档案；你可以在详情中提交一次课后反馈。
    </p>
    <section class="record-overview">
      <div>
        <span>待反馈</span>
        <strong
          >{{ officialRecords.filter((item) => !item.hasFeedback).length
          }}<small> 次</small></strong
        >
      </div>
      <div>
        <span>课堂档案</span><strong>{{ officialRecords.length }}<small> 次</small></strong>
      </div>
      <div>
        <span>已反馈</span
        ><strong
          >{{ officialRecords.filter((item) => item.hasFeedback).length }}<small> 次</small></strong
        >
      </div>
    </section>
    <section v-if="officialRecords.length" class="record-list">
      <div class="course-section-title">
        <div><small>教练记录</small><strong>正式课堂档案</strong></div>
        <span>{{ officialRecords.length }} 条</span>
      </div>
      <button
        v-for="record in officialRecords"
        :key="`official-${record.id}`"
        type="button"
        @click="emit('openOfficial', record.id)"
      >
        <PhCheckCircle :size="23" weight="fill" />
        <div>
          <span>{{ record.classDate }} · {{ record.trainerName }}</span>
          <strong>{{ record.theme }}</strong>
          <small>第 {{ record.sessionNumber }} 次课</small>
          <span class="record-media-tags">{{ record.hasFeedback ? '已反馈' : '待反馈' }}</span>
          <p>{{ record.homework || '本次课程暂无课后练习要求。' }}</p>
        </div>
        <PhCaretRight :size="18" />
      </button>
    </section>
    <section v-if="!officialRecords.length" class="mobile-empty-state">
      <strong>暂无课堂档案</strong><span>教练完成课后记录后会显示在这里。</span>
    </section>
  </div>
</template>
