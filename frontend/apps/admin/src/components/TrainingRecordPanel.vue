<script setup lang="ts">
import { PhSpinnerGap } from '@phosphor-icons/vue'
import type { Course, TrainingRecord } from '@newyoga/api-client'
import MediaGallery from './MediaGallery.vue'

defineProps<{ course: Course; record: TrainingRecord | null; loading?: boolean }>()
</script>

<template>
  <section class="panel training-record-panel">
    <div class="panel-title">
      <div>
        <p class="eyebrow">TRAINING RECORD</p>
        <h2>训练记录</h2>
        <p>后台只读展示课程对应的训练内容和媒体资料。</p>
      </div>
      <span v-if="record" class="record-count">记录 #{{ record.id }}</span>
    </div>

    <div v-if="loading" class="record-state"><PhSpinnerGap :size="22" class="spin" />正在读取训练记录…</div>
    <div v-else-if="record" class="record-content">
      <div class="record-copy-grid">
        <article><span>动作教学</span><p>{{ record.action_teaching || '未填写' }}</p></article>
        <article><span>练习原理</span><p>{{ record.exercise_rationale || '未填写' }}</p></article>
        <article><span>饮食指导</span><p>{{ record.diet_guidance || '未填写' }}</p></article>
        <article><span>完成情况</span><p>{{ record.completion_notes || '未填写' }}</p></article>
        <article><span>后续建议</span><p>{{ record.follow_up_advice || '未填写' }}</p></article>
      </div>

      <div class="record-media-head">
        <div><h3>训练图片与视频</h3><p>已上传的媒体会同步展示在会员端和教练端。</p></div>
      </div>
      <MediaGallery :items="record.media" empty-text="尚未上传训练图片或视频" />
    </div>

    <div v-else class="record-state empty-record">
      <strong>尚未建立训练记录</strong>
      <p>后台仅展示已经存在的记录，不提供创建、编辑或媒体上传入口。</p>
    </div>
  </section>
</template>
