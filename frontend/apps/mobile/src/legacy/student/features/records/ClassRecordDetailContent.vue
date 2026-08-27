<script setup lang="ts">
import { PhCalendarBlank, PhClock, PhStar, PhUser } from '@phosphor-icons/vue';
import MediaCarousel, { type CarouselItem } from '@mobile-ui/MediaCarousel.vue';

export interface ClassRecordDetailPresentation {
  title: string;
  date: string;
  trainerName: string;
  durationLabel?: string;
  sessionLabel?: string;
  ratingLabel?: string;
  notes: string;
  nextFocus: string;
  homework: string;
  media: CarouselItem[];
}

defineProps<{ record: ClassRecordDetailPresentation }>();
</script>

<template>
  <section class="record-detail-heading">
    <small>已完成课堂档案</small>
    <h1>{{ record.title }}</h1>
    <span>{{ record.date }} · {{ record.trainerName }}</span>
  </section>
  <MediaCarousel
    v-if="record.media.length"
    :items="record.media"
    :label="`${record.title}课堂媒体`"
    compact
  />
  <section v-else class="personal-media-empty">
    <strong>本次课堂暂无图片或视频</strong>
    <span>教练添加并完成课堂记录后，媒体会在这里同步展示。</span>
  </section>
  <section class="record-facts">
    <div>
      <PhCalendarBlank :size="18" /><span
        >上课日期<strong>{{ record.date }}</strong></span
      >
    </div>
    <div>
      <PhUser :size="18" /><span
        >授课教练<strong>{{ record.trainerName }}</strong></span
      >
    </div>
    <div v-if="record.durationLabel">
      <PhClock :size="18" /><span
        >课程信息<strong>{{ record.durationLabel }}</strong></span
      >
    </div>
    <div v-if="record.sessionLabel">
      <PhStar :size="18" /><span
        >训练阶段<strong>{{ record.sessionLabel }}</strong></span
      >
    </div>
    <div v-if="record.ratingLabel">
      <PhStar :size="18" /><span
        >完成评分<strong>{{ record.ratingLabel }}</strong></span
      >
    </div>
  </section>
  <section class="coach-feedback personal-notes">
    <small>教练公开反馈</small>
    <h2>本次课堂记录</h2>
    <p>{{ record.notes || '本次课堂暂无公开备注。' }}</p>
    <h2>下一阶段重点</h2>
    <p>{{ record.nextFocus || '后续重点将在下一次课堂更新。' }}</p>
    <h2>课后练习</h2>
    <p>{{ record.homework || '本次课程暂无额外课后练习要求。' }}</p>
  </section>
</template>
