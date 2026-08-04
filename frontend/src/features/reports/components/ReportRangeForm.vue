<script setup lang="ts">
import { onMounted, ref } from 'vue';
import { addCalendarDays, countInclusiveCalendarDays, toLocalDateInputValue } from '@/shared/date';
import { fetchStudents } from '@/features/students';
import type { Student } from '@/features/students';
import type { ReportRequest } from '../model';
import { collectPaginatedItems } from '@/shared/api';
const props = defineProps<{ onSubmit: (value: ReportRequest) => Promise<void> }>();
const students = ref<Student[]>([]),
  studentId = ref(0),
  preset = ref<'4w' | '8w' | 'custom'>('4w');
const start = ref(''),
  end = ref(toLocalDateInputValue()),
  error = ref('');
function applyPreset() {
  if (preset.value === 'custom') return;
  start.value = addCalendarDays(end.value, preset.value === '4w' ? -27 : -55);
}
async function submit() {
  applyPreset();
  const days = countInclusiveCalendarDays(start.value, end.value);
  if (!studentId.value || !start.value || start.value > end.value || days > 366) {
    error.value = '请选择学员，并确认日期有效且范围不超过 366 天';
    return;
  }
  error.value = '';
  await props.onSubmit({
    studentId: studentId.value,
    rangeStart: start.value,
    rangeEnd: end.value,
  });
}
onMounted(async () => {
  students.value = await collectPaginatedItems((page, pageSize) =>
    fetchStudents({ page, pageSize }),
  );
  studentId.value = students.value.find((student) => student.user)?.user?.id ?? 0;
  applyPreset();
});
</script>
<template>
  <form @submit.prevent="submit">
    <label
      >学员<select v-model.number="studentId">
        <option v-for="s in students" :key="s.id" :value="s.user?.id || 0" :disabled="!s.user">
          {{ s.user?.name || '历史档案' }}
        </option>
      </select></label
    ><label
      >范围<select v-model="preset" @change="applyPreset">
        <option value="4w">最近 4 周</option>
        <option value="8w">最近 8 周</option>
        <option value="custom">自定义</option>
      </select></label
    ><label>开始日期<input v-model="start" type="date" :disabled="preset !== 'custom'" /></label
    ><label>结束日期<input v-model="end" type="date" /></label>
    <p v-if="error" role="alert">{{ error }}</p>
    <button>生成预览</button>
  </form>
</template>
<style scoped>
form {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
  gap: var(--space-4);
}
label {
  display: grid;
  gap: var(--space-2);
}
select,
input {
  padding: var(--space-3);
}
button {
  align-self: end;
}
[role='alert'] {
  color: var(--color-danger);
}
</style>
