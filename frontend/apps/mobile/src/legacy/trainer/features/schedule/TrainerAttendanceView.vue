<script setup lang="ts">
import { PhCheck, PhClock, PhUserCheck, PhUsersThree } from '@phosphor-icons/vue';
import { computed, ref, watch } from 'vue';
import type { MobileAttendance } from '@api-adapter';
import MobileTopBar from '@mobile-ui/MobileTopBar.vue';
import defaultStudentAvatar from '../../assets/student-avatar.webp';
import type { TrainerCourse, TrainerStudent } from '../../model';

type AttendanceState = 'present' | 'absent' | 'leave' | 'pending';
const props = defineProps<{
  course: TrainerCourse | null;
  students: TrainerStudent[];
  attendances: MobileAttendance[];
  startPending?: boolean;
  saveState: 'idle' | 'saving' | 'saved' | 'error';
}>();
const emit = defineEmits<{
  back: [];
  save: [changes: Array<{ attendanceId: number; state: Exclude<AttendanceState, 'pending'> }>];
}>();
const hasEdits = ref(false);
const attendance = ref<Record<number, AttendanceState>>({});
const displayStudents = computed(() => {
  if (!props.attendances.length) return props.students;
  return props.attendances.map((item) => {
    const existing = props.students.find(
      (student) =>
        Number(student.account.id) === item.studentUserId || student.id === item.studentUserId,
    );
    return (
      existing ?? {
        id: item.studentUserId,
        account: {
          id: String(item.studentUserId),
          name: item.studentName,
          phone: '',
          avatarUrl: defaultStudentAvatar,
        },
        age: 0,
        goal: '本节课预约学员',
        days: 0,
        tone: 'green' as const,
      }
    );
  });
});
const attendanceIdByStudentId = computed(
  () =>
    new Map(
      props.attendances.map((item) => [
        Number(
          props.students.find((student) => Number(student.account.id) === item.studentUserId)?.id ??
            item.studentUserId,
        ),
        item.id,
      ]),
    ),
);

watch(
  () => props.attendances,
  (items) => {
    if (props.startPending) {
      attendance.value = Object.fromEntries(
        displayStudents.value.map((student) => [student.id, 'pending']),
      );
      return;
    }
    if (!items.length) {
      attendance.value = Object.fromEntries(
        props.students.map((student) => [student.id, 'pending']),
      );
      return;
    }
    attendance.value = Object.fromEntries(
      items.map((item) => {
        const student = props.students.find(
          (candidate) =>
            Number(candidate.account.id) === item.studentUserId ||
            candidate.id === item.studentUserId,
        );
        return [
          student?.id ?? item.studentUserId,
          item.status === 'late' || item.status === 'checked_in' ? 'present' : item.status,
        ];
      }),
    );
  },
  { immediate: true },
);
watch(
  () => props.saveState,
  (state) => {
    if (state === 'saved') hasEdits.value = false;
  },
);
const counts = computed(() => {
  const result: Record<AttendanceState, number> = {
    present: 0,
    absent: 0,
    leave: 0,
    pending: 0,
  };
  Object.values(attendance.value).forEach((state) => {
    result[state] += 1;
  });
  return result;
});
const canSave = computed(
  () => hasEdits.value && counts.value.pending === 0 && props.saveState !== 'saving',
);

function setState(id: number, state: AttendanceState) {
  hasEdits.value = true;
  attendance.value[id] = state;
}

function save() {
  if (!canSave.value) return;
  const changes = Object.entries(attendance.value).flatMap(([studentId, state]) => {
    const attendanceId = attendanceIdByStudentId.value.get(Number(studentId));
    return attendanceId && state !== 'pending' ? [{ attendanceId, state }] : [];
  });
  emit('save', changes);
}
</script>

<template>
  <MobileTopBar title="课程点名" @back="emit('back')" />
  <div class="app-scroll attendance-scroll">
    <section class="attendance-course">
      <span>{{ course?.time ?? '—' }} · 后台排课</span
      ><strong>{{ course?.name ?? '课程点名' }}</strong>
      <small
        ><PhClock :size="14" />{{ course?.duration ?? 0 }}分钟 · {{ course?.room ?? '—' }}</small
      >
      <div>
        <PhUsersThree :size="17" />
        已确认 {{ counts.present + counts.absent + counts.leave }} / {{ displayStudents.length }} 人
      </div>
    </section>
    <section class="attendance-summary">
      <div>
        <span>到课</span><strong>{{ counts.present }}</strong>
      </div>
      <div class="is-absent">
        <span>缺勤</span><strong>{{ counts.absent }}</strong>
      </div>
      <div>
        <span>请假</span><strong>{{ counts.leave }}</strong>
      </div>
      <div>
        <span>待确认</span><strong>{{ counts.pending }}</strong>
      </div>
    </section>
    <div
      v-if="saveState !== 'idle'"
      class="attendance-save-status"
      :class="{ 'is-error': saveState === 'error' }"
      role="status"
    >
      <PhCheck v-if="saveState === 'saved'" :size="16" weight="bold" />
      <div>
        <strong>
          {{
            saveState === 'saving'
              ? '正在保存点名结果…'
              : saveState === 'error'
                ? '点名结果保存失败'
                : '点名结果已保存'
          }}
        </strong>
        <span>
          {{
            saveState === 'error'
              ? '请检查网络或考勤状态后重试。'
              : '已写入本节课考勤记录，可从课表进入本课程再次查看。'
          }}
        </span>
      </div>
    </div>
    <div class="attendance-list attendance-list-detailed">
      <article v-for="student in displayStudents" :key="student.id">
        <img
          class="student-avatar student-avatar--md"
          :src="student.account.avatarUrl"
          :alt="`${student.account.name}头像`"
        />
        <div class="attendance-student-copy">
          <strong>{{ student.account.name }}</strong
          ><span>{{ student.goal }}</span>
        </div>
        <div class="attendance-choice" :aria-label="`${student.account.name}出勤状态`">
          <button
            type="button"
            :class="{
              'is-active': attendance[student.id] === 'present',
              'is-present': attendance[student.id] === 'present',
            }"
            @click="setState(student.id, 'present')"
          >
            到课
          </button>
          <button
            type="button"
            :class="{
              'is-active': attendance[student.id] === 'absent',
              'is-absent': attendance[student.id] === 'absent',
            }"
            @click="setState(student.id, 'absent')"
          >
            缺勤
          </button>
          <button
            type="button"
            :class="{
              'is-active': attendance[student.id] === 'leave',
              'is-leave': attendance[student.id] === 'leave',
            }"
            @click="setState(student.id, 'leave')"
          >
            请假
          </button>
        </div>
      </article>
    </div>
  </div>
  <div class="single-sticky-action">
    <button type="button" :disabled="!canSave" @click="save">
      <PhUserCheck :size="19" />{{
        saveState === 'saving'
          ? '正在保存…'
          : counts.pending > 0
            ? `还有 ${counts.pending} 人待确认`
            : hasEdits
              ? '保存点名结果'
              : '点名结果无变更'
      }}
    </button>
  </div>
</template>
