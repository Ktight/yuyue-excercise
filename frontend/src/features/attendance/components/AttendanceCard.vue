<script setup lang="ts">
import type { Attendance } from '@/features/attendance/model';
withDefaults(
  defineProps<{
    attendance: Attendance;
    staff?: boolean;
    disabled?: boolean;
  }>(),
  { staff: false, disabled: false },
);
defineEmits<{
  checkIn: [number];
  confirm: [number, 'present' | 'late' | 'absent' | 'leave'];
}>();
const labels = {
  pending: '待学员签到',
  checked_in: '待教练确认',
  present: '已到',
  late: '迟到',
  absent: '缺席',
  leave: '请假',
};
</script>
<template>
  <article class="card">
    <div class="main">
      <strong>{{ attendance.studentName }}</strong>
      <p>{{ attendance.scheduleName }}</p>
      <small>{{
        attendance.checkInTime ? new Date(attendance.checkInTime).toLocaleString() : '尚未签到'
      }}</small>
    </div>
    <span>{{ labels[attendance.status] }}</span>
    <div class="actions">
      <button
        v-if="!staff && attendance.status === 'pending'"
        :disabled="disabled"
        @click="$emit('checkIn', attendance.id)"
      >
        签到</button
      ><button
        v-if="staff && attendance.status === 'checked_in'"
        :disabled="disabled"
        @click="$emit('confirm', attendance.id, 'present')"
      >
        到课</button
      ><button
        v-if="staff && attendance.status === 'checked_in'"
        :disabled="disabled"
        @click="$emit('confirm', attendance.id, 'late')"
      >
        迟到</button
      ><button
        v-if="staff && ['pending', 'checked_in'].includes(attendance.status)"
        :disabled="disabled"
        @click="$emit('confirm', attendance.id, 'leave')"
      >
        请假</button
      ><button
        v-if="staff && ['pending', 'checked_in'].includes(attendance.status)"
        :disabled="disabled"
        @click="$emit('confirm', attendance.id, 'absent')"
      >
        缺席
      </button>
    </div>
  </article>
</template>
<style scoped>
.card {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  padding: var(--space-4);
  margin-bottom: var(--space-3);
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-card);
}
.main {
  display: grid;
  flex: 1;
  gap: var(--space-1);
}
p,
small {
  margin: 0;
  color: var(--color-text-secondary);
}
.actions {
  display: flex;
  gap: var(--space-2);
}
button {
  padding: var(--space-2);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-button);
}
</style>
