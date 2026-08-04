<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue';
import {
  checkInAttendance,
  confirmAttendance,
  fetchAttendances,
  fetchAttendanceStats,
} from '@/features/attendance/api';
import type { Attendance, AttendanceStats } from '@/features/attendance/model';
import { AttendanceCard, AttendanceStatsCard } from '@/features/attendance/components';
import { useAuthStore } from '@/features/auth';
import { ScheduleSelect } from '@/features/schedules';
import { AppPage, AppLoading, AppEmpty, AppError, AppPagination } from '@/app/components';
import { getErrorMessage } from '@/shared/api';
const auth = useAuthStore(),
  staff = computed(() => auth.userRole !== 'student');
const items = ref<Attendance[]>([]),
  stats = ref<AttendanceStats | null>(null),
  scheduleId = ref<number>(),
  loading = ref(true),
  error = ref(''),
  notice = ref(''),
  actionError = ref(''),
  pendingAction = ref(''),
  page = ref(1),
  total = ref(0);
const pageSize = 20;
async function load() {
  loading.value = true;
  error.value = '';
  try {
    const result = await fetchAttendances({
      page: page.value,
      pageSize,
      scheduleId: scheduleId.value,
    });
    items.value = result.items;
    total.value = result.total;
    if (auth.userRole === 'student' && auth.user?.id)
      stats.value = await fetchAttendanceStats({ studentId: auth.user.id });
    else if (scheduleId.value)
      stats.value = await fetchAttendanceStats({ scheduleId: scheduleId.value });
  } catch {
    error.value = '考勤加载失败';
  } finally {
    loading.value = false;
  }
}
function applyFilter() {
  page.value = 1;
  void load();
}
function changePage(value: number) {
  page.value = value;
  void load();
}
async function checkIn(id: number) {
  await runAction(`check-in-${id}`, async () => {
    await checkInAttendance(id);
    notice.value = '签到成功';
    await load();
  });
}
async function confirm(id: number, status: 'present' | 'late' | 'absent' | 'leave') {
  let note = '';
  if (status === 'absent' || status === 'leave') {
    note =
      globalThis.prompt(status === 'absent' ? '请输入缺席原因' : '请输入请假原因')?.trim() ?? '';
    if (!note) return;
  }
  await runAction(`confirm-${id}`, async () => {
    await confirmAttendance(id, status, note);
    notice.value = '考勤已确认';
    await load();
  });
}
async function runAction(key: string, action: () => Promise<void>) {
  if (pendingAction.value) return;
  pendingAction.value = key;
  actionError.value = '';
  notice.value = '';
  try {
    await action();
  } catch (cause) {
    actionError.value = getErrorMessage(cause, '操作失败，请稍后重试');
  } finally {
    pendingAction.value = '';
  }
}
watch(scheduleId, () => {
  page.value = 1;
});
onMounted(load);
</script>
<template>
  <AppPage :title="staff ? '签到考勤' : '我的考勤'"
    ><form v-if="staff" class="toolbar" @submit.prevent="applyFilter">
      <ScheduleSelect v-model="scheduleId" :disabled="Boolean(pendingAction)" />
      ><button :disabled="Boolean(pendingAction)">查询</button>
    </form>
    <p v-if="notice">{{ notice }}</p>
    <p v-if="actionError" class="action-error" role="alert">{{ actionError }}</p>
    <AttendanceStatsCard :stats="stats" /><AppLoading v-if="loading" /><AppError
      v-else-if="error"
      :message="error"
      show-retry
      @retry="load"
    /><AppEmpty v-else-if="!items.length" description="暂无考勤记录" /><AttendanceCard
      v-for="item in items"
      v-else
      :key="item.id"
      :attendance="item"
      :staff="staff"
      :disabled="Boolean(pendingAction)"
      @check-in="checkIn"
      @confirm="confirm"
    />
    <AppPagination :page="page" :page-size="pageSize" :total="total" @change="changePage" />
  </AppPage>
</template>
<style scoped>
.toolbar {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-2);
  align-items: end;
  margin-bottom: var(--space-4);
}
label {
  display: grid;
  gap: var(--space-1);
}
input,
button {
  padding: var(--space-2) var(--space-3);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-input);
}
.action-error {
  color: var(--color-danger);
}
</style>
