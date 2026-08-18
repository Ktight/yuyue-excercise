<script setup lang="ts">
import { useRouter } from 'vue-router'
import { PhCaretRight, PhUploadSimple } from '@phosphor-icons/vue'
import type { TrainingRecord } from '@newyoga/api-client'
import { formatDateTime } from '../utils/format'

withDefaults(defineProps<{
  records: TrainingRecord[]
  eyebrow?: string
  title?: string
  description?: string
  emptyText?: string
}>(), {
  eyebrow: 'TRAINING RECORDS',
  title: '训练记录',
  description: '训练记录按会员和课程关联展示。',
  emptyText: '暂无训练记录',
})

const router = useRouter()

function openRecord(recordId: string) {
  router.push(`/training-records/${recordId}`)
}
</script>

<template>
  <section class="panel coach-records-panel member-records-panel">
    <div class="panel-title">
      <div>
        <p class="eyebrow">{{ eyebrow }}</p>
        <h2>{{ title }}</h2>
        <p>{{ description }}</p>
      </div>
      <span class="record-count">{{ records.length }} 条</span>
    </div>

    <div v-if="records.length" class="coach-record-grid member-record-grid">
      <article
        v-for="record in records"
        :key="record.id"
        tabindex="0"
        @click="openRecord(record.id)"
        @keydown.enter="openRecord(record.id)"
      >
        <div class="coach-record-cover">
          <template v-if="record.media[0]">
            <img
              v-if="record.media[0].media_type === 'image'"
              :src="record.media[0].access_url"
              :alt="record.media[0].original_filename"
            />
            <video v-else :src="record.media[0].access_url" muted preload="metadata"></video>
            <span>{{ record.media.length }} 个媒体</span>
          </template>
          <span v-else class="no-record-media"><PhUploadSimple :size="21" />暂无媒体</span>
        </div>
        <div class="coach-record-body">
          <time>{{ formatDateTime(record.starts_at) }}</time>
          <h3>{{ record.member_name }}</h3>
          <p>{{ record.action_teaching || record.exercise_rationale || '本节训练记录' }}</p>
          <footer>
            <span>{{ record.coach_name }} · {{ record.venue_name }}</span>
            <button type="button">查看记录<PhCaretRight :size="14" /></button>
          </footer>
        </div>
      </article>
    </div>
    <p v-else class="empty">{{ emptyText }}</p>
  </section>
</template>
