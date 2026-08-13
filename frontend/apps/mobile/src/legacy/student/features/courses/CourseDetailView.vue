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
      :label="`${course.name}课程图片`"
    />
    <section v-else class="media-empty" aria-label="课程封面空状态">
      <PhImages :size="22" />
      <strong>暂无课程封面</strong>
      <span>门店尚未上传该课程的图片或视频。当前展示的信息均来自正式排课数据。</span>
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
      <p>请提前 10 分钟到店，穿着舒适运动服并自备饮水。开课前 2 小时内取消将按门店规则处理。</p>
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
