<script setup lang="ts">
import { computed, onMounted, ref } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { AppEmpty, AppError, AppLoading, AppPage, confirmAction } from '@/app/components';
import { bookSchedule } from '@/features/bookings';
import { fetchSchedule } from '@/features/schedules/api';
import type { Schedule } from '@/features/schedules/model';
import { getErrorMessage } from '@/shared/api';

const route = useRoute();
const router = useRouter();
const course = ref<Schedule | null>(null);
const loading = ref(true);
const booking = ref(false);
const error = ref('');
const actionError = ref('');
const notice = ref('');
const scheduleId = computed(() => Number(route.params.id));

async function load() {
  loading.value = true;
  error.value = '';
  if (!Number.isInteger(scheduleId.value) || scheduleId.value <= 0) {
    error.value = '课程地址无效';
    loading.value = false;
    return;
  }
  try {
    course.value = await fetchSchedule(scheduleId.value);
  } catch (cause) {
    error.value = getErrorMessage(cause, '课程详情加载失败');
  } finally {
    loading.value = false;
  }
}

async function submitBooking() {
  if (
    !course.value ||
    booking.value ||
    !(await confirmAction({
      title: '确认预约',
      message: `确认预约“${course.value.courseTemplateName}”吗？预约后将占用课程名额。`,
      confirmText: '确认预约',
    }))
  )
    return;
  booking.value = true;
  actionError.value = '';
  notice.value = '';
  try {
    await bookSchedule(course.value.id);
    notice.value = '预约成功，可在“我的日程”查看';
  } catch (cause) {
    actionError.value = getErrorMessage(
      cause,
      '预约失败，请检查会员资格、剩余名额、预约截止时间或日程冲突',
    );
  } finally {
    booking.value = false;
  }
}

onMounted(load);
</script>

<template>
  <AppPage title="课程详情">
    <template #header-extra>
      <button class="back" type="button" @click="router.push('/student/courses')">返回课程</button>
    </template>
    <AppLoading v-if="loading" />
    <AppError v-else-if="error" :message="error" show-retry @retry="load" />
    <AppEmpty v-else-if="!course" description="课程不存在或已下架" />
    <article v-else class="detail">
      <header>
        <p class="eyebrow">{{ course.courseDate }} · {{ course.startTime.slice(0, 5) }}</p>
        <h2>{{ course.courseTemplateName }}</h2>
        <span :class="['status', `status--${course.status}`]">
          {{
            course.status === 'published'
              ? '可预约'
              : course.status === 'completed'
                ? '已结束'
                : '已取消'
          }}
        </span>
      </header>
      <dl>
        <div>
          <dt>训练师</dt>
          <dd>{{ course.trainerName }}</dd>
        </div>
        <div>
          <dt>上课时间</dt>
          <dd>
            {{ course.courseDate }} {{ course.startTime.slice(0, 5) }}–{{
              course.endTime.slice(0, 5)
            }}
          </dd>
        </div>
        <div>
          <dt>上课地点</dt>
          <dd>{{ course.roomName }}</dd>
        </div>
        <div>
          <dt>课程容量</dt>
          <dd>{{ course.capacity }} 人</dd>
        </div>
        <div>
          <dt>剩余名额</dt>
          <dd>{{ course.remainingCapacity }} 人</dd>
        </div>
        <div>
          <dt>预约截止</dt>
          <dd>
            {{
              course.bookingDeadline
                ? new Date(course.bookingDeadline).toLocaleString()
                : '开课前均可预约'
            }}
          </dd>
        </div>
      </dl>
      <p v-if="notice" class="notice" role="status">{{ notice }}</p>
      <p v-if="actionError" class="error" role="alert">{{ actionError }}</p>
      <button
        class="book"
        :disabled="booking || course.status !== 'published' || course.remainingCapacity <= 0"
        @click="submitBooking"
      >
        {{
          booking
            ? '预约中…'
            : course.remainingCapacity <= 0
              ? '名额已满'
              : course.status !== 'published'
                ? '暂不可预约'
                : '立即预约'
        }}
      </button>
    </article>
  </AppPage>
</template>

<style scoped>
.back {
  padding: var(--space-2) var(--space-3);
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-button);
}
.detail {
  max-width: 760px;
  padding: var(--space-6);
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-card);
}
.detail header {
  position: relative;
  padding-right: 90px;
}
.detail h2 {
  margin: var(--space-2) 0 var(--space-5);
}
.eyebrow {
  color: var(--color-brand);
  font-weight: var(--font-semibold);
}
.status {
  position: absolute;
  top: 0;
  right: 0;
  padding: var(--space-1) var(--space-2);
  border-radius: var(--radius-pill);
  background: var(--color-brand-light);
}
dl {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: var(--space-4);
}
dl div {
  padding: var(--space-3);
  background: var(--color-background);
  border-radius: var(--radius-md);
}
dt {
  color: var(--color-text-secondary);
  font-size: var(--text-sm);
}
dd {
  margin: var(--space-1) 0 0;
  font-weight: var(--font-medium);
}
.book {
  width: 100%;
  min-height: 48px;
  margin-top: var(--space-5);
  color: var(--color-text-inverse);
  background: var(--color-brand);
  border: 0;
  border-radius: var(--radius-button);
}
.notice {
  color: var(--color-success);
}
.error {
  color: var(--color-danger);
}
@media (max-width: 640px) {
  .detail {
    border-right: 0;
    border-left: 0;
    border-radius: 0;
  }
  dl {
    grid-template-columns: 1fr;
  }
}
</style>
