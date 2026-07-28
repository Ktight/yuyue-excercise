<script setup lang="ts">
import { onMounted, ref } from 'vue';
import { useRouter } from 'vue-router';
import { AppEmpty, AppError, AppLoading, AppPage, confirmAction } from '@/app/components';
import { bookSchedule } from '@/features/bookings';
import { fetchSchedules } from '@/features/schedules/api';
import {
  StudentCourseFilters,
  type StudentCourseFilterValue,
  type StudentCourseStoreOption,
} from '@/features/schedules/components';
import type { Schedule } from '@/features/schedules/model';
import { collectPaginatedItems, getErrorMessage } from '@/shared/api';
import { toLocalDateInputValue } from '@/shared/date';

const router = useRouter();
const items = ref<Schedule[]>([]),
  stores = ref<StudentCourseStoreOption[]>([]),
  loading = ref(true),
  error = ref(''),
  notice = ref(''),
  bookingId = ref<number | null>(null);

function initialFilters(): StudentCourseFilterValue {
  return { dateFrom: toLocalDateInputValue(), dateTo: '' };
}

const filters = ref<StudentCourseFilterValue>(initialFilters());

async function load() {
  loading.value = true;
  error.value = '';
  try {
    const courses = await collectPaginatedItems((page, pageSize) =>
      fetchSchedules({
        status: 'published',
        page,
        pageSize,
        dateFrom: filters.value.dateFrom || undefined,
        dateTo: filters.value.dateTo || undefined,
        storeId: filters.value.storeId,
        courseType: filters.value.courseType,
      }),
    );
    items.value = courses;
    stores.value = [...new Set(courses.map((course) => course.storeId))].map((id) => ({
      id,
      name: `门店 ${id}`,
    }));
  } catch (cause) {
    error.value = getErrorMessage(cause, '可预约课程加载失败');
  } finally {
    loading.value = false;
  }
}

function resetFilters() {
  filters.value = initialFilters();
  void load();
}

async function book(item: Schedule) {
  if (
    bookingId.value !== null ||
    !(await confirmAction({
      title: '确认预约',
      message: `确认预约“${item.courseTemplateName}”？预约后将占用课程名额。`,
      confirmText: '确认预约',
    }))
  )
    return;
  bookingId.value = item.id;
  error.value = '';
  notice.value = '';
  try {
    await bookSchedule(item.id);
    notice.value = `已预约 ${item.courseTemplateName}`;
  } catch (cause) {
    error.value = getErrorMessage(cause, '预约失败，请检查会员资格、容量或时间冲突');
  } finally {
    bookingId.value = null;
  }
}
onMounted(load);
</script>
<template>
  <AppPage title="发现课程">
    <p class="intro">按门店、课程类型和日期查找课程；预约结果可在“我的日程”中查看。</p>
    <StudentCourseFilters
      v-model="filters"
      :stores="stores"
      :disabled="loading"
      @submit="load"
      @reset="resetFilters"
    />
    <p v-if="notice" role="status">{{ notice }}</p>
    <AppLoading v-if="loading" /><AppError
      v-else-if="error"
      :message="error"
      show-retry
      @retry="load"
    /><AppEmpty v-else-if="!items.length" description="暂时没有可预约课程" />
    <section v-else class="course-grid">
      <article v-for="item in items" :key="item.id" class="course-card">
        <span class="course-card__date"
          >{{ item.courseDate }} · {{ item.startTime.slice(0, 5) }}</span
        >
        <h2>{{ item.courseTemplateName }}</h2>
        <p>{{ item.trainerName }} · {{ item.roomName }}</p>
        <p>剩余 {{ item.remainingCapacity }} / {{ item.capacity }} 个名额</p>
        <div class="course-card__actions">
          <button class="secondary" @click="router.push(`/student/courses/${item.id}`)">
            查看详情
          </button>
          <button :disabled="bookingId !== null || item.remainingCapacity <= 0" @click="book(item)">
            {{
              bookingId === item.id
                ? '预约中…'
                : item.remainingCapacity <= 0
                  ? '已满员'
                  : '立即预约'
            }}
          </button>
        </div>
      </article>
    </section>
  </AppPage>
</template>
<style scoped>
.intro {
  color: var(--color-text-secondary);
}
.course-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
  gap: var(--space-4);
}
.course-card {
  padding: var(--space-5);
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-card);
}
.course-card h2 {
  margin: var(--space-3) 0;
}
.course-card p {
  color: var(--color-text-secondary);
}
.course-card__date {
  color: var(--color-brand);
  font-weight: var(--font-semibold);
}
.course-card button {
  flex: 1;
  padding: var(--space-3);
  color: var(--color-text-inverse);
  background: var(--color-brand);
  border: 0;
  border-radius: var(--radius-button);
}
.course-card__actions {
  display: flex;
  gap: var(--space-2);
}
.course-card .secondary {
  color: var(--color-brand);
  background: var(--color-surface);
  border: 1px solid var(--color-brand);
}
@media (max-width: 640px) {
  .intro {
    padding: 0 var(--space-4);
  }
  .course-grid {
    grid-template-columns: 1fr;
    padding: 0 var(--space-4);
  }
}
</style>
