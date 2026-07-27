<script setup lang="ts">
import { reactive, ref } from 'vue';
import { useUnsavedChangesGuard } from '@/app/composables';
import {
  fromLocalDateTimeInputValue,
  toLocalDateInputValue,
  toLocalDateTimeInputValue,
} from '@/shared/date';
import { getErrorMessage } from '@/shared/api';
import type { Schedule, ScheduleWriteInput } from '@/features/schedules/model';
import ScheduleResourceSelects from './ScheduleResourceSelects.vue';
const props = defineProps<{
  initial?: Schedule;
  onSubmit: (value: ScheduleWriteInput) => Promise<void>;
}>();
const saving = ref(false),
  error = ref('');
const form = reactive({
  storeId: props.initial?.storeId ?? 0,
  roomId: props.initial?.roomId ?? 0,
  courseTemplateId: props.initial?.courseTemplateId ?? 0,
  trainerId: props.initial?.trainerId ?? 0,
  courseDate: props.initial?.courseDate ?? toLocalDateInputValue(),
  startTime: props.initial?.startTime.slice(0, 5) ?? '10:00',
  endTime: props.initial?.endTime.slice(0, 5) ?? '11:00',
  capacity: props.initial?.capacity ?? 8,
  bookingDeadline: toLocalDateTimeInputValue(props.initial?.bookingDeadline),
  scheduleMode: props.initial?.scheduleMode ?? 'single',
  weekdays: props.initial?.recurringRule?.weekdays ?? [1],
  weeks: props.initial?.recurringRule?.weeks ?? 1,
  status: props.initial?.status ?? 'published',
});
const { runGuardedSubmit } = useUnsavedChangesGuard({ source: () => form });
async function submit() {
  if (!form.storeId || !form.roomId || !form.courseTemplateId || !form.trainerId) {
    error.value = '请选择完整的门店、教室、课程和教练';
    return;
  }
  if (form.endTime <= form.startTime) {
    error.value = '结束时间必须晚于开始时间';
    return;
  }
  if (
    form.scheduleMode === 'recurring' &&
    (!form.weekdays.length ||
      form.weekdays.some((day) => !Number.isInteger(day) || day < 1 || day > 7))
  ) {
    error.value = '周期排课星期必须填写 1 至 7 的整数';
    return;
  }
  saving.value = true;
  error.value = '';
  try {
    await runGuardedSubmit(() =>
      props.onSubmit({
        storeId: Number(form.storeId),
        roomId: Number(form.roomId),
        courseTemplateId: Number(form.courseTemplateId),
        trainerId: Number(form.trainerId),
        courseDate: form.courseDate,
        startTime: `${form.startTime}:00`,
        endTime: `${form.endTime}:00`,
        capacity: Number(form.capacity),
        bookingDeadline: fromLocalDateTimeInputValue(form.bookingDeadline),
        scheduleMode: form.scheduleMode,
        recurringRule:
          form.scheduleMode === 'recurring'
            ? { weekdays: form.weekdays.map(Number), weeks: Number(form.weeks) }
            : null,
        status: form.status,
      }),
    );
  } catch (cause) {
    error.value = getErrorMessage(cause, '保存失败，请检查冲突、时间和容量');
  } finally {
    saving.value = false;
  }
}
</script>
<template>
  <form class="form" @submit.prevent="submit">
    <ScheduleResourceSelects
      v-model:store-id="form.storeId"
      v-model:room-id="form.roomId"
      v-model:course-template-id="form.courseTemplateId"
      v-model:trainer-id="form.trainerId"
      :disabled="saving"
    />
    <label>课程日期<input v-model="form.courseDate" type="date" required /></label
    ><label>开始时间<input v-model="form.startTime" type="time" required /></label
    ><label>结束时间<input v-model="form.endTime" type="time" required /></label
    ><label>容量<input v-model.number="form.capacity" type="number" min="1" required /></label
    ><label>预约截止<input v-model="form.bookingDeadline" type="datetime-local" /></label
    ><label v-if="!initial"
      >排课模式<select v-model="form.scheduleMode">
        <option value="single">单次</option>
        <option value="recurring">周期</option>
      </select></label
    ><template v-if="form.scheduleMode === 'recurring' && !initial"
      ><label
        >ISO 星期（逗号分隔，周一为 1）<input
          :value="form.weekdays.join(',')"
          @input="
            form.weekdays = ($event.target as HTMLInputElement).value
              .split(',')
              .filter(Boolean)
              .map(Number)
          " /></label
      ><label
        >重复周数<input
          v-model.number="form.weeks"
          type="number"
          min="1"
          max="52" /></label></template
    ><label
      >状态<select v-model="form.status">
        <option value="published">已发布</option>
        <option value="cancelled">已取消</option>
        <option value="completed">已完成</option>
      </select></label
    >
    <p v-if="error" class="error" role="alert">{{ error }}</p>
    <button :disabled="saving">{{ saving ? '保存中…' : '保存排课' }}</button>
  </form>
</template>
<style scoped>
.form {
  display: grid;
  gap: var(--space-3);
  max-width: 720px;
}
label {
  display: grid;
  gap: var(--space-1);
}
input,
select,
button {
  padding: var(--space-3);
  font: inherit;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-input);
}
button {
  min-height: var(--control-height-lg);
  margin-top: var(--space-2);
  font-weight: var(--font-semibold);
  color: var(--color-text-inverse);
  background: var(--color-brand);
  border-color: var(--color-brand);
}
.error {
  color: var(--color-danger);
}
</style>
