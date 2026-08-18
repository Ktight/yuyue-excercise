<script setup lang="ts">
import { PhCalendarBlank, PhClock, PhImages, PhMapPin, PhUser, PhUsersThree } from '@phosphor-icons/vue';
import { computed } from 'vue';
import MediaCarousel, { type CarouselItem } from '@mobile-ui/MediaCarousel.vue';
import MobileTopBar from '@mobile-ui/MobileTopBar.vue';
import { findOrFirst } from '@mobile-ui/collection';
import type { StudentCourse } from '../../model';

const props = defineProps<{ courseId: number; booked: boolean; courses: StudentCourse[] }>();
const emit = defineEmits<{ back: []; book: [id: number]; cancel: [id: number] }>();

const course = computed(() =>
  findOrFirst(props.courses, (item) => item.id === props.courseId, 'COURSE'),
);
const canManageBooking = computed(() => course.value.scheduleState === 'upcoming');
const media = computed<CarouselItem[]>(() =>
  course.value.mediaItems.map((item) => ({
    src: item.src,
    alt: item.alt,
    caption: item.caption,
    kind: item.kind,
  })),
);
</script>

<template>
  <MobileTopBar title="课程详情" @back="emit('back')" />
  <div class="app-scroll course-detail-scroll">
    <section class="course-detail-hero">
      <span>{{ course.category }} · {{ course.level }}</span>
      <h1>{{ course.name }}</h1>
      <p>{{ course.summary }}</p>
    </section>
    <MediaCarousel
      v-if="media.length"
      :items="media"
      :label="`${course.name}课程训练影像`"
    />
    <section v-else class="media-empty" aria-label="课程训练影像空状态">
      <PhImages :size="22" />
      <strong>暂无课程影像</strong>
      <span>门店尚未上传该课程的图片或视频。当前信息来自本人可见的正式排课。</span>
    </section>
    <section class="course-facts">
      <div>
        <PhCalendarBlank :size="20" /><span
          >上课日期<strong>{{ course.date }} {{ course.weekday }}</strong></span
        >
      </div>
      <div>
        <PhClock :size="20" /><span
          >上课时间<strong>{{ course.time }} · {{ course.duration }}分钟</strong></span
        >
      </div>
      <div>
        <PhMapPin :size="20" /><span
          >上课地点<strong>{{ course.room }}</strong></span
        >
      </div>
      <div>
        <PhUser :size="20" /><span
          >授课教练<strong>{{ course.coach }}</strong></span
        >
      </div>
      <div>
        <PhUsersThree :size="20" /><span
          >剩余名额<strong>{{ course.remaining }} / {{ course.capacity }} 人</strong></span
        >
      </div>
    </section>
    <section class="course-intro">
      <h2>课程介绍</h2>
      <p>{{ course.description }}</p>
      <h2>练习提醒</h2>
      <p>{{ course.practiceReminder }}</p>
    </section>
  </div>
  <div class="sticky-action">
    <div><small>消耗课时</small><strong>1 课时</strong></div>
    <button
      type="button"
      :disabled="!canManageBooking"
      :class="booked ? 'booked-button' : 'primary-cta'"
      @click="booked ? emit('cancel', course.id) : emit('book', course.id)"
    >
      {{
        course.scheduleState === 'completed'
          ? '课程已完成'
          : course.scheduleState === 'cancelled'
            ? '课程已取消'
            : booked
              ? '取消预约'
              : '立即预约'
      }}
    </button>
  </div>
</template>

<style scoped>
.course-detail-hero > * { animation: course-rise .42s cubic-bezier(.22,1,.36,1) both; }
.course-detail-hero > span { animation-delay: .03s; }
.course-detail-hero h1 { animation-delay: .08s; }
.course-detail-hero p { animation-delay: .13s; }
.media-carousel,.media-empty { animation: course-rise .42s .16s cubic-bezier(.22,1,.36,1) both; }
.course-facts > div { animation: fact-in .34s cubic-bezier(.22,1,.36,1) both; }
.course-facts > div:nth-child(1) { animation-delay: .19s; }
.course-facts > div:nth-child(2) { animation-delay: .23s; }
.course-facts > div:nth-child(3) { animation-delay: .27s; }
.course-facts > div:nth-child(4) { animation-delay: .31s; }
.course-facts > div:nth-child(5) { animation-delay: .35s; }
.course-intro { animation: course-rise .4s .35s cubic-bezier(.22,1,.36,1) both; }
.sticky-action { animation: sticky-in .35s .22s cubic-bezier(.22,1,.36,1) both; }
.sticky-action button { transition: transform .16s ease,box-shadow .16s ease,background .16s ease; }
.sticky-action button:not(:disabled):active { transform: scale(.97); }
@keyframes course-rise { from { opacity:0; transform:translateY(12px); } to { opacity:1; transform:none; } }
@keyframes fact-in { from { opacity:0; transform:translateX(10px); } to { opacity:1; transform:none; } }
@keyframes sticky-in { from { opacity:0; transform:translateY(100%); } to { opacity:1; transform:none; } }
@media (prefers-reduced-motion: reduce) {
  .course-detail-hero > *,.media-carousel,.media-empty,.course-facts > div,.course-intro,.sticky-action { animation:none; }
  .sticky-action button { transition:none; }
}
</style>
